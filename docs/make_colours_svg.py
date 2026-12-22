#! /usr/bin/env python3
"""
Draw docs/colours.svg: a small slide for each 'colours:' palette (light, strong
and dark), with the colours computed by clatex/sl/colours.py, and for the
theme's own colours (without 'colours:', read from beamerthememini.sty). Run it again after
changing the palettes:

    python3 docs/make_colours_svg.py
"""

import os
import re
import sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))

from clatex.sl.colours import SL_HUES, sl_palette

W, H = 128, 72          # slide (16:9)
GAP, NAME_W, HEAD_H = 14, 78, 22
MODES = ('light', 'strong', 'dark')
FONT = 'font-family="Helvetica Neue, Helvetica, Arial, sans-serif"'


def palette(spec):
    """ {'paper': '#FFFFFF', 'accent': ...} for 'teal dark' """
    cols = {}
    for line in sl_palette(spec):
        m = re.match(r'\\definecolor\{mini-(\w+)\}\{HTML\}\{(\w+)\}', line)
        cols[m.group(1)] = '#' + m.group(2)
    return cols


def default_palette():
    """ The colours of the theme without 'colours:' (\\definecolor and \\colorlet
    in the .sty) """
    sty = os.path.join(os.path.dirname(here), 'clatex', 'minitheme', 'beamerthememini.sty')
    cols = {}
    for line in open(sty, encoding='utf-8'):
        m = re.match(r'\\definecolor\{mini-(\w+)\}\{HTML\}\{(\w+)\}', line)
        if m:
            cols[m.group(1)] = '#' + m.group(2)
            continue
        m = re.match(r'\\colorlet\{mini-(\w+)\}\{mini-(\w+)\}', line)
        if m:
            cols[m.group(1)] = cols[m.group(2)]
    return cols


def slide(x, y, c):
    """ A slide: band with the title, text lines, a highlighted word, a table
    line and a code block """
    s = []
    s.append('<g transform="translate(%d,%d)">' % (x, y))
    s.append('<rect width="%d" height="%d" rx="3" fill="%s" stroke="#00000022"/>' % (W, H, c['paper']))
    s.append('<path d="M3,0 h%d a3,3 0 0 1 3,3 v15 h-%d v-15 a3,3 0 0 1 3,-3 z" fill="%s"/>'
             % (W - 6, W, c['lavender']))
    s.append('<text x="8" y="13" font-size="9" font-weight="bold" fill="%s" %s>Title</text>' % (c['bandfg'], FONT))
    s.append('<text x="8" y="31" font-size="7" fill="%s" %s>Text and a ' % (c['ink'], FONT) +
             '<tspan fill="%s" font-weight="bold">highlight</tspan></text>' % c['accent'])
    s.append('<rect x="8" y="37" width="58" height="2.5" rx="1" fill="%s"/>' % c['mute'])
    s.append('<rect x="8" y="44" width="58" height="1" fill="%s"/>' % c['rowline'])
    s.append('<rect x="8" y="50" width="58" height="1" fill="%s"/>' % c['rowline'])
    s.append('<rect x="8" y="56" width="40" height="2.5" rx="1" fill="%s"/>' % c['mute'])
    s.append('<rect x="80" y="26" width="40" height="36" rx="2" fill="%s"/>' % c['codedark'])
    for k, w in enumerate((26, 18, 30)):
        s.append('<rect x="85" y="%d" width="%d" height="2.5" rx="1" fill="%s"/>' % (32 + 8 * k, w, c['codefg']))
    s.append('</g>')
    return '\n'.join(s)


def main():
    names = ['default'] + list(SL_HUES)
    width = NAME_W + len(MODES) * (W + GAP)
    height = HEAD_H + len(names) * (H + GAP)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
           % (width, height, width, height)]
    for j, mode in enumerate(MODES):
        out.append('<text x="%d" y="14" font-size="11" fill="#888" %s>%s</text>'
                   % (NAME_W + j * (W + GAP), FONT, mode))
    for i, name in enumerate(names):
        y = HEAD_H + i * (H + GAP)
        if name == 'default':   # no 'colours:': only light
            pals = [default_palette()]
        else:
            pals = [palette('%s %s' % (name, mode)) for mode in MODES]
        accent = pals[0]['accent']
        out.append('<rect x="0" y="%d" width="12" height="12" rx="2" fill="%s"/>' % (y + H / 2 - 6, accent))
        out.append('<text x="18" y="%d" font-size="12" fill="#888" %s>%s</text>'
                   % (y + H / 2 + 4, FONT, name))
        for j, pal in enumerate(pals):
            out.append(slide(NAME_W + j * (W + GAP), y, pal))
    out.append('</svg>')
    path = os.path.join(here, 'colours.svg')
    with open(path, 'w') as f:
        f.write('\n'.join(out) + '\n')
    print('Created', path)


if __name__ == '__main__':
    main()
