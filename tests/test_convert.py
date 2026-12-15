import unittest

from clatex.sl.convert import sl_to_tex
from clatex.sl.expand import sl_expand, sl_mark_headers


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

    def test_preamble_lines(self):
        self.assertIn(r'\usepackage{xyz}', convert('\\usepackage{xyz}\n# A\n'))

    def test_code_frame_is_fragile(self):
        self.assertIn(r'\begin{frame}[fragile]{A}', convert('# A\n```\nx = 1\n```\n'))


    def test_center_and_vcenter(self):
        tex = convert('# A\n@center\nText\n\n# B\n- a\n@vcenter\n\n# C\n- c\n')
        a, b, c = tex.split(r'\begin{frame}')[-3:]
        # @center: fills above and below, centred lines; the directive is removed
        self.assertIn('\\centering\n\\slbody{1}\n\n\\vfill\n', a)
        self.assertIn('\\par\\vfill\n', a)
        self.assertNotIn('@center', a)
        # @vcenter (anywhere in the frame): only vertical, lists stay left aligned
        self.assertIn('\\raggedright\n\\slbody{1}\n\n\\vfill\n', b)
        self.assertNotIn('@vcenter', b)
        # other frames unchanged
        self.assertNotIn(r'\vfill', c)

    def test_center_in_code_block_is_code(self):
        tex = convert('# A\n```\n@center\n```\n')
        self.assertIn('@center', tex)
        self.assertNotIn(r'\vfill', tex)

if __name__ == '__main__':
    unittest.main()
