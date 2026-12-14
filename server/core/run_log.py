"""Timing records for render runs: one append-only JSONL file per run under <jobs root>/runs, and the summary computed from it.

Events: run_start, comfy_start, forge_on, gpu_acquire, picture, gpu_release, forge_off, run_end; all but run_start, picture and run_end carry `seconds`.
A record that cannot be written is reported and dropped: timing never stops a render."""
import datetime
import json
import os
import statistics
import time

SETUP = ("comfy_start", "forge_on", "gpu_acquire")
TEARDOWN = ("gpu_release", "forge_off")


def runs_dir(root):
    return os.path.join(root, "runs")


class RunLog:
    def __init__(self, root, run_id=None, now=time.time, out=print):
        self.now, self.out = now, out
        stamp = datetime.datetime.fromtimestamp(now(), tz=datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.run_id = run_id or "%s-%d" % (stamp, os.getpid())
        self.path = os.path.join(runs_dir(root), self.run_id + ".jsonl")

    def event(self, kind, **fields):
        row = dict(fields, kind=kind, at=round(self.now(), 3))
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row) + "\n")
        except (OSError, TypeError, ValueError) as exc:
            self.out("could not record %s timing: %s: %s" % (kind, exc.__class__.__name__, exc))


def settings_of(job):
    """What the card has to load for a job: (model, its LoRAs as stable text)."""
    return job.get("model"), json.dumps(job.get("loras") or [], sort_keys=True)


def swap_kind(previous, current):
    """What changed before a picture: 'first', 'checkpoint', 'lora' or 'none'."""
    if previous is None:
        return "first"
    if previous[0] != current[0]:
        return "checkpoint"
    return "lora" if previous[1] != current[1] else "none"


def read(path):
    rows = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    rows.append(row)
    except OSError:
        pass
    return rows


def latest_path(root):
    try:
        names = sorted(n for n in os.listdir(runs_dir(root)) if n.endswith(".jsonl"))
    except OSError:
        return None
    return os.path.join(runs_dir(root), names[-1]) if names else None


def _group(row):
    return row.get("model"), row.get("width"), row.get("height"), row.get("steps")


def summarize(rows):
    """Totals for one run. A swap's extra time is that picture's time above the median steady (no-swap) time for the same model, size and steps; a swap with no
    steady picture to compare with counts in `count` but not in `extra_seconds` (`measured` says how many did)."""
    spent = {k: sum(r.get("seconds") or 0 for r in rows if r.get("kind") == k) for k in SETUP + TEARDOWN}
    pictures = [r for r in rows if r.get("kind") == "picture"]
    ok = [r for r in pictures if r.get("ok")]
    steady = {}
    for r in ok:
        if r.get("swap") == "none":
            steady.setdefault(_group(r), []).append(r["seconds"])
    medians = {g: statistics.median(v) for g, v in steady.items()}
    swaps = {}
    for kind in ("first", "checkpoint", "lora"):
        hit = [r for r in ok if r.get("swap") == kind]
        extra = [max(0, r["seconds"] - medians[_group(r)]) for r in hit if _group(r) in medians]
        swaps[kind] = {"count": len(hit), "measured": len(extra), "extra_seconds": round(sum(extra), 1)}
    setup = {k: round(spent[k], 1) for k in SETUP}
    teardown = {k: round(spent[k], 1) for k in TEARDOWN}
    return {
        "setup": dict(setup, total=round(sum(setup.values()), 1)),
        "teardown": dict(teardown, total=round(sum(teardown.values()), 1)),
        "swaps": swaps,
        "pictures": {"ok": len(ok), "failed": len(pictures) - len(ok), "seconds": round(sum(r.get("seconds") or 0 for r in pictures), 1),
                     "steady": [{"model": g[0], "width": g[1], "height": g[2], "steps": g[3], "count": len(steady[g]), "median_seconds": round(m, 1)}
                                for g, m in sorted(medians.items(), key=str)]},
    }


def lines(summary):
    """The summary as short text, one fact a line."""
    s, t, p = summary["setup"], summary["teardown"], summary["pictures"]
    out = ["setup %ss (ComfyUI start %s, Forge mode %s, GPU session %s)" % (s["total"], s["comfy_start"], s["forge_on"], s["gpu_acquire"]),
           "teardown %ss (GPU release %s, Forge mode off %s)" % (t["total"], t["gpu_release"], t["forge_off"])]
    for kind, label in (("first", "first load"), ("checkpoint", "checkpoint swaps"), ("lora", "LoRA swaps")):
        w = summary["swaps"][kind]
        out.append("%s: %d, %ss extra (%d measured)" % (label, w["count"], w["extra_seconds"], w["measured"]))
    out.append("pictures: %d made, %d failed, %ss" % (p["ok"], p["failed"], p["seconds"]))
    for g in p["steady"]:
        out.append("  %s %sx%s %s steps: %ss each (middle of %d)" % (g["model"], g["width"], g["height"], g["steps"], g["median_seconds"], g["count"]))
    return out
