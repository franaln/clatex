import re
import unittest

from clatex.sl.expand import SlError
from clatex.sl.layout import sl_render_blocks, sl_render_frame_body


class Layout(unittest.TestCase):

    def test_text_only_is_not_measured(self):
        out = sl_render_blocks(['- a', '- b'], r'\slAvail')
        self.assertNotIn(r'\slsetfigh', out)
        self.assertNotIn(r'\slMeas', out)

    def test_plots_alone_fill_the_height(self):
        out = sl_render_blocks(['! a.pdf b.pdf'], r'\slAvail')
        # one row, no text: no gaps between text and plots
        self.assertIn(r'\slsetfigh{\slAvail}{1}{0}{0}', out)
        self.assertIn(r'height=\slFigH,keepaspectratio', out)
        # centred: fill above and below
        self.assertLess(out.index(r'\vskip 0pt plus 1fill'), out.index(r'\includegraphics'))
        self.assertTrue(out.rstrip().endswith(r'\vskip 0pt plus 1fill'))

    def test_text_above_and_below(self):
        out = sl_render_blocks(['- above', '! a.pdf', '- below'], r'\slAvail')
        # the text is measured; two gaps (text-plots, plots-text)
        self.assertIn(r'\setbox\slMeas\vbox', out)
        self.assertIn(r'\slsetfigh{\slAvail}{1}{2}{0}', out)
        self.assertEqual(out.count(r'\vskip\slGap plus 1fill'), 2)

    def test_rows_and_grid(self):
        out = sl_render_blocks(['! a b c d e f', '! g'], r'\slAvail')
        # 6 plots -> 3 per row -> 2 rows, plus one row: 3 rows, 2 gaps between rows
        self.assertIn(r'\slsetfigh{\slAvail}{3}{0}{2}', out)

    def test_fixed_size_plot_is_text(self):
        out = sl_render_blocks(['- a', '! a.pdf w=0.4'], r'\slAvail')
        self.assertNotIn(r'\slsetfigh', out)

    def test_columns_with_plots(self):
        out = sl_render_frame_body(['Lede', '::: 0.4', '- text', '::: 0.6', '! a.pdf', ':::'])
        self.assertIn(r'\slColH=\dimexpr 1\slFigH+0\slRowGap\relax', out)
        self.assertIn(r'\begin{minipage}[t][\slColH][t]{0.400\textwidth}\vspace{0pt}', out)
        self.assertIn(r'\slsetfigh{\slColH}{1}{0}{0}', out)

    def test_columns_without_plots_unchanged(self):
        out = sl_render_frame_body(['::: 0.5', '- a', '::: 0.5', '- b', ':::'])
        self.assertIn(r'\begin{minipage}[t]{0.500\textwidth}\vspace{0pt}', out)
        self.assertNotIn(r'\slColH', out)

    def test_columns_with_plots_aligned(self):
        out = sl_render_frame_body([':::{vc} 0.4', '- text', '::: 0.6', '! a.pdf', ':::'])
        self.assertIn(r'\begin{minipage}[t][\slColH][c]{0.400\textwidth}\vspace{0pt}', out)
        self.assertIn(r'\begin{minipage}[t][\slColH][t]{0.600\textwidth}\vspace{0pt}', out)

    def test_columns_without_plots_aligned(self):
        out = sl_render_frame_body([':::{b} 0.3', '- a', ':::{vc}', '- b', ':::'])
        # measured, then all as high as the tallest
        self.assertIn(r'\setbox\slMeas\hbox{', out)
        self.assertIn(r'\slColH=\dimexpr\ht\slMeas+\dp\slMeas\relax', out)
        self.assertIn(r'\begin{minipage}[t][\slColH][b]{0.300\textwidth}', out)
        self.assertIn(r'\begin{minipage}[t][\slColH][c]{0.700\textwidth}', out)
        self.assertNotIn(r'\slsetfigh', out)

    def test_plot_and_columns_without_plots(self):
        # the columns end with '%': it must not comment out the '}' of the measure
        for col in ('::: 0.5', ':::{vc} 0.5'):
            out = sl_render_frame_body(['! a.pdf', col, '- a', ':::'])
            code = '\n'.join(re.sub(r'(?<!\\)%.*', '', l) for l in out.split('\n'))
            self.assertEqual(code.count('{'), code.count('}'))

    def test_close_without_columns(self):
        with self.assertRaisesRegex(SlError, 'none is open'):
            sl_render_frame_body(['- a', ':::'])


if __name__ == '__main__':
    unittest.main()
