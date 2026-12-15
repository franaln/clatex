"""'colours:' palettes: every theme colour from one hue, in oklch."""

import re
import math

from .expand import SlError


#
# Colours: 'colours: teal' (or a hue 0-360) in the .sl header, plus modes:
# 'colours: teal dark', 'colours: forest strong'. Every colour of the theme is
# computed in oklch from one hue, so a deck has one hue and its steps.
# Without 'colours:' the theme keeps its own colours (lavender band).
#
SL_HUES = {   # name: (hue, chroma of the accent)
    'blue': (250, 0.13), 'teal': (200, 0.11), 'forest': (155, 0.12), 'warm': (45, 0.13),
    'plum': (330, 0.12), 'lavender': (295, 0.10), 'slate': (250, 0.04), 'red': (25, 0.16),
}

SL_MODES = ('light', 'dark', 'strong')

def oklch_to_hex(L, C, h):
    """ oklch -> #RRGGBB; the chroma is reduced until the colour fits in sRGB """
    def rgb(C):
        a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
        l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
        m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
        s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
        return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
                -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
                -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)
    c = rgb(C)
    while C > 0 and not all(-1e-4 <= x <= 1 + 1e-4 for x in c):
        C = max(0.0, C - 0.002)
        c = rgb(C)
    def gamma(x):
        x = min(max(x, 0.0), 1.0)
        return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
    return ''.join('%02X' % round(255 * gamma(x)) for x in c)

def sl_palette(spec):
    """ \\definecolor lines for 'colours: <hue name or number> [dark|strong]' """
    words = re.findall(r'[\w.]+', spec.lower())
    hue = chroma = None
    mode = 'light'
    for w in words:
        if w in SL_HUES:
            hue, chroma = SL_HUES[w]
        elif w in SL_MODES:
            mode = w
        elif re.match(r'^\d+(\.\d+)?$', w):
            hue, chroma = float(w) % 360, 0.12
        else:
            raise SlError('colours: unknown "%s" (hues: %s, a number 0-360; modes: %s)' %
                          (w, ', '.join(SL_HUES), ', '.join(SL_MODES[1:])))
    if hue is None:
        raise SlError('colours: give a hue (%s, or a number 0-360)' % ', '.join(SL_HUES))

    t = min(chroma, 0.03) * 0.4     # how much of the hue the greys carry
    if mode == 'dark':
        roles = {
            'paper':    (0.21, chroma * 0.15, hue), # slide background
            'ink':      (0.94, t * 0.5, hue),      # text
            'lavender': (0.30, chroma * 0.30, hue), # title band, title and section slides
            'bandfg':   (0.96, t * 0.5, hue),      # text on the band
            'rowline':  (0.36, chroma * 0.20, hue), # table lines
            'codebg':   (0.27, chroma * 0.15, hue),
            'codedark': (0.15, chroma * 0.15, hue), # code blocks
            'codefg':   (0.88, chroma * 0.30, hue),
            'accent':   (0.75, chroma, hue),       # ==highlight==, links
            'bandaccent': (0.75, chroma, hue),     # ==highlight== on the band
            'note':      (0.74, chroma, hue),      # accent panels, timeline, step numbers
            'notesoft':  (0.30, chroma * 0.35, hue),
            'muted':     (0.50, t, hue),           # bar of a plain callout
            'mutedsoft': (0.27, chroma * 0.12, hue), # quiet panels
            'mute':      (0.70, t, hue),           # grey text
            'good':      (0.74, 0.13, 150),        # green and red keep their meaning
            'goodsoft':  (0.30, 0.04, 150),
            'bad':       (0.70, 0.15, 25),
            'badsoft':   (0.30, 0.045, 25),
        }
    else:
        roles = {
            'paper':    (1.00, 0.0, hue),
            'ink':      (0.18, t, hue),
            'lavender': (0.93, chroma * 0.22, hue),
            'bandfg':   (0.18, t, hue),
            'rowline':  (0.90, chroma * 0.20, hue),
            'codebg':   (0.955, chroma * 0.12, hue),
            'codedark': (0.25, chroma * 0.25, hue),
            'codefg':   (0.88, chroma * 0.35, hue),
            'accent':   (0.55, chroma, hue),
            'bandaccent': (0.55, chroma, hue),
            'note':      (0.50, chroma, hue),
            'notesoft':  (0.955, chroma * 0.22, hue),
            'muted':     (0.78, t, hue),
            'mutedsoft': (0.965, max(t, chroma * 0.05), hue),
            'mute':      (0.50, t * 1.5, hue),
            'good':      (0.57, 0.13, 150),
            'goodsoft':  (0.955, 0.035, 150),
            'bad':       (0.57, 0.17, 25),
            'badsoft':   (0.955, 0.03, 25),
        }
        if mode == 'strong':   # band filled with the accent, white title
            roles['lavender'] = (0.45, chroma, hue)
            roles['bandfg'] = (0.99, t * 0.5, hue)
            roles['bandaccent'] = (0.82, chroma * 1.2, hue)
    return [r'\definecolor{mini-%s}{HTML}{%s}' % (name, oklch_to_hex(*lch)) for name, lch in roles.items()]
