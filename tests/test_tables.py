import unittest

from clatex.sl.tables import sl_split_row, sl_render_table


class SplitRow(unittest.TestCase):

    def test_plain(self):
        self.assertEqual(sl_split_row('| a | b | c |'), (['a', 'b', 'c'], {}))

    def test_options_after_last_bar(self):
        self.assertEqual(sl_split_row('| a | b | scale=0.6 w=0.8'), (['a', 'b'], {'scale': '0.6', 'w': '0.8'}))

    def test_bar_inside_math_is_not_a_column(self):
        self.assertEqual(sl_split_row(r'| Region | $|\eta|$ | SF |')[0], ['Region', r'$|\eta|$', 'SF'])

    def test_bar_inside_code_and_escaped(self):
        cells, _ = sl_split_row(r'| a \| b | `x|y` | $\$5$ |')
        self.assertEqual(cells, [r'a \| b', '`x|y`', r'$\$5$'])

    def test_alignment_row(self):
        self.assertEqual(sl_split_row('|---|:-:|--:|')[0], ['---', ':-:', '--:'])


class RenderTable(unittest.TestCase):

    def test_alignment_and_header(self):
        tex = sl_render_table(['| A | B | C |', '|---|:-:|--:|', '| 1 | 2 | 3 |'])
        self.assertIn(r'\begin{tabular}{lcr}', tex)
        self.assertIn(r'\slhead{A} & \slhead{B} & \slhead{C} \\', tex)
        self.assertIn(r'1 & 2 & 3 \\', tex)

    def test_default_alignment(self):
        # first column left, the others centred
        tex = sl_render_table(['| A | B |', '|---|---|', '| 1 | 2 |'])
        self.assertIn(r'\begin{tabular}{lc}', tex)

    def test_math_cell_kept(self):
        tex = sl_render_table([r'| R | $|\eta|$ |', '|---|---|', '| a | b |'])
        self.assertIn(r'\slhead{$|\eta|$}', tex)

    def test_scale(self):
        tex = sl_render_table(['| A | B | scale=0.6', '|---|---|', '| 1 | 2 |'])
        self.assertIn(r'\scalebox{0.6}', tex)


if __name__ == '__main__':
    unittest.main()
