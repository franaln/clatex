import os
import unittest
from unittest import mock

from clatex import config


class TestBuildDir(unittest.TestCase):

    def test_per_directory(self):
        with mock.patch.dict(os.environ, {'XDG_CACHE_HOME': '/cache'}), mock.patch.object(config.sys, 'platform', 'linux'):
            a = config.build_dir('/talks/2026/a')
            b = config.build_dir('/talks/2026/b')
            self.assertTrue(a.startswith('/cache/clatex/a-'))
            self.assertNotEqual(a, b)
            self.assertEqual(a, config.build_dir('/talks/2026/a'))

    def test_same_name_different_path(self):
        self.assertNotEqual(config.build_dir('/x/talk'), config.build_dir('/y/talk'))

    def test_odd_names(self):
        d = config.build_dir('/tmp/my talk (v2)')
        self.assertNotIn(' ', os.path.basename(d))


if __name__ == '__main__':
    unittest.main()
