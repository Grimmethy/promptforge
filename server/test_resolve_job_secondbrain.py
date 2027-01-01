"""resolve_job: a secondbrain character with no note must fail the job, not build empty text.

Stubs secondbrain.get_character and assemble.character_segment; never reads
SECOND_BRAIN_DIR and never calls ComfyUI (the model is set explicitly).
"""

import os
import sys
import unittest
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import app as app_mod  # noqa: E402


def _spec(name):
    return {
        "model": "stub-model.safetensors",
        "characters": [{"source": "secondbrain", "name": name, "text": ""}],
    }


class ResolveJobSecondbrainTests(unittest.TestCase):

    def test_missing_note_raises_and_never_assembles(self):
        with mock.patch.object(app_mod.secondbrain, "get_character", return_value={}), \
             mock.patch.object(app_mod.assemble, "character_segment") as seg:
            with self.assertRaises(ValueError) as ctx:
                app_mod.resolve_job(_spec("Mira"))
        self.assertIn("Mira", str(ctx.exception))
        seg.assert_not_called()

    def test_note_with_base_builds_the_character_text(self):
        note = {"name": "Mira", "base": "red hair, green eyes"}
        with mock.patch.object(app_mod.secondbrain, "get_character", return_value=note), \
             mock.patch.object(app_mod.assemble, "character_segment",
                               return_value=("red hair, green eyes", "")) as seg:
            job = app_mod.resolve_job(_spec("Mira"))
        # first call is resolve_job's own; assemble() re-runs character_segment for negatives only
        self.assertEqual(seg.call_args_list[0][0][0]["text"], "red hair, green eyes")
        self.assertEqual(job["n_chars"], 1)

    def test_existing_note_with_empty_base_is_not_reported_missing(self):
        note = {"name": "Mira", "base": ""}
        with mock.patch.object(app_mod.secondbrain, "get_character", return_value=note), \
             mock.patch.object(app_mod.assemble, "character_segment",
                               return_value=("", "")) as seg:
            job = app_mod.resolve_job(_spec("Mira"))
        # resolve_job's own call is first; it must carry the empty base, not raise
        self.assertEqual(seg.call_args_list[0][0][0]["text"], "")
        self.assertEqual(job["n_chars"], 1)

    def test_missing_note_error_names_the_character(self):
        with mock.patch.object(app_mod.secondbrain, "get_character", return_value={}):
            with self.assertRaises(ValueError) as ctx:
                app_mod.resolve_job(_spec("Zed Otter"))
        self.assertIn("Zed Otter", str(ctx.exception))


    def test_lookup_uses_exact_character_name(self):
        with mock.patch.object(app_mod.secondbrain, "get_character",
                               return_value={"name": "Mira", "base": "x"}) as gc, \
             mock.patch.object(app_mod.assemble, "character_segment", return_value=("x", "")):
            app_mod.resolve_job(_spec("Mira"))
        gc.assert_called_once_with("Mira")

    def test_segment_is_saved_to_char_segments_exactly(self):
        note = {"name": "Mira", "base": "red hair"}
        with mock.patch.object(app_mod.secondbrain, "get_character", return_value=note), \
             mock.patch.object(app_mod.assemble, "character_segment", return_value=("SEG-RED", "")):
            job = app_mod.resolve_job(_spec("Mira"))
        self.assertEqual(job["char_segments"][0]["segment"], "SEG-RED")

    def test_missing_note_on_second_character_raises_exact_message(self):
        spec = {"model": "stub-model.safetensors", "characters": [
            {"source": "library", "name": "Ann", "text": "blue hair"},
            {"source": "secondbrain", "name": "Zed Otter", "text": ""}]}
        with mock.patch.object(app_mod.secondbrain, "get_character", return_value={}), \
             mock.patch.object(app_mod.assemble, "character_segment", return_value=("seg", "")):
            with self.assertRaises(ValueError) as ctx:
                app_mod.resolve_job(spec)
        self.assertEqual(str(ctx.exception),
                         "secondbrain character 'Zed Otter' has no note at Characters/Zed Otter.md")

    def test_library_character_never_looks_up_a_note(self):
        spec = {"model": "stub-model.safetensors",
                "characters": [{"source": "library", "name": "Ann", "text": "blue hair"}]}
        with mock.patch.object(app_mod.secondbrain, "get_character") as gc, \
             mock.patch.object(app_mod.assemble, "character_segment", return_value=("seg", "")):
            app_mod.resolve_job(spec)
        gc.assert_not_called()


if __name__ == "__main__":
    unittest.main()
