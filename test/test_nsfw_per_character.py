"""Per-character NSFW flag: a flagged character must not flag the next one.

Run: python3 test/test_nsfw_per_character.py  (no GPU, no ComfyUI).
"""
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "server"))
import app as pf  # noqa: E402
from core import data  # noqa: E402

BASE = {"characters": [], "theme": "", "style": "anime clean", "setting": "",
        "negative": "", "model": "x.safetensors"}


def _entry_in_overlay(category, key):
    # only the "aroused" expression is an NSFW overlay entry in this test
    return category == "expressions" and key == "aroused"


class PerCharacterNsfwTest(unittest.TestCase):
    def test_second_character_is_not_flagged_by_the_first(self):
        chars = [{"name": "A", "expression": "aroused"},
                 {"name": "B", "expression": "flat"}]
        with mock.patch.object(data, "outfit_in_overlay", return_value=False), \
                mock.patch.object(data, "entry_in_overlay", side_effect=_entry_in_overlay):
            j = pf.resolve_job({**BASE, "characters": chars})
        segs = j["char_segments"]
        self.assertEqual(len(segs), 2)
        self.assertIs(segs[0]["nsfw"], True)
        self.assertIs(segs[1]["nsfw"], False)

    def test_clean_characters_are_not_flagged(self):
        chars = [{"name": "A", "expression": "flat"},
                 {"name": "B", "expression": "flat"}]
        with mock.patch.object(data, "outfit_in_overlay", return_value=False), \
                mock.patch.object(data, "entry_in_overlay", side_effect=_entry_in_overlay):
            j = pf.resolve_job({**BASE, "characters": chars})
        self.assertEqual([s["nsfw"] for s in j["char_segments"]], [False, False])


if __name__ == "__main__":
    unittest.main(verbosity=2)
