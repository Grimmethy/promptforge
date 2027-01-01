import os
import sys
import tempfile
import unittest
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(_HERE), 'server', 'core'))

import cf_characters  # noqa: E402

BAD = '---\nname: [unclosed\nweight: 1\n---\n## Keywords\n1girl, red hair\n'
GOOD = '---\nname: Cindy\nweight: 1\n---\n## Keywords\n1girl, red hair\n'


class ParseErrorWarningTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def _write(self, name, text):
        p = os.path.join(self.tmp.name, name)
        with open(p, 'w', encoding='utf-8') as fh:
            fh.write(text)
        return p

    def test_malformed_frontmatter_logs_one_warning_with_path(self):
        p = self._write('bad.md', BAD)
        with mock.patch.object(cf_characters.log, 'warning') as warn:
            cf_characters._load(p)
        self.assertEqual(warn.call_count, 1)
        self.assertIn(p, warn.call_args[0])

    def test_valid_frontmatter_logs_no_parse_error(self):
        p = self._write('good.md', GOOD)
        with mock.patch.object(cf_characters.log, 'warning') as warn:
            cf_characters._load(p)
        warn.assert_not_called()

    def test_malformed_file_keeps_base_and_same_keys(self):
        bad = cf_characters._load(self._write('bad.md', BAD))
        good = cf_characters._load(self._write('good.md', GOOD))
        self.assertEqual(bad['base'], '1girl, red hair')
        self.assertEqual(set(bad), set(good))
        self.assertNotIn('_parse_error', bad)

    def test_each_malformed_file_logs_its_own_warning(self):
        # A global 'already warned' flag would suppress the second warning.
        p1 = self._write('bad1.md', BAD)
        p2 = self._write('bad2.md', BAD)
        with mock.patch.object(cf_characters.log, 'warning') as warn:
            cf_characters._load(p1)
            cf_characters._load(p2)
        self.assertEqual(warn.call_count, 2)
        self.assertIn(p1, warn.call_args_list[0][0])
        self.assertIn(p2, warn.call_args_list[1][0])

    def test_warning_names_file_not_directory(self):
        # Replacing the path argument with the containing directory must fail.
        p = self._write('bad.md', BAD)
        with mock.patch.object(cf_characters.log, 'warning') as warn:
            cf_characters._load(p)
        args = warn.call_args[0]
        self.assertIn(p, args)
        self.assertNotIn(self.tmp.name, args)

    def test_parse_error_does_not_leak_into_next_load(self):
        # Loading a malformed file first must not change the result for a good file after it.
        with mock.patch.object(cf_characters.log, 'warning') as warn:
            cf_characters._load(self._write('bad.md', BAD))
            good = cf_characters._load(self._write('good.md', GOOD))
        self.assertEqual(warn.call_count, 1)
        self.assertNotIn('_parse_error', good)
        self.assertEqual(good['base'], '1girl, red hair')
        self.assertEqual(good['name'], 'Cindy')


if __name__ == '__main__':
    unittest.main()
