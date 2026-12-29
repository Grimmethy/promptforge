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


def _outfit_flagged_by_key(flagged_key):
    # only the outfit whose "key" matches is an NSFW overlay outfit in this test
    return lambda sel: (sel or {}).get("key") == flagged_key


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

    def test_outfit_overlay_on_first_character_only_flags_only_it(self):
        chars = [{"name": "A", "expression": "flat", "outfit": {"key": "a"}},
                 {"name": "B", "expression": "flat", "outfit": {"key": "b"}}]
        with mock.patch.object(data, "outfit_in_overlay", side_effect=_outfit_flagged_by_key("a")), \
                mock.patch.object(data, "entry_in_overlay", side_effect=_entry_in_overlay):
            j = pf.resolve_job({**BASE, "characters": chars})
        self.assertEqual([s["nsfw"] for s in j["char_segments"]], [True, False])

    def test_outfit_overlay_on_second_character_only_flags_only_it(self):
        chars = [{"name": "A", "expression": "flat", "outfit": {"key": "a"}},
                 {"name": "B", "expression": "flat", "outfit": {"key": "b"}}]
        with mock.patch.object(data, "outfit_in_overlay", side_effect=_outfit_flagged_by_key("b")), \
                mock.patch.object(data, "entry_in_overlay", side_effect=_entry_in_overlay):
            j = pf.resolve_job({**BASE, "characters": chars})
        self.assertEqual([s["nsfw"] for s in j["char_segments"]], [False, True])

    def test_expression_flag_on_second_character_only_flags_only_it(self):
        chars = [{"name": "A", "expression": "flat"},
                 {"name": "B", "expression": "aroused"}]
        with mock.patch.object(data, "outfit_in_overlay", return_value=False), \
                mock.patch.object(data, "entry_in_overlay", side_effect=_entry_in_overlay):
            j = pf.resolve_job({**BASE, "characters": chars})
        self.assertEqual([s["nsfw"] for s in j["char_segments"]], [False, True])


if __name__ == "__main__":
    unittest.main(verbosity=2)
