import os
import tempfile
import unittest

from clatex.sl.check import SlFrames, sl_check
from clatex.sl.convert import sl_to_tex
from clatex.sl.expand import sl_expand, sl_mark_headers

SL = 'title: T\n\n# Too long\n- a\n\n# Wide\n- b\n'


class Check(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self.dir.name)   # /var is a link to /private/var on macOS
        self.tex = os.path.join(self.root, 't.tex')
        with open(self.tex, 'w') as f:
            f.write(sl_to_tex('\n'.join(sl_expand(sl_mark_headers(SL.split('\n'))))))
        # messages give the .sl path relative to the current directory
        self.cwd = os.getcwd()
        os.chdir(self.root)
        self.frames = SlFrames(self.tex, os.path.join(self.root, 't.sl'))

    def tearDown(self):
        os.chdir(self.cwd)
        self.dir.cleanup()

    def frame(self, title):
        return next(f for f in self.frames.frames if f['title'] == title)

    def log(self, text):
        path = os.path.join(self.dir.name, 't.log')
        with open(path, 'w') as f:
            f.write(text)
        return path

    def test_frames(self):
        # title page, then the two frames with their .sl lines and pages
        self.assertEqual([(f['page'], f['src'], f['title']) for f in self.frames.frames],
                         [(1, None, ''), (2, 3, 'Too long'), (3, 6, 'Wide')])
        self.assertEqual(self.frames.where(self.frame('Wide')), 't.sl:6: p.3 "Wide"')

    def test_overflows(self):
        tall, wide = self.frame('Too long'), self.frame('Wide')
        log = self.log('SLCHECK size 400.0pt 200.0pt\n'
                       'Overfull \\vbox (50.0pt too high) detected at line %d\n\n'
                       'Overfull \\hbox (20.0pt too wide) in paragraph at lines %d--%d\n'
                       '\\TU/HelveticaNeue(0)/m/n/9 averyverylongword\n\n'
                       'Overfull \\hbox (0.5pt too wide) detected at line %d\n'
                       % (tall['end'], wide['end'], wide['end'], wide['end']))
        msgs = sl_check(log, self.frames)
        self.assertEqual(len(msgs), 2)   # 0.5pt is not reported
        self.assertIn('t.sl:3: p.2 "Too long": content too tall by 50pt (+25%)', msgs[0])
        self.assertIn('t.sl:6: p.3 "Wide": line too wide by 20pt: "averyverylongword"', msgs[1])

    def test_title_note(self):
        msgs = sl_check(self.log('SLCHECK title 6\n'), self.frames)
        self.assertEqual(msgs, ['t.sl:6: p.3 "Wide": title too long: shrunk to the smallest size, on two lines'])

    def test_clean_log(self):
        self.assertEqual(sl_check(self.log('nothing here\n'), self.frames), [])


if __name__ == '__main__':
    unittest.main()
