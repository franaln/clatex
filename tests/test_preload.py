import os
import tempfile
import unittest

from clatex import preload


class TestPreload(unittest.TestCase):

    def test_split_preamble(self):
        lines = [r'\documentclass{beamer}', r'\usepackage{x}', r'\begin{document}', 'a', r'\end{document}']
        self.assertEqual(preload.split_preamble(lines), 2)
        self.assertIsNone(preload.split_preamble([r'\documentclass{beamer}']))

    def test_key(self):
        argv = ['xelatex', '-jobname=x']
        k = preload.make_key(r'\documentclass{beamer}', argv)
        self.assertEqual(k, preload.make_key(r'\documentclass{beamer}', argv))
        self.assertNotEqual(k, preload.make_key(r'\documentclass{beamer}\title{b}', argv))
        self.assertNotEqual(k, preload.make_key(r'\documentclass{beamer}', ['lualatex', '-jobname=x']))

    def test_key_theme_files(self):
        with tempfile.TemporaryDirectory() as d:
            sty = os.path.join(d, 'beamerthememini.sty')
            open(sty, 'w').close()
            os.utime(sty, (1, 1))
            k = preload.make_key('', [], extra_dirs=[d])
            os.utime(sty, (2, 2))
            self.assertNotEqual(k, preload.make_key('', [], extra_dirs=[d]))

    def test_usable_paths(self):
        self.assertTrue(preload.usable_paths('/home/u/.cache/clatex/talk-1a2b', 'talk'))
        self.assertFalse(preload.usable_paths('/home/u/my talks/x', 'talk'))
        self.assertFalse(preload.usable_paths('/tmp/x', 'a%b'))

    def test_run_without_waiting_latex(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(preload.run(d, 'talk', [r'\begin{document}'], 'k'))
            self.assertEqual(preload.last_reason, 'no latex waiting')


if __name__ == '__main__':
    unittest.main()
