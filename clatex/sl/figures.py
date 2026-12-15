"""Plots ('!' lines): globs, grids, fixed-size plots and plots that take the free height."""

import os
import re
import glob

from ..output import print_warn


def sl_natural_key(s):
    return [ int(t) if t.isdigit() else t for t in re.split(r'(\d+)', s) ]

def sl_expand_images(tokens):
    """ Expand globs. Files can be given without extension """
    files = []
    for tok in tokens:
        if any(ch in tok for ch in '*?['):
            found = []
            for base in ('', 'images', 'figures'):
                matches = glob.glob(os.path.join(base, tok))
                if matches:
                    found = [ os.path.relpath(m, base) if base else m for m in matches ]
                    break
            found = [ f for f in found if os.path.splitext(f)[1].lower() in ('.pdf', '.png', '.jpg', '.jpeg', '.eps') ]
            if not found:
                print_warn('No images found for: %s' % tok)
            files.extend(sorted(found, key=sl_natural_key))
        else:
            files.append(tok)
    return files

def sl_parse_figure(line):
    tokens = line[1:].split()
    opts = dict(t.split('=', 1) for t in tokens if '=' in t)
    files = sl_expand_images([ t for t in tokens if '=' not in t ])
    return files, opts

def sl_figure_rows(nimages, opts):
    if 'cols' in opts:
        cols = int(opts['cols'])
    elif nimages <= 4:
        cols = nimages
    elif nimages <= 6:
        cols = 3
    else:
        cols = 4
    return max(cols, 1)

def sl_render_figures(figs, total_rows, only_figures, n_other=0):
    """ figs: list of (files, opts) consecutive '!' lines """
    # available height decreases with the number of other lines in the frame
    budget = 0.80 if only_figures else max(0.4, 0.76 - 0.06 * n_other)
    out = [r'{\centering']
    for files, opts in figs:
        if not files:
            continue
        cols = sl_figure_rows(len(files), opts)
        w = float(opts.get('w', 0.96 / cols - 0.01))
        h = float(opts.get('h', budget / max(total_rows, 1)))
        # only w= -> just the width; only h= -> just the height; else fit in both
        size = []
        if 'w' in opts or 'h' not in opts:
            size.append(r'width=%.3f\textwidth' % w)
        if 'h' in opts or 'w' not in opts:
            size.append(r'height=%.3f\textheight' % h)
        if len(size) == 2:
            size.append('keepaspectratio')
        size = ','.join(size)
        for r in range(0, len(files), cols):
            row = files[r:r+cols]
            imgs = [ r'\includegraphics[%s]{%s}' % (size, f) for f in row ]
            out.append('  ' + '\\hspace{0.01\\textwidth}%\n  '.join(imgs) + '\\par')
    out.append('}')
    return '\n'.join(out)

def sl_fig_rows(figs):
    return sum((len(files) + sl_figure_rows(len(files), opts) - 1) // sl_figure_rows(len(files), opts)
               for files, opts in figs)

def sl_render_flex_figures(figs):
    """ Rows of plots, each slFigH high (and at most the width of its share of the line) """
    out = [r'{\centering']
    first = True
    for files, opts in figs:
        cols = sl_figure_rows(len(files), opts)
        w = (0.99 - 0.01 * (cols - 1)) / cols
        for r in range(0, len(files), cols):
            if not first:
                out.append(r'\par\nointerlineskip\vskip\slRowGap')
            first = False
            imgs = [r'\includegraphics[width=%.3f\linewidth,height=\slFigH,keepaspectratio]{%s}' % (w, f)
                    for f in files[r:r+cols]]
            out.append('  ' + '\\hspace{0.01\\linewidth}%\n  '.join(imgs) + '%')
    out.append(r'\par}')
    return '\n'.join(out)
