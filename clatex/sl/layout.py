"""Plot layout: plots take the height that the text leaves (frames and columns)."""

import re

from .blocks import sl_blocks
from .figures import sl_fig_rows, sl_render_flex_figures


def sl_render_blocks(lines, avail=None):
    """ Render the body of a frame (or of a column). avail: TeX length with the
    height it has (plots take what the text leaves), or None """
    return sl_layout(sl_blocks(lines), avail)

def sl_layout(items, avail):
    """ items from sl_blocks (plus ('cols', tex, rows) for columns with plots).
    The text is measured in slMeas; each row of plots gets (avail - text - gaps)/rows
    (slsetfigh); leftover space (plots limited by their width) goes around the plots """

    segs = []
    for it in items:
        if isinstance(it, str):
            if segs and segs[-1][0] == 'text':
                segs[-1][1].append(it)
            else:
                segs.append(['text', [it]])
        else:
            segs.append(list(it))
    # blank text between plots: no segment
    segs = [sg for sg in segs if sg[0] != 'text' or '\n'.join(sg[1]).strip()]
    flex = [sg for sg in segs if sg[0] != 'text']

    def text(sg):
        return '\n'.join(sg[1])

    if not flex:
        return '\n'.join(text(sg) for sg in segs)
    if avail is None:   # not expected: plots at a fixed height
        avail = r'0.75\textheight'

    def rows(sg):
        return sl_fig_rows(sg[1]) if sg[0] == 'figs' else sg[2]

    nrows = sum(rows(sg) for sg in flex)
    nrowgaps = sum(rows(sg) - 1 for sg in flex)
    texts = [text(sg) for sg in segs if sg[0] == 'text']
    out = [r'\setbox\slMeas\vbox{\hsize\linewidth\raggedright' + '\n' + '\n\n'.join(texts) + r'\par}',
           r'\slsetfigh{%s}{%d}{%d}{%d}%%' % (avail, nrows, len(segs) - 1, nrowgaps)]
    for k, sg in enumerate(segs):
        if k == 0 and sg[0] != 'text':
            out.append(r'\vskip 0pt plus 1fill')
        elif k > 0:
            out.append(r'\par\nointerlineskip\vskip\slGap plus 1fill')
        if sg[0] == 'text':
            out.append(text(sg))
        elif sg[0] == 'figs':
            out.append(sl_render_flex_figures(sg[1]))
        else:   # columns with plots: \slColH for their layout
            out.append(r'\slColH=\dimexpr %d\slFigH+%d\slRowGap\relax' % (sg[2], sg[2] - 1))
            out.append(sg[1])
    if segs[-1][0] != 'text':
        out.append(r'\par\vskip 0pt plus 1fill')
    return '\n'.join(out)

def sl_render_frame_body(lines):
    """ Handle columns ('::: width align' ... ':::'); align: t (top, default), c, b """

    re_col = re.compile(r'^\s*:::\s*(.*)$')
    re_width = re.compile(r'^(\d*\.\d+|\d+)$')
    if not any(re_col.match(l) for l in lines):
        return sl_render_blocks(lines, r'\slAvail')

    out = []        # items for sl_layout
    cur = []        # lines outside columns
    cols = None     # list of (width, align, lines) while inside columns

    def flush_cols():
        known = sum(float(w) for w, _, _ in cols if w)
        nfree = sum(1 for w, _, _ in cols if not w)
        free = (1.0 - known) / nfree if nfree else 0
        blocks = [sl_blocks(body) for _, _, body in cols]
        flex_rows = [sum(sl_fig_rows(b[1]) for b in bl if isinstance(b, tuple)) for bl in blocks]
        widths = [float(w) if w else free for w, _, _ in cols]
        aligns = [a or 't' for _, a, _ in cols]
        parts = []
        if max(flex_rows):
            # columns with plots: all as high as what the frame leaves them (\slColH),
            # aligned inside it (\vspace{0pt}: a plot first does not shift the column)
            for w, a, bl in zip(widths, aligns, blocks):
                parts.append(r'\begin{minipage}[t][\slColH][%s]{%.3f\textwidth}\vspace{0pt}' % (a, w) +
                             '\n\\raggedright\n' + sl_layout(bl, r'\slColH') + '\n' + r'\end{minipage}%')
            out.append(('cols', '\n'.join(parts), max(flex_rows)))
        elif any(a for _, a, _ in cols):
            # alignment given: measure the tallest column (\slMeas), then all get its
            # height (\slColH) and are aligned inside it
            bodies = [sl_layout(bl, None) for bl in blocks]
            meas = ''.join(r'\begin{minipage}[t]{%.3f\textwidth}\vspace{0pt}' % w + '\n\\raggedright\n' +
                           b + '\n' + r'\end{minipage}%' + '\n' for w, b in zip(widths, bodies))
            parts.append(r'\setbox\slMeas\hbox{%' + '\n' + meas + '}%')
            parts.append(r'\slColH=\dimexpr\ht\slMeas+\dp\slMeas\relax')
            for w, a, b in zip(widths, aligns, bodies):
                parts.append(r'\begin{minipage}[t][\slColH][%s]{%.3f\textwidth}\vspace{0pt}' % (a, w) +
                             '\n\\raggedright\n' + b + '\n' + r'\end{minipage}%')
            out.append('\n'.join(parts))
        else:
            for w, bl in zip(widths, blocks):
                parts.append(r'\begin{minipage}{%.3f\textwidth}' % w + '\n\\raggedright\n' +
                             sl_layout(bl, None) + '\n' + r'\end{minipage}%')
            out.append('\n'.join(parts))

    for line in lines:
        m = re_col.match(line)
        if m:
            arg = m.group(1).split()
            if cols is None:
                out.extend(sl_blocks(cur))
                cur = []
                cols = []
            if arg:
                width = next((a for a in arg if re_width.match(a)), None)
                align = next((a for a in arg if a in ('t', 'c', 'b')), None)
                cols.append((width, align, []))
            else:
                flush_cols()
                cols = None
        elif cols is not None and cols:
            cols[-1][2].append(line)
        else:
            cur.append(line)

    if cols:
        flush_cols()
    out.extend(sl_blocks(cur))
    return sl_layout(out, r'\slAvail')
