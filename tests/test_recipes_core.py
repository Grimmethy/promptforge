"""server/core/recipes.py: validation, atomic save, load and render (temp dirs only)."""
import copy
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from server.core import recipes  # noqa: E402

VALID = {
    "name": "triple-exposure-watercolor",
    "engine": "krea2",
    "width": 1024,
    "height": 768,
    "steps": 20,
    "cfg": 4.5,
    "loras": [{"name": "test.safetensors", "weight": 1.0, "trigger": "test_trigger"}],
    "slots": ["subject"],
    "prompt_template": "a watercolor painting of {subject}",
}


def _with(**changes):
    doc = copy.deepcopy(VALID)
    doc.update(changes)
    return doc


class ValidateRecipeTest(unittest.TestCase):
    def test_valid_recipe_has_no_problems(self):
        self.assertEqual(recipes.validate_recipe(VALID), [])

    def _assert_problem(self, doc, needle):
        problems = recipes.validate_recipe(doc)
        self.assertTrue(problems, "expected a problem")
        self.assertTrue(any(needle in p for p in problems),
                        f"no problem mentions {needle!r}: {problems}")

    def test_width_250_is_rejected(self):
        self._assert_problem(_with(width=250), "width")

    def test_steps_0_is_rejected(self):
        self._assert_problem(_with(steps=0), "steps")

    def test_cfg_31_is_rejected(self):
        self._assert_problem(_with(cfg=31), "cfg")

    def test_lora_weight_3_is_rejected(self):
        doc = copy.deepcopy(VALID)
        doc["loras"][0]["weight"] = 3
        problems = recipes.validate_recipe(doc)
        self.assertTrue(problems, "expected a problem")
        self.assertTrue(any("lora[0]" in p for p in problems),
                        f"no problem mentions lora[0]: {problems}")

    def test_non_krea2_engine_is_rejected(self):
        self._assert_problem(_with(engine="sd15"), "engine")

    def test_unsafe_slug_is_rejected(self):
        self._assert_problem(_with(name="Bad Name!"), "slug")

    def test_template_placeholder_missing_from_slots_is_rejected(self):
        doc = copy.deepcopy(VALID)
        doc["prompt_template"] = "a watercolor of {subject} in {setting}"
        self._assert_problem(doc, "setting")

    def test_slot_unused_in_template_is_rejected(self):
        doc = copy.deepcopy(VALID)
        doc["slots"] = ["subject", "extra"]
        self._assert_problem(doc, "extra")


class SaveRecipeTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="recipes-test-")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_existing_name_refused_then_overwritten(self):
        recipes.save_recipe(VALID, dir=self.dir)
        path = os.path.join(self.dir, VALID["name"] + ".yaml")
        with open(path, encoding="utf-8") as fh:
            original = fh.read()

        changed = _with(steps=30)
        with self.assertRaises(FileExistsError):
            recipes.save_recipe(changed, dir=self.dir)
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), original)

        recipes.save_recipe(changed, overwrite=True, dir=self.dir)
        loaded = recipes.load_recipes(self.dir)[VALID["name"]]
        self.assertEqual(loaded["steps"], 30)

    def test_failed_replace_leaves_no_target_and_no_temp(self):
        with mock.patch("server.core.recipes.os.replace",
                        side_effect=OSError("boom")):
            with self.assertRaises(OSError):
                recipes.save_recipe(VALID, dir=self.dir)
        self.assertFalse(os.path.exists(
            os.path.join(self.dir, VALID["name"] + ".yaml")))
        self.assertEqual(os.listdir(self.dir), [])

    def test_invalid_recipe_is_not_written(self):
        with self.assertRaises(ValueError):
            recipes.save_recipe(_with(width=250), dir=self.dir)
        self.assertEqual(os.listdir(self.dir), [])


class LoadRecipesTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="recipes-test-")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_missing_directory_returns_empty(self):
        self.assertEqual(recipes.load_recipes(
            os.path.join(self.dir, "absent")), {})

    def test_bad_file_is_reported_by_name(self):
        recipes.save_recipe(VALID, dir=self.dir)
        bad = os.path.join(self.dir, "broken.yaml")
        with open(bad, "w", encoding="utf-8") as fh:
            fh.write("name: [unclosed\n")
        with self.assertRaises(ValueError) as ctx:
            recipes.load_recipes(self.dir)
        self.assertIn("broken.yaml", str(ctx.exception))


class RenderPromptTest(unittest.TestCase):
    def test_missing_slot_is_named(self):
        with self.assertRaises(ValueError) as ctx:
            recipes.render_prompt(VALID, {})
        self.assertIn("subject", str(ctx.exception))

    def test_all_values_substituted(self):
        out = recipes.render_prompt(VALID, {"subject": "a heron"})
        self.assertEqual(out, "a watercolor painting of a heron")


if __name__ == "__main__":
    unittest.main()
