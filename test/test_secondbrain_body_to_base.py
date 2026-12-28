"""Second Brain body parsing: _body_to_base() section extraction at end of file and before the next heading. Pure function, synthetic strings only; no vault, no network. Run with:  .venv/bin/python -m unittest test.test_secondbrain_body_to_base"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server"))
from core import secondbrain  # noqa: E402
from core import data  # noqa: E402


class BodyToBaseTest(unittest.TestCase):
    def test_keyword_section_at_eof_with_trailing_newline(self):
        text = "---\ntitle: x\n---\n## Keywords\ncyan fox, tall\n"
        self.assertEqual(secondbrain._body_to_base(text), data.normalize_kw("cyan fox, tall"))

    def test_following_notes_section_does_not_leak(self):
        text = "## Keywords\ncyan fox\n## Notes\nsecret plot\n"
        out = secondbrain._body_to_base(text)
        self.assertEqual(out, data.normalize_kw("cyan fox"))
        self.assertNotIn("secret plot", out)

    def test_body_without_keyword_section_is_whole_body_minus_headings_and_bullets(self):
        text = "# Name\nplain bullet\n- red hat\n"
        self.assertEqual(secondbrain._body_to_base(text), "plain bullet red hat")


if __name__ == "__main__":
    unittest.main()
