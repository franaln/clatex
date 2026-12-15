import re
import unittest

from clatex.sl.colours import SL_HUES, oklch_to_hex, sl_palette
from clatex.sl.expand import SlError


def lightness(hexcol):
    r, g, b = (int(hexcol[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


class Oklch(unittest.TestCase):

    def test_white_and_black(self):
        self.assertEqual(oklch_to_hex(1, 0, 0), 'FFFFFF')
        self.assertEqual(oklch_to_hex(0, 0, 0), '000000')

    def test_srgb_red(self):
        # oklch of #FF0000 (at the gamut edge: the chroma may be trimmed a little)
        r, g, b = (int(oklch_to_hex(0.628, 0.2577, 29.23)[i:i + 2], 16) for i in (0, 2, 4))
        self.assertGreater(r, 245)
        self.assertLess(max(g, b), 15)

    def test_out_of_gamut_is_clipped(self):
        self.assertRegex(oklch_to_hex(0.9, 0.4, 150), r'^[0-9A-F]{6}$')


class Palette(unittest.TestCase):

    def roles(self, spec):
        out = {}
        for line in sl_palette(spec):
            m = re.match(r'\\definecolor\{mini-(\w+)\}\{HTML\}\{([0-9A-F]{6})\}$', line)
            self.assertIsNotNone(m, line)
            out[m.group(1)] = m.group(2)
        return out

    def test_every_hue_and_mode(self):
        for hue in SL_HUES:
            for mode in ('', ' dark', ' strong'):
                roles = self.roles(hue + mode)
                for name in ('paper', 'ink', 'lavender', 'accent', 'good', 'bad', 'note'):
                    self.assertIn(name, roles)

    def test_numeric_hue(self):
        self.assertIn('accent', self.roles('200'))

    def test_dark_mode_inverts(self):
        light, dark = self.roles('teal'), self.roles('teal dark')
        self.assertGreater(lightness(light['paper']), lightness(light['ink']))
        self.assertLess(lightness(dark['paper']), lightness(dark['ink']))

    def test_strong_band_is_dark_with_light_title(self):
        roles = self.roles('forest strong')
        self.assertLess(lightness(roles['lavender']), lightness(roles['bandfg']))

    def test_unknown_name(self):
        with self.assertRaises(SlError):
            sl_palette('purple')

    def test_mode_without_hue(self):
        with self.assertRaises(SlError):
            sl_palette('dark')


if __name__ == '__main__':
    unittest.main()
