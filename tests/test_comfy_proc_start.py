"""ComfyUI start bookkeeping (server/core/comfy_proc.py): comfy_started_at() is recorded on a
cold start, and a failed start raises ComfyUnavailable carrying a reason and the log tail.

Run: .venv/bin/python -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import time
import types
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
from core import comfy_proc as cp  # noqa: E402

_NAMES = (
    "comfy_up", "spawn_comfyui", "refuse_if_foreign", "plan_comfyui_placement",
    "lease_acquire", "lease_release", "evict_ollama_models", "gpu_inventory",
    "COMFY_LOG", "COMFY_START_TIMEOUT_S", "_comfy_started_at",
)


class StartBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = {n: getattr(cp, n) for n in _NAMES}
        self.saved_sleep = cp.time.sleep
        self.released = 0
        self.spawned = []
        self.up = [False]
        cp.COMFY_LOG = os.path.join(self.tmp.name, "comfy.log")
        cp.COMFY_START_TIMEOUT_S = 0          # a not-ready start fails immediately
        cp.time.sleep = lambda s: None
        cp._comfy_started_at = None
        cp.comfy_up = lambda timeout=2: self.up[0]
        cp.refuse_if_foreign = lambda: None
        cp.plan_comfyui_placement = lambda: types.SimpleNamespace(
            need_eviction=True, evict_names=["m"], target_gpu=0)
        cp.lease_acquire = lambda job_id=None: True
        cp.lease_release = self._release
        cp.evict_ollama_models = lambda names: None
        cp.gpu_inventory = lambda: [{"index": 0, "free_mb": 99999, "total_mb": 99999}]
        cp.spawn_comfyui = self._spawn

    def tearDown(self):
        for n, v in self.saved.items():
            setattr(cp, n, v)
        cp.time.sleep = self.saved_sleep
        self.tmp.cleanup()

    def _release(self):
        self.released += 1

    def _spawn(self, gpu):
        self.spawned.append(gpu)

    def write_log(self, n):
        with open(cp.COMFY_LOG, "w") as f:
            for i in range(n):
                f.write(f"line {i}\n")


class StartedAt(StartBase):
    def test_none_before_any_start(self):
        self.assertIsNone(cp.comfy_started_at())

    def test_set_on_cold_start(self):
        cp.COMFY_START_TIMEOUT_S = 5
        cp.spawn_comfyui = lambda gpu: self.up.__setitem__(0, True)
        before = time.time()
        r = cp.ensure_comfyui_ready(job_id="j")
        self.assertTrue(r["started"])
        t = cp.comfy_started_at()
        self.assertIsInstance(t, float)
        self.assertGreaterEqual(t, before)

    def test_unchanged_when_already_up(self):
        cp._comfy_started_at = 123.0
        self.up[0] = True
        r = cp.ensure_comfyui_ready(job_id="j")
        self.assertFalse(r["started"])
        self.assertEqual(self.spawned, [])
        self.assertEqual(cp.comfy_started_at(), 123.0)

    def test_reset_on_failed_restart(self):
        cp._comfy_started_at = 123.0
        with self.assertRaises(cp.ComfyUnavailable):
            cp.ensure_comfyui_ready(job_id="j")
        self.assertIsNone(cp.comfy_started_at())


class FailureDetails(StartBase):
    def test_timeout_has_reason_log_tail_and_releases_lease(self):
        self.write_log(100)
        with self.assertRaises(cp.ComfyUnavailable) as cm:
            cp.ensure_comfyui_ready(job_id="j")
        exc = cm.exception
        self.assertIsInstance(exc.reason, str)
        self.assertTrue(exc.reason)
        self.assertIsInstance(exc.log_tail, list)
        self.assertTrue(all(isinstance(x, str) for x in exc.log_tail))
        self.assertTrue(0 < len(exc.log_tail) <= 40)
        self.assertEqual(exc.log_tail[-1].strip(), "line 99")
        self.assertEqual(self.released, 1)
        self.assertIn("did not become ready", str(exc))

    def test_oserror_is_wrapped(self):
        self.write_log(3)

        def boom(gpu):
            raise OSError("boom")
        cp.spawn_comfyui = boom
        with self.assertRaises(cp.ComfyUnavailable) as cm:
            cp.ensure_comfyui_ready(job_id="j")
        exc = cm.exception
        self.assertIsInstance(exc.__cause__, OSError)
        self.assertIn("boom", str(exc))
        self.assertTrue(exc.reason)
        self.assertEqual(exc.log_tail[-1].strip(), "line 2")
        self.assertEqual(self.released, 1)

    def test_missing_log_file_gives_empty_tail(self):
        self.assertFalse(os.path.exists(cp.COMFY_LOG))
        self.assertEqual(cp._log_tail_lines(), [])
        with self.assertRaises(cp.ComfyUnavailable) as cm:
            cp.ensure_comfyui_ready(job_id="j")
        self.assertEqual(cm.exception.log_tail, [])

    def test_unreasoned_unavailable_gets_default_reason_and_tail(self):
        self.write_log(5)

        def boom(gpu):
            raise cp.ComfyUnavailable("no reason given")
        cp.spawn_comfyui = boom
        with self.assertRaises(cp.ComfyUnavailable) as cm:
            cp.ensure_comfyui_ready(job_id="j")
        exc = cm.exception
        self.assertEqual(exc.reason, "unavailable")
        self.assertEqual(exc.log_tail[-1].strip(), "line 4")
        self.assertEqual(self.released, 1)

    def test_log_tail_lines_caps_at_n(self):
        self.write_log(100)
        self.assertEqual(len(cp._log_tail_lines(5)), 5)
        self.assertEqual(len(cp._log_tail_lines()), 40)


_real_time, _real_sleep = time.time, time.sleep


class _FakeClock:
    def __init__(self):
        self.t = 1_800_000_000.0
        self.on_sleep = None

    def time(self):
        return self.t

    def sleep(self, s):
        self.t += s
        if self.on_sleep:
            self.on_sleep(self.t)


class SilentLogLimit(StartBase):
    """The start limit counts from the last growth of COMFY_LOG, not from spawn."""

    def setUp(self):
        super().setUp()
        self.clock = _FakeClock()
        cp.time.time = self.clock.time
        cp.time.sleep = self.clock.sleep
        self.addCleanup(self._restore_time)

    def _restore_time(self):
        cp.time.time = _real_time
        cp.time.sleep = _real_sleep

    def append_log(self, line):
        with open(cp.COMFY_LOG, "a") as f:
            f.write(line + "\n")

    def test_growing_log_outlasts_limit(self):
        cp.COMFY_START_TIMEOUT_S = 300
        next_growth = [self.clock.t + 200]

        def on_sleep(t):
            while t >= next_growth[0]:
                self.append_log(f"progress at {next_growth[0]}")
                next_growth[0] += 200
        self.clock.on_sleep = on_sleep
        cp.comfy_up = lambda timeout=2: self.clock.t >= self.clock.t0 + 900
        self.clock.t0 = self.clock.t
        r = cp.ensure_comfyui_ready(job_id="j")
        self.assertTrue(r["started"])
        with open(cp.COMFY_LOG) as f:
            self.assertLess(sum(1 for _ in f), 10)   # the log grew a few times, about every 200 s

    def test_silent_log_fails_after_limit(self):
        cp.COMFY_START_TIMEOUT_S = 300
        cp.comfy_up = lambda timeout=2: False
        with self.assertRaises(cp.ComfyUnavailable) as cm:
            cp.ensure_comfyui_ready(job_id="j")
        self.assertIn("did not become ready", str(cm.exception))
        self.assertIn("silent for 302s", str(cm.exception))
        self.assertEqual(self.released, 1)

    def test_log_deleted_during_wait_does_not_raise_oserror(self):
        cp.COMFY_START_TIMEOUT_S = 5
        self.write_log(3)
        cp.spawn_comfyui = lambda gpu: os.remove(cp.COMFY_LOG)
        cp.comfy_up = lambda timeout=2: False
        with self.assertRaises(cp.ComfyUnavailable) as cm:
            cp.ensure_comfyui_ready(job_id="j")
        self.assertIn("did not become ready", str(cm.exception))
        self.assertEqual(cm.exception.log_tail, [])


class BackwardCompat(unittest.TestCase):
    def test_message_only_construction(self):
        exc = cp.ComfyUnavailable("x")
        self.assertEqual(str(exc), "x")
        self.assertIsInstance(exc, RuntimeError)
        self.assertEqual(exc.log_tail, [])


class InitCopiesTail(unittest.TestCase):
    def test_init_copies_log_tail(self):
        src = ["a"]
        exc = cp.ComfyUnavailable("x", reason="r", log_tail=src)
        self.assertIsNot(exc.log_tail, src)
        src.append("b")
        self.assertEqual(exc.log_tail, ["a"])


class Rewrap(StartBase):
    def test_rewrap_keeps_reason_and_log_tail(self):
        self.write_log(100)
        with self.assertRaises(cp.ComfyUnavailable) as cm:
            cp.ensure_comfyui_ready(job_id="j")
        orig = cm.exception
        new = cp.ComfyUnavailable.rewrap(orig, "outer context")
        self.assertIsInstance(new, cp.ComfyUnavailable)
        self.assertEqual(str(new), "outer context")
        self.assertEqual(new.reason, orig.reason)
        self.assertEqual(new.log_tail, orig.log_tail)
        self.assertTrue(new.log_tail)

    def test_rewrap_reason_override(self):
        orig = cp.ComfyUnavailable("x", reason="timeout", log_tail=["a"])
        new = cp.ComfyUnavailable.rewrap(orig, "y", reason="error")
        self.assertEqual(new.reason, "error")
        self.assertEqual(new.log_tail, ["a"])


if __name__ == "__main__":
    unittest.main()
