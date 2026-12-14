import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "server"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from core import jobs, run_log  # noqa: E402
from scripts.jobs import runner, window_run  # noqa: E402


class Clock:
    def __init__(self):
        self.t = 1_800_000_000.0

    def __call__(self):
        return self.t


class Gen:
    data = b"x"
    name = "pic.png"


class PF:
    """Each call takes the next duration from `takes` on the fake clock."""

    def __init__(self, clock, takes):
        self.clock, self.takes = clock, list(takes)

    def gpu_acquire(self, owner):
        self.clock.t += 7

    def gpu_release(self):
        self.clock.t += 3

    def models(self):
        return []

    def generate(self, spec):
        self.clock.t += self.takes.pop(0)
        return Gen()


def spec(model, seeds, loras=None):
    out = {"requester": "r", "purpose": "p", "commercial": False, "priority": "normal", "needed_by": None, "model": model, "width": 512, "height": 512,
           "positive": "a", "negative": "b", "steps": 8, "cfg": 4.5, "seeds": seeds, "destination": {"kind": "copy-dir", "path": "/nowhere"}}
    if loras:
        out["loras"] = loras
    return out


class RunLogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.clock = Clock()
        patch = mock.patch.object(runner, "good_image", lambda data: True)
        patch.start()
        self.addCleanup(patch.stop)

    def test_swap_kinds(self):
        a, b, c = ("m1", "[]"), ("m1", '["x"]'), ("m2", "[]")
        self.assertEqual([run_log.swap_kind(None, a), run_log.swap_kind(a, a), run_log.swap_kind(a, b), run_log.swap_kind(b, c)],
                         ["first", "none", "lora", "checkpoint"])

    def test_a_window_run_records_setup_pictures_swaps_and_teardown(self):
        store = jobs.JobStore(self.root)
        store.add(spec("m1", [1, 2, 3]))
        store.add(spec("m2", [4, 5]))
        pf = PF(self.clock, [20, 5, 5, 30, 5])
        states = [(200, {"paused": True, "gpuSession": {"active": True}}), (200, {"paused": False})]

        def post(path, body):
            self.clock.t += 2
            return 202, {}

        rc = window_run.supervise(store, 1, post=post, get=lambda path: states.pop(0), sleep=lambda s: None, now=self.clock, out=lambda line: None,
                                  run_fn=lambda **kw: runner.run(store, pf, now=self.clock, out=lambda line: None, wait=lambda *a: True,
                                                                                   run_log=run_log.RunLog(self.root, "fixed", now=self.clock), **kw))
        self.assertEqual(rc, 0)
        rows = run_log.read(os.path.join(run_log.runs_dir(self.root), "fixed.jsonl"))
        self.assertEqual([r["swap"] for r in rows if r["kind"] == "picture"], ["first", "none", "none", "checkpoint", "none"])
        total = run_log.summarize(rows)
        self.assertEqual(total["setup"]["gpu_acquire"], 7)
        self.assertEqual(total["teardown"]["gpu_release"], 3)
        self.assertEqual(total["swaps"]["first"], {"count": 1, "measured": 1, "extra_seconds": 15})
        self.assertEqual(total["swaps"]["checkpoint"], {"count": 1, "measured": 1, "extra_seconds": 25})

    def test_a_record_that_cannot_be_written_is_reported_and_does_not_raise(self):
        blocker = os.path.join(self.root, "runs")
        open(blocker, "w").close()
        said = []
        run_log.RunLog(self.root, "x", out=said.append).event("run_start")
        self.assertEqual(len(said), 1)


if __name__ == "__main__":
    unittest.main()
