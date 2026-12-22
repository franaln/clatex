import re
import unittest

from clatex.sl.convert import sl_to_tex
from clatex.sl.expand import SlError, sl_expand, sl_mark_headers


def convert(text):
    return sl_to_tex('\n'.join(sl_expand(sl_mark_headers(text.split('\n')))))


class Convert(unittest.TestCase):

    def test_title_page_and_frames(self):
        tex = convert('title: Talk\nmeeting: M\n\n# First\n- a\n\n#\ntext\n')
        self.assertIn(r'\title{Talk}', tex)
        self.assertIn(r'\titlepage', tex)
        self.assertIn('\\slline{4}\n\\begin{frame}{First}', tex)
        self.assertIn(r'\slbody{1}', tex)
        self.assertIn('\\slline{7}\n\\begin{frame}{}', tex)
        self.assertIn(r'\slbody{0}', tex)

    def test_no_title_no_title_page(self):
        self.assertNotIn(r'\titlepage', convert('# A\n- a\n'))

    def test_section_and_backup(self):
        tex = convert('# A\n- a\n@backup\n#! Extra\n')
        self.assertIn(r'\backupbegin', tex)
        self.assertIn(r'\sectionframe{Extra}', tex)
        self.assertIn(r'\backupend', tex)

    def test_font_and_colours(self):
        self.assertIn(r'\usetheme[font=helvetica]{mini}', convert('# A\n'))
        tex = convert('font: noto\ncolours: teal dark\n# A\n')
        self.assertIn(r'\usetheme[font=noto]{mini}', tex)
        self.assertIn(r'\definecolor{mini-paper}', tex)

    def test_author_underlined(self):
        def author(text):
            tex = convert('author: %s\n# A\n' % text)
            return re.search(r'^\\author\{(.*)\}$', tex, re.M).group(1)
        self.assertEqual(author('A. One, {B. Two}, C. Three'), r'A. One, \slunderline{B. Two}, C. Three')
        self.assertEqual(author(r"{Jos\'{e} One}, B. Two"), r"\slunderline{Jos\'{e} One}, B. Two")
        # no braces, or the braces of LaTeX commands and accents: unchanged
        for text in ('A. One, B. Two', r"Garc{\'i}a, {\'A}lvaro", r'\textbf{A. One}, B. Two'):
            self.assertEqual(author(text), text)

    def test_preamble_lines(self):
        self.assertIn(r'\usepackage{xyz}', convert('\\usepackage{xyz}\n# A\n'))

    def test_code_frame_is_fragile(self):
        self.assertIn(r'\begin{frame}[fragile]{A}', convert('# A\n```\nx = 1\n```\n'))


    def test_centred_frames(self):
        tex = convert('#{c} A\nText\n\n#{vc} B\n- a\n\n# C\n- c\n\n#{c}\nText\n')
        a, b, c, d = tex.split(r'\begin{frame}')[-4:]
        # c: fills above and below, centred lines
        self.assertTrue(a.startswith('{A}'))
        self.assertIn('\\centering\n\\slbody{1}\n\n\\vfill\n', a)
        self.assertIn('\\par\\vfill\n', a)
        # vc: only vertical, lists stay left aligned
        self.assertTrue(b.startswith('{B}'))
        self.assertIn('\\raggedright\n\\slbody{1}\n\n\\vfill\n', b)
        # other frames unchanged
        self.assertNotIn(r'\vfill', c)
        # without title
        self.assertTrue(d.startswith('{}'))
        self.assertIn('\\centering\n\\slbody{0}\n\n\\vfill\n', d)

    def test_centred_frame_inside_for(self):
        # the loop variable 'c' does not replace the option
        tex = convert('@for c in x y\n#{c} T {c}\ntext\n@end\n')
        self.assertIn(r'\begin{frame}{T x}', tex)
        self.assertIn(r'\begin{frame}{T y}', tex)
        self.assertEqual(tex.count(r'\par\vfill'), 2)

    def test_column_options(self):
        def cols(header):
            tex = convert('# A\n%s\nleft\n::: 0.4\nright\n:::\n' % header)
            return tex.split(r'\begin{minipage}')[1:]
        # without option: top, left aligned, no common height
        a, b = cols('::: 0.6')
        self.assertTrue(a.startswith('[t]{0.600\\textwidth}\\vspace{0pt}\n\\raggedright'))
        # c: centred in both directions, the other column at the top
        tex = convert('# A\n:::{c} 0.6\nleft\n::: 0.4\nright\n:::\n')
        self.assertIn('[\\slColH][c]{0.600\\textwidth}\\vspace{0pt}\n\\centering\n', tex)
        self.assertIn('[\\slColH][t]{0.400\\textwidth}\\vspace{0pt}\n\\raggedright\n', tex)
        # vc: only vertically; b: bottom; width optional
        tex = convert('# A\n:::{vc}\nleft\n:::{b}\nright\n:::\n')
        self.assertIn('[\\slColH][c]{0.500\\textwidth}\\vspace{0pt}\n\\raggedright\n', tex)
        self.assertIn('[\\slColH][b]{0.500\\textwidth}\\vspace{0pt}\n\\raggedright\n', tex)

    def test_column_option_inside_for(self):
        tex = convert('@for c in x\n# A {c}\n:::{c} 0.5\n{c}\n:::\n@end\n')
        self.assertIn('[\\slColH][c]{0.500\\textwidth}', tex)

    def test_old_and_unknown_column_options(self):
        with self.assertRaisesRegex(SlError, r"line 3: '::: c' .*':::\{vc\} 0.6'"):
            convert('# A\n\n::: 0.6 c\nx\n:::\n')
        with self.assertRaisesRegex(SlError, r'line 2: .*:::\{t\}'):
            convert('# A\n:::{t} 0.6\nx\n:::\n')
        with self.assertRaisesRegex(SlError, r"unexpected 'x'"):
            convert('# A\n::: 0.6 x\nx\n:::\n')

    def test_unknown_frame_option(self):
        with self.assertRaisesRegex(SlError, r'line 3: .*#\{cv\}'):
            convert('# A\n\n#{cv} B\n')

    def test_old_center_directives(self):
        with self.assertRaisesRegex(SlError, r'line 2: @vcenter .*#\{vc\}'):
            convert('\n# A\n- a\n@vcenter\n')
        self.assertIn('@center', convert('# A\n```\n@center\n```\n'))


if __name__ == '__main__':
    unittest.main()
