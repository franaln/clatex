""".sl -> beamer .tex."""

import re

from ..output import print_err, print_warn
from .check import sl_sources
from .colours import sl_palette
from .expand import SlError, sl_expand, sl_mark_headers, sl_pop_mark
from .inline import SL_DEFAULT_LOGOS, sl_inline
from .layout import sl_render_frame_body


def sl_to_tex(text):

    meta = {'author': 'Francisco Alonso', 'institute': 'UNLP/IFLP', 'date': r'\today', 'logos': SL_DEFAULT_LOGOS}
    preamble = []
    frames = []   # (kind, title, lines, source line)

    in_header = True
    in_code = False
    for line in text.split('\n'):
        line, srcline = sl_pop_mark(line.rstrip())
        st = line.strip()

        if st.startswith('```'):
            in_code = not in_code

        if not in_code and (line.startswith('#') or st == '@backup'):
            in_header = False
            if st == '@backup':
                frames.append(('backup', '', [], srcline))
            elif line.startswith('#!'):
                frames.append(('section', line[2:].strip(), [], srcline))
            else:
                frames.append(('frame', line.lstrip('#').strip(), [], srcline))
            continue

        if in_header:
            if not st or st.startswith('%'):
                continue
            if st.startswith('\\'):
                preamble.append(st)
                continue
            m = re.match(r'^(\w+)\s*:\s*(.*)$', st)
            if m:
                meta[m.group(1).lower()] = m.group(2).strip()
            else:
                print_warn('Ignoring header line: %s' % st)
            continue

        frames[-1][2].append(line)

    tex = []
    tex.append(r'%% Created with clatex from .sl file. Do not edit (edit the .sl instead)')
    tex.append(r'\documentclass[center,%s,cm,aspectratio=%s]{beamer}' % (meta.get('fontsize', '9pt'), meta.get('aspect', '169')))
    tex.append(r'\usetheme[font=%s]{mini}' % meta.get('font', 'helvetica'))
    colours = meta.get('colours', meta.get('colors'))
    if colours:
        tex.extend(sl_palette(colours))
    tex.append(r'\input{physics.tex}')
    tex.append(r'\usepackage{booktabs}')
    tex.append(r'\usepackage{array}')
    tex.append(r'\usepackage{fancyvrb}')
    # page -> .sl line map (\jobname.slmap), read by the VS Code extension
    tex.append(r'\usepackage{atbegshi}')
    tex.append(r'\makeatletter')
    tex.append(r'\newwrite\sl@map \newcount\sl@page \gdef\sl@line{1}')
    tex.append(r'\AtBeginDocument{\immediate\openout\sl@map=\jobname.slmap\relax}')
    tex.append(r'\AtBeginShipout{\global\advance\sl@page 1 \immediate\write\sl@map{\the\sl@page\space\sl@line}}')
    tex.append(r'\newcommand{\slline}[1]{\gdef\sl@line{#1}}')
    # for the check: the size of the text area, in the log
    tex.append(r'\AtBeginDocument{\typeout{SLCHECK size \the\textwidth\space\the\textheight}}')
    tex.append(r'\makeatother')
    tex.extend(preamble)
    tex.append('')
    if 'title' in meta:
        tex.append(r'\title{%s}' % meta['title'])
    tex.append(r'\author{%s}' % meta['author'])
    # tex.append(r'\institute{%s}' % meta['institute'])
    tex.append(r'\date[%s]{%s}' % (meta.get('meeting', ''), meta['date']))
    logos = meta['logos'].split()
    if logos and logos[0].lower() != 'none':
        tex.append(r'\titlegraphic{%s}' % r'\hspace{0.8cm}'.join(r'\img{0.12}{%s}' % l for l in logos))
    tex.append('')
    tex.append(r'\begin{document}')
    tex.append(r'\centering')
    tex.append('')

    if 'title' in meta:
        tex.append(r'\begin{frame}[plain]')
        tex.append(r'  \titlepage')
        tex.append(r'\end{frame}')
        tex.append('')

    has_backup = False
    for kind, title, lines, srcline in frames:

        if srcline is not None:
            tex.append(r'\slline{%d}' % srcline)

        if kind == 'backup':
            tex.append(r'\backupbegin')
            tex.append('')
            has_backup = True
            continue

        if kind == 'section':
            tex.append(r'\sectionframe{%s}' % sl_inline(title))
            tex.append('')
            continue

        # strip empty lines at begin/end
        while lines and not lines[0].strip():
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()

        lines, centre = sl_frame_centre(lines)

        fragile = any(l.strip().startswith('```') or 'Verbatim' in l for l in lines)
        opts = '[fragile]' if fragile else ''
        tex.append(r'\begin{frame}%s{%s}' % (opts, sl_inline(title)))
        tex.append(r'\centering' if centre == 'center' else r'\raggedright')
        tex.append(r'\slbody{%d}' % (1 if title.strip() else 0))
        tex.append('')
        if centre:
            tex.append(r'\vfill')
        tex.append(sl_render_frame_body(lines))
        if centre:
            tex.append(r'\par\vfill')
        tex.append('')
        tex.append(r'\end{frame}')
        tex.append('')

    if has_backup:
        tex.append(r'\backupend')
        tex.append('')

    tex.append(r'\end{document}')
    tex.append('')

    return '\n'.join(tex)

def sl_frame_centre(lines):
    """ '@center' (vertical and horizontal) or '@vcenter' (only vertical) on a line
    of its own, anywhere in the frame: centre its content. Returns (lines without
    it, 'center' / 'vcenter' / None) """
    centre = None
    out = []
    in_code = False
    for line in lines:
        st = line.strip()
        if st.startswith('```'):
            in_code = not in_code
        if not in_code and st in ('@center', '@vcenter'):
            centre = st[1:]
            continue
        out.append(line)
    while out and not out[0].strip():
        out.pop(0)
    return out, centre

def create_slides_tex(input_sl, output_tex):
    text = open(input_sl, encoding='utf-8').read()
    try:
        text = '\n'.join(sl_expand(sl_mark_headers(text.split('\n'))))
        tex = sl_to_tex(text)
    except SlError as e:
        print_err('%s: %s' % (input_sl, e))
        raise SystemExit(1)
    with open(output_tex, 'wt', encoding='utf-8') as of:
        of.write(tex)
    sl_sources[output_tex] = input_sl
