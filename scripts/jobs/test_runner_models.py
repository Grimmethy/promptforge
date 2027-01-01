import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "server"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from scripts.jobs import runner  # noqa: E402


class FailingPF:
    """A pf whose model listing fails; any render attempt is recorded."""

    def __init__(self):
        self.generate_calls = 0

    def gpu_acquire(self, owner):
        pass

    def gpu_release(self):
        pass

    def models(self):
        raise RuntimeError("ComfyUI is down")

    def generate(self, spec):
        self.generate_calls += 1
        raise AssertionError("no picture may be rendered")


class QueueStore:
    def __init__(self, root):
        self.root = root
        self.set_calls = []

    def list(self, state=None):
        return [{"id": "HUB-1", "state": "queued"}] if state == "queued" else []

    def set_state(self, job_id, state, extra=None):
        self.set_calls.append((job_id, state))


class JobPFModelsTests(unittest.TestCase):
    def test_models_raises_when_call_fails(self):
        pf = runner.JobPF.__new__(runner.JobPF)
        with mock.patch.object(runner.JobPF, "_call", side_effect=OSError("connection refused")):
            with self.assertRaises(OSError):
                pf.models()

    def test_models_returns_string_names_on_success(self):
        pf = runner.JobPF.__new__(runner.JobPF)
        with mock.patch.object(runner.JobPF, "_call", return_value={"checkpoints": ["a.safetensors", 3]}):
            self.assertEqual(pf.models(), ["a.safetensors"])

    def test_models_returns_empty_list_when_checkpoints_missing_or_null(self):
        pf = runner.JobPF.__new__(runner.JobPF)
        with mock.patch.object(runner.JobPF, "_call", return_value={}):
            self.assertEqual(pf.models(), [])
        with mock.patch.object(runner.JobPF, "_call", return_value={"checkpoints": None}):
            self.assertEqual(pf.models(), [])


class RunModelListingTests(unittest.TestCase):
    def test_run_returns_1_and_renders_nothing(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        store = QueueStore(tmp.name)
        pf = FailingPF()
        lines, reasons = [], []
        code = runner.run(store, pf, out=lines.append, reasons=reasons, sleep=lambda s: None, now=lambda: 1_800_000_000.0)
        self.assertEqual(code, 1)
        self.assertTrue(any("could not list models from ComfyUI" in line for line in lines))
        self.assertEqual(len(reasons), 1)
        self.assertIn("could not list models from ComfyUI", reasons[0])
        self.assertEqual(pf.generate_calls, 0)
        self.assertEqual(store.set_calls, [])


if __name__ == "__main__":
    unittest.main()
