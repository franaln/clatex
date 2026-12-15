import unittest

from clatex.sl.expand import SlError, sl_expand, sl_mark_headers, sl_pop_mark


class Expand(unittest.TestCase):

    def test_for_values(self):
        self.assertEqual(sl_expand(['@for v in a b', '# T {v}', '@end']), ['# T a', '# T b'])

    def test_for_several_variables(self):
        out = sl_expand(['@for v, u in Reta:- Rphi:%', '- {v} [{u}]', '@end'])
        self.assertEqual(out, ['- Reta [-]', '- Rphi [%]'])

    def test_nested(self):
        out = sl_expand(['@for a in 1 2', '@for b in x y', '- {a}{b}', '@end', '@end'])
        self.assertEqual(out, ['- 1x', '- 1y', '- 2x', '- 2y'])

    def test_python_names_shared_with_for(self):
        out = sl_expand(['@python', 'xs = [1, 2]', '@end', '@for x in {xs}', '- {x}', '@end'])
        self.assertEqual(out, ['- 1', '- 2'])

    def test_python_prints_slides(self):
        out = sl_expand(['@python', 'print("# P")', '@end'])
        self.assertEqual([sl_pop_mark(l)[0] for l in out], ['# P'])

    def test_latex_braces_left_alone(self):
        self.assertEqual(sl_expand([r'\textbf{x}']), [r'\textbf{x}'])

    def test_missing_end(self):
        with self.assertRaises(SlError):
            sl_expand(['@for v in a b', '# T'])

    def test_end_without_block(self):
        with self.assertRaises(SlError):
            sl_expand(['@end'])

    def test_python_error_reports_line(self):
        with self.assertRaises(SlError) as e:
            sl_expand(['# a', '@python', 'x = 1/0', '@end'])
        self.assertIn('ZeroDivisionError', str(e.exception))


class Marks(unittest.TestCase):

    def test_header_lines_marked(self):
        lines = sl_mark_headers(['title: x', '', '# First', '- a', '# Second'])
        self.assertEqual(sl_pop_mark(lines[2]), ('# First', 3))
        self.assertEqual(sl_pop_mark(lines[4]), ('# Second', 5))
        self.assertEqual(sl_pop_mark(lines[3]), ('- a', None))

    def test_no_marks_in_code(self):
        lines = sl_mark_headers(['```', '# not a header', '```'])
        self.assertEqual(lines[1], '# not a header')


if __name__ == '__main__':
    unittest.main()
