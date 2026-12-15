"""Markdown tables."""

import re

from .inline import sl_inline


def sl_cell_bars(line):
    """ Positions of the '|' that separate cells: not escaped (\\|), not inside $...$ or `...` """
    bars = []
    in_math = in_code = False
    i = 0
    while i < len(line):
        c = line[i]
        if c == '\\' and not in_code:
            i += 2
            continue
        if c == '`' and not in_math:
            in_code = not in_code
        elif c == '$' and not in_code:
            in_math = not in_math
        elif c == '|' and not in_math and not in_code:
            bars.append(i)
        i += 1
    return bars

def sl_split_row(line):
    line = line.strip()
    if line.startswith('|'):
        line = line[1:]
    bars = sl_cell_bars(line)
    # trailing options after the last '|'
    opts = {}
    if bars:
        k = bars.pop()
        tail = line[k+1:].split()
        opts = dict(t.split('=', 1) for t in tail if '=' in t)
        line = line[:k]
    cells = []
    start = 0
    for k in bars:
        cells.append(line[start:k])
        start = k + 1
    cells.append(line[start:])
    return [ c.strip() for c in cells ], opts

def sl_render_table(lines):
    header, opts = sl_split_row(lines[0])
    rows = []
    aligns = None
    is_sep = lambda cells: all(re.match(r'^:?-+:?$', c) for c in cells if c) and any(cells)
    if is_sep(header):
        # table without header: the first row is the alignment row
        lines = lines[:]
        header = None
    else:
        lines = lines[1:]
    for line in lines:
        cells, _ = sl_split_row(line)
        if aligns is None and is_sep(cells):
            aligns = []
            for c in cells:
                if c.startswith(':') and c.endswith(':'):
                    aligns.append('c')
                elif c.endswith(':'):
                    aligns.append('r')
                elif c.startswith(':'):
                    aligns.append('l')
                else:
                    aligns.append(None)
            continue
        rows.append(cells)

    ncols = max([len(header or [])] + [ len(r) for r in rows ])
    if aligns is None:
        aligns = []
    cols = []
    for i in range(ncols):
        a = aligns[i] if i < len(aligns) else None
        cols.append(a if a else ('l' if i == 0 else 'c'))

    # long rows without spec=: give the widest column a fixed width so it wraps
    def textlen(c):
        return len(re.sub(r'\\[A-Za-z]+|[{}$*`]', '', c))
    allrows = ([header] if header else []) + rows
    maxlen = [ max([ textlen(r[i]) for r in allrows if i < len(r) ] or [0]) for i in range(ncols) ]
    if 'spec' not in opts and sum(maxlen) > 95:
        wide = maxlen.index(max(maxlen))
        others = sum(m for i, m in enumerate(maxlen) if i != wide)
        w = min(0.8, max(0.3, 0.92 - 0.011 * others - 0.02 * ncols))
        cols[wide] = r'p{%.2f\textwidth}' % w
    spec = ''.join(cols)

    def fmt(cells, head=False):
        cells = cells + [''] * (ncols - len(cells))
        cells = [ sl_inline(c) for c in cells ]
        if head:
            cells = [ r'\slhead{%s}' % c if c else c for c in cells ]
        return '    ' + ' & '.join(cells) + r' \\'

    spec = opts.get('spec', spec)
    spec = re.sub(r'(?<!\\arraybackslash\})([pmb])\{', r'>{\\raggedright\\arraybackslash}\1{', spec)
    # \sl* rules are defined by the mini theme (booktabs-like fallbacks in the preamble)
    tab = [r'\begin{tabular}{%s}' % spec, r'    \sltabletop']
    if header:
        tab += [fmt(header, head=True), r'    \slheadrule']
    body = [ fmt(r) for r in rows ]
    tab += ('\n' + r'    \slrowrule' + '\n').join(body).split('\n') if body else []
    tab += [r'    \sltablebottom', r'\end{tabular}']
    tab = '\n'.join(tab)

    def size(v, ref):
        # 0.8 -> 0.8\textwidth ; explicit lengths (10cm) are used as they are
        return v + ref if re.match(r'^[0-9.]+$', v) else v

    if 'w' in opts:     # like \resizebox{0.8\textwidth}{!}{...}
        tab = r'\resizebox{%s}{!}{%%' % size(opts['w'], r'\textwidth') + '\n' + tab + '\n}'
    elif 'h' in opts:   # like \resizebox{!}{0.5\textheight}{...}
        tab = r'\resizebox{!}{%s}{%%' % size(opts['h'], r'\textheight') + '\n' + tab + '\n}'
    elif 'scale' in opts:
        tab = r'\scalebox{%s}{%%' % opts['scale'] + '\n' + tab + '\n}'
    return r'{\centering' + '\n' + tab + r'\par}'
