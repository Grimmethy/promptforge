"""Recipe routes in server/app.py: list, get, POST (validation and overwrite guard), and POST /api/generate with a recipe (job dict, seed rules, slot checks, unknown recipe 404).
comfy.start is replaced by a fake that records the job, so ComfyUI is never called. Recipe files live in a temp folder.
Run from the repo root:  .venv/bin/python -m unittest tests.test_recipes_routes"""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "server"))
import app as pf_app  # noqa: E402
from core import recipes as recipes_mod  # noqa: E402

RECIPE = {"name": "goat-watercolor", "engine": "krea2", "model": "krea2:k.safetensors",
          "width": 768, "height": 512, "steps": 8, "cfg": 1.0,
          "weights": {"subject": 1.0},
          "slots": {"subject": "what is in the picture", "style": "the look"},
          "template": "a {subject} in {style} style", "example_seed": 1234}
FILLED = {"subject": "goat", "style": "watercolor"}


class RecipeRoutes(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="recipes-test-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        p = mock.patch.object(recipes_mod, "recipes_dir", return_value=self.dir)
        p.start()
        self.addCleanup(p.stop)
        self.jobs = []

        def fake_start(job, gallery_dir):
            self.jobs.append(job)
            return "job-test"
        p = mock.patch.object(pf_app.comfy, "start", side_effect=fake_start)
        p.start()
        self.addCleanup(p.stop)
        self.client = pf_app.app.test_client()
        recipes_mod.save_recipe(RECIPE, dir=self.dir)

    def generate(self, body):
        return self.client.post("/api/generate", json=body)

    def test_list_returns_a_json_list(self):
        r = self.client.get("/api/recipes")
        self.assertEqual(r.status_code, 200)
        self.assertIsInstance(r.get_json(), list)
        self.assertEqual([d["name"] for d in r.get_json()], ["goat-watercolor"])

    def test_get_known_recipe(self):
        r = self.client.get("/api/recipes/goat-watercolor")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["template"], RECIPE["template"])

    def test_get_unknown_recipe_is_404(self):
        self.assertEqual(self.client.get("/api/recipes/no-such").status_code, 404)

    def test_post_invalid_recipe_is_400_with_problems(self):
        r = self.client.post("/api/recipes", json={"name": "bad"})
        self.assertEqual(r.status_code, 400)
        problems = r.get_json()["problems"]
        self.assertIsInstance(problems, list)
        self.assertTrue(problems)

    def test_post_valid_recipe_succeeds(self):
        r = self.client.post("/api/recipes", json={**RECIPE, "name": "new-one"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.client.get("/api/recipes/new-one").status_code, 200)

    def test_post_over_an_existing_name_is_refused(self):
        r = self.client.post("/api/recipes", json={**RECIPE, "template": "a {subject} in {style} look"})
        self.assertEqual(r.status_code, 409)
        self.assertEqual(recipes_mod.get_recipe("goat-watercolor")["template"], RECIPE["template"])

    def test_generate_with_recipe_builds_the_krea2_job(self):
        r = self.generate({"recipe": "goat-watercolor", "slots": FILLED})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(self.jobs), 1)
        job = self.jobs[0]
        for key in ("model", "loras", "sampler", "scheduler", "steps", "cfg", "width", "height", "prompt_text"):
            self.assertIn(key, job)
        self.assertEqual(job["prompt_text"], "a goat in watercolor style")
        self.assertEqual((job["model"], job["steps"], job["cfg"], job["width"], job["height"]),
                         ("krea2:k.safetensors", 8, 1.0, 768, 512))
        self.assertEqual(r.get_json()["job_id"], "job-test")

    def test_unknown_recipe_on_generate_is_404_and_nothing_submits(self):
        r = self.generate({"recipe": "no-such", "slots": {}})
        self.assertEqual(r.status_code, 404)
        self.assertEqual(self.jobs, [])

    def test_explicit_seed_is_used_as_given(self):
        self.generate({"recipe": "goat-watercolor", "slots": FILLED, "seed": 99, "use_example_seed": True})
        self.assertEqual(self.jobs[0]["seed"], 99)

    def test_use_example_seed_selects_the_recipe_seed(self):
        self.generate({"recipe": "goat-watercolor", "slots": FILLED, "use_example_seed": True})
        self.assertEqual(self.jobs[0]["seed"], 1234)

    def test_no_seed_means_the_default_not_the_example(self):
        r = self.generate({"recipe": "goat-watercolor", "slots": FILLED})
        self.assertEqual(r.status_code, 200)
        self.assertNotEqual(self.jobs[0]["seed"], 1234)

    def test_non_integer_seed_is_400(self):
        r = self.generate({"recipe": "goat-watercolor", "slots": FILLED, "seed": "7"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.jobs, [])

    def test_use_example_seed_without_example_seed_is_400(self):
        no_seed = {k: v for k, v in RECIPE.items() if k != "example_seed"}
        recipes_mod.save_recipe({**no_seed, "name": "no-seed"}, dir=self.dir)
        r = self.generate({"recipe": "no-seed", "slots": FILLED, "use_example_seed": True})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.jobs, [])

    def test_extra_slot_is_400_with_problems(self):
        r = self.generate({"recipe": "goat-watercolor", "slots": {**FILLED, "extra": "x"}})
        self.assertEqual(r.status_code, 400)
        self.assertTrue(any("extra" in p for p in r.get_json()["problems"]))
        self.assertEqual(self.jobs, [])

    def test_missing_slot_is_400_with_problems(self):
        r = self.generate({"recipe": "goat-watercolor", "slots": {"subject": "goat"}})
        self.assertEqual(r.status_code, 400)
        self.assertTrue(any("style" in p for p in r.get_json()["problems"]))
        self.assertEqual(self.jobs, [])


if __name__ == "__main__":
    unittest.main()
