import unittest

from clatex.sl.blocks import sl_blocks, sl_story_fields


def tex(lines):
    return '\n'.join(b for b in sl_blocks(lines) if isinstance(b, str))


class Callouts(unittest.TestCase):

    def test_plain(self):
        self.assertIn(r'\begin{slcallout}{muted}', tex(['> a remark']))

    def test_tones(self):
        for word, tone in (('bad', 'bad'), ('warn', 'bad'), ('good', 'good'), ('ok', 'good'), ('note', 'note')):
            self.assertIn(r'\begin{slcallout}{%s}' % tone, tex(['> %s: text' % word]))

    def test_tone_word_removed(self):
        self.assertNotIn('bad:', tex(['> bad: **The catch:** text']))

    def test_lines_continue_a_box(self):
        out = tex(['> first line', '> second line'])
        self.assertEqual(out.count(r'\begin{slcallout}'), 1)
        self.assertIn('first line\\\\\nsecond line', out)

    def test_a_tone_starts_a_new_box(self):
        out = tex(['> note: one', '> good: two', '> bad: three'])
        self.assertEqual(out.count(r'\begin{slcallout}'), 3)


class Story(unittest.TestCase):

    def test_fields_keep_math_bars(self):
        self.assertEqual(sl_story_fields(r'a | $|\eta|$ | c', 3), ['a', r'$|\eta|$', 'c'])

    def test_missing_fields_are_empty(self):
        self.assertEqual(sl_story_fields('a', 3), ['a', '', ''])

    def test_stats(self):
        out = tex(['stat: 120 | experiments', 'stat: ==87,654== | linked | as of Dec'])
        self.assertIn(r'\begin{slstats}{2}', out)
        self.assertIn(r'\slstat{mini-mutedsoft}{mini-ink}{120}{experiments}{}', out)
        self.assertIn(r'\slstat{mini-notesoft}{mini-note}{87,654}{linked}{as of Dec}', out)

    def test_steps_arrows_between(self):
        out = tex(['step: A | a', 'step accent: B | b', 'step: C | c'])
        self.assertIn(r'\slstep{mini-paper}{mini-rowline}{1}{A}{a}{1}', out)
        self.assertIn(r'\slstep{mini-notesoft}{mini-notesoft}{2}{B}{b}{1}', out)
        self.assertIn(r'\slstep{mini-paper}{mini-rowline}{3}{C}{c}{0}', out)   # last: no arrow

    def test_timeline_states(self):
        out = tex(['event: 2025 | A', 'event now: Today | B | detail', 'event next: 2027 | C'])
        self.assertIn(r'\begin{sltimeline}{3}', out)
        self.assertIn(r'\slevent{0}{done}{2025}{A}{}', out)
        self.assertIn(r'\slevent{1}{now}{Today}{B}{detail}', out)
        self.assertIn(r'\slevent{2}{next}{2027}{C}{}', out)

    def test_other_kind_ends_a_block(self):
        out = tex(['stat: 1 | a', 'step: B | b'])
        self.assertIn(r'\begin{slstats}{1}', out)
        self.assertIn(r'\begin{slsteps}{1}', out)


class Figures(unittest.TestCase):

    def test_plots_without_size_take_the_free_height(self):
        blocks = sl_blocks(['! a.pdf b.pdf', '! c.pdf'])
        self.assertEqual(blocks, [('figs', [(['a.pdf', 'b.pdf'], {}), (['c.pdf'], {})])])

    def test_fixed_size_is_rendered_directly(self):
        blocks = sl_blocks(['! a.pdf w=0.4'])
        self.assertIsInstance(blocks[0], str)
        self.assertIn(r'width=0.400\textwidth', blocks[0])


if __name__ == '__main__':
    unittest.main()
