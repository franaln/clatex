"""Plot layout: plots take the height that the text leaves (frames and columns)."""

import re

from .blocks import sl_blocks
from .expand import SlError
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
    # '\par}' on its own line: the text may end with '%' (columns)
    out = [r'\setbox\slMeas\vbox{\hsize\linewidth\raggedright' + '\n' + '\n\n'.join(texts) + '\n' + r'\par}',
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

sl_col_opts = {     # ':::{opt}': (vertical alignment, centred horizontally)
    'c': ('c', True),
    'vc': ('c', False),
    'b': ('b', False),
}

def sl_col_header(arg, srcline=None):
    """ What follows ':::' in '::: 0.6', ':::{c} 0.6', ':::{vc}', ':::{b} 0.4'.
    Returns (width or None, vertical alignment or None, centred) """
    where = 'line %d: ' % srcline if srcline is not None else ''
    opt = None
    m = re.match(r'^\{([^{}]*)\}', arg)
    if m:
        opt = m.group(1).strip()
        if opt not in sl_col_opts:
            raise SlError(where + "unknown column option ':::{%s}': use :::{c}, :::{vc} or :::{b}" % opt)
        arg = arg[m.end():]
    width = None
    for a in arg.split():
        if re.match(r'^(\d*\.\d+|\d+)$', a) and width is None:
            width = a
        elif a in ('t', 'c', 'b'):
            new = {'t': '', 'c': '{vc}', 'b': '{b}'}[a]
            raise SlError(where + "'::: %s' is now an option of the column: ':::%s%s'"
                                  % (a, new, ' ' + width if width else ''))
        else:
            raise SlError(where + "unexpected '%s' in a column: use ':::{c} 0.6' "
                                  "(options c, vc or b; the width is optional)" % a)
    align, centred = sl_col_opts[opt] if opt else (None, False)
    return width, align, centred

def sl_render_frame_body(lines):
    """ Handle columns (':::{opt} width' ... ':::'); opt: c (centred), vc (only
    vertically), b (bottom); without it: top, left aligned """

    re_col = re.compile(r'^\s*:::(.*)$')
    if not any(re_col.match(l) for l in lines):
        return sl_render_blocks(lines, r'\slAvail')

    out = []        # items for sl_layout
    cur = []        # lines outside columns
    cols = None     # list of (width, align, centred, lines) while inside columns

    def flush_cols():
        known = sum(float(c[0]) for c in cols if c[0])
        nfree = sum(1 for c in cols if not c[0])
        free = (1.0 - known) / nfree if nfree else 0
        blocks = [sl_blocks(c[3]) for c in cols]
        flex_rows = [sum(sl_fig_rows(b[1]) for b in bl if isinstance(b, tuple)) for bl in blocks]
        widths = [float(c[0]) if c[0] else free for c in cols]
        aligns = [c[1] or 't' for c in cols]
        hor = ['\\centering' if c[2] else '\\raggedright' for c in cols]
        parts = []
        if max(flex_rows):
            # columns with plots: all as high as what the frame leaves them (\slColH),
            # aligned inside it (\vspace{0pt}: a plot first does not shift the column)
            for w, a, h, bl in zip(widths, aligns, hor, blocks):
                parts.append(r'\begin{minipage}[t][\slColH][%s]{%.3f\textwidth}\vspace{0pt}' % (a, w) +
                             '\n' + h + '\n' + sl_layout(bl, r'\slColH') + '\n' + r'\end{minipage}%')
            out.append(('cols', '\n'.join(parts), max(flex_rows)))
        elif any(c[1] for c in cols):
            # alignment given: measure the tallest column (\slMeas), then all get its
            # height (\slColH) and are aligned inside it
            bodies = [sl_layout(bl, None) for bl in blocks]
            meas = ''.join(r'\begin{minipage}[t]{%.3f\textwidth}\vspace{0pt}' % w + '\n' + h + '\n' +
                           b + '\n' + r'\end{minipage}%' + '\n' for w, h, b in zip(widths, hor, bodies))
            parts.append(r'\setbox\slMeas\hbox{%' + '\n' + meas + '}%')
            parts.append(r'\slColH=\dimexpr\ht\slMeas+\dp\slMeas\relax')
            for w, a, h, b in zip(widths, aligns, hor, bodies):
                parts.append(r'\begin{minipage}[t][\slColH][%s]{%.3f\textwidth}\vspace{0pt}' % (a, w) +
                             '\n' + h + '\n' + b + '\n' + r'\end{minipage}%')
            out.append('\n'.join(parts))
        else:
            for w, h, bl in zip(widths, hor, blocks):
                # [t] + \vspace{0pt}: aligned by their top edge (not by their centre)
                parts.append(r'\begin{minipage}[t]{%.3f\textwidth}\vspace{0pt}' % w + '\n' + h + '\n' +
                             sl_layout(bl, None) + '\n' + r'\end{minipage}%')
            out.append('\n'.join(parts))

    for line in lines:
        m = re_col.match(line)
        if m:
            arg = m.group(1).strip()
            if cols is None and not arg:
                raise SlError("':::' alone closes the columns, but none is open: start one with '::: 0.5'")
            if cols is None:
                out.extend(sl_blocks(cur))
                cur = []
                cols = []
            if arg:
                cols.append(sl_col_header(arg) + ([],))
            else:
                flush_cols()
                cols = None
        elif cols is not None and cols:
            cols[-1][3].append(line)
        else:
            cur.append(line)

    if cols:
        flush_cols()
    out.extend(sl_blocks(cur))
    return sl_layout(out, r'\slAvail')
