"""Tests for data._load_yaml(): parse errors raise, missing files return {}.
(python3 -m unittest discover -s test -p 'test_*.py'; no GPU, no ComfyUI)."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "server"))
from core import data  # noqa: E402


class LoadYamlTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def _write(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def test_invalid_yaml_raises_naming_the_file(self):
        path = self._write("broken.yaml", "themes: [unclosed\n  - x: : :\n")
        with self.assertRaises(ValueError) as cm:
            data._load_yaml(path)
        self.assertIn(path, str(cm.exception))

    def test_missing_file_returns_empty_dict(self):
        path = os.path.join(self.dir, "does_not_exist.yaml")
        self.assertEqual(data._load_yaml(path), {})

    def test_valid_non_dict_returns_empty_dict(self):
        path = self._write("list.yaml", "- a\n- b\n")
        self.assertEqual(data._load_yaml(path), {})

    def test_valid_dict_returns_mapping(self):
        path = self._write("ok.yaml", "themes:\n  none:\n    style: plain\n")
        self.assertEqual(data._load_yaml(path),
                         {"themes": {"none": {"style": "plain"}}})


if __name__ == "__main__":
    unittest.main()
