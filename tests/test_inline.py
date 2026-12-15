import unittest

from clatex.sl.inline import sl_inline


class Inline(unittest.TestCase):

    def test_escapes_outside_math(self):
        self.assertEqual(sl_inline('a_b & 50%'), r'a\_b \& 50\%')

    def test_math_untouched(self):
        self.assertEqual(sl_inline('$a_b$'), '$a_b$')

    def test_bold_and_highlight(self):
        self.assertEqual(sl_inline('**bold** and ==hl=='), r'\textbf{bold} and \cemph{hl}')

    def test_code(self):
        self.assertEqual(sl_inline('`x_y`'), r'\code{x\_y}')

    def test_arrows(self):
        self.assertEqual(sl_inline('a -> b => c'), r'a $\to$ b $\Rightarrow$ c')

    def test_links(self):
        self.assertEqual(sl_inline('[text](https://x.org/a_b)'), r'\llink{https://x.org/a_b}{text}')
        url = 'https://indico.cern.ch/event/1'
        self.assertEqual(sl_inline('see ' + url), r'see \llink{%s}{%s}' % (url, url))

    def test_commands_kept(self):
        self.assertEqual(sl_inline(r'\pt{} and \gev'), r'\pt{} and \gev')


if __name__ == '__main__':
    unittest.main()
