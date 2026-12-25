import json
import os
import re
import unittest

from clatex.sl.convert import sl_to_tex
from clatex.sl.expand import sl_expand, sl_mark_headers

TEMPLATES = os.path.join(os.path.dirname(__file__), '..', 'vscode', 'templates.json')


def snippet_text(body):
    """ The snippet with its default values """
    s = '\n'.join(body)
    values = dict(re.findall(r'\$\{(\d+):([^}]*)\}', s))
    s = re.sub(r'\$\{\d+\|([^,|]*)[^}]*\|\}', r'\1', s)
    s = re.sub(r'\$\{\d+:([^}]*)\}', r'\1', s)
    s = re.sub(r'(?<!\\)\$(\d+)', lambda m: values.get(m.group(1), ''), s)
    return s.replace('\\$', '$')


class Templates(unittest.TestCase):
    """ The templates of the VS Code extension are valid .sl """

    def tex(self, name):
        text = snippet_text(self.templates[name]['body'])
        if not text.startswith(('#', '@')):
            text = '# Slide\n' + text
        return sl_to_tex('\n'.join(sl_expand(sl_mark_headers(text.split('\n')))))

    def setUp(self):
        with open(TEMPLATES, encoding='utf-8') as f:
            self.templates = json.load(f)

    def test_all_convert(self):
        for name in self.templates:
            with self.subTest(name):
                self.assertIn(r'\end{document}', self.tex(name))

    def test_syntax_is_recognised(self):
        self.assertEqual(self.tex('columns').count(r'\begin{minipage}'), 2)
        self.assertEqual(self.tex('columns3').count(r'\begin{minipage}'), 3)
        self.assertIn(r'\begin{tabular}', self.tex('table'))
        self.assertIn(r'\begin{frame}{Title a}', self.tex('for'))
        self.assertIn(r'\vfill', self.tex('centered'))
        self.assertIn(r'\sectionframe{Section}', self.tex('section'))
        for name in ('stat', 'step', 'event', 'callout'):
            self.assertNotRegex(self.tex(name), r'(?m)^(stat|step|event|>)')


if __name__ == '__main__':
    unittest.main()
