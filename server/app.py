"""PromptForge Studio — Flask backend.

Serves web/ and a /api/* surface over the ported PromptForge core. Generation is
delegated to ComfyUI (:8188) — see core/comfy.py (added next). Bind 127.0.0.1.
"""

import io
import json
import math
import logging
import os
import queue
import re
import threading
import time
import urllib.error
import urllib.request
import uuid
import zipfile

from flask import Flask, Response, jsonify, request, send_from_directory

from core import (assemble, cf_characters, clean, gallery_refs, gallery_sweep, handoff, library, comfy, comfy_proc, data, events, gallery_chars, gpu_client, gpu_session, imgmeta, licenses, link_targets, pose_ops,
                  randomizer, rig, secondbrain, themes, thumbs)
from core import loras as loras_mod
from core import model_importer
from core import civitai_session
from core import recipes as recipes_mod
from core import jobs_routes
from core.presets_cache import PresetsCache

logger = logging.getLogger(__name__)

_HERE = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(os.path.dirname(_HERE), "web")
# PROMPTFORGE_GALLERY_DIR lets a checkout/worktree serve the one real gallery: the images are gitignored,
# so a second worktree (the agent-manager-launched promptforge-manual) otherwise starts with an empty grid.
GALLERY_DIR = os.path.abspath(os.path.expanduser(
    os.environ.get("PROMPTFORGE_GALLERY_DIR") or os.path.join(os.path.dirname(_HERE), "gallery")))
COMFY_URL = os.environ.get("COMFY_URL", "http://127.0.0.1:8188").rstrip("/")

app = Flask(__name__, static_folder=None)


@app.after_request
def _no_frame_block(resp):
    # embedded as an <iframe> in the agent-manager dashboard
    resp.headers.pop("X-Frame-Options", None)
    # gallery images/thumbs are uuid-addressed -> cache them hard
    if resp.status_code == 200 and (request.path.startswith("/api/image/")
                                    or request.path.startswith("/api/thumb/")):
        resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    return resp


# --------------------------------------------------------------------- static

@app.route("/")
def index():
    return send_from_directory(WEB_DIR, "index.html")


@app.route("/<path:path>")
def static_files(path):
    if os.path.isfile(os.path.join(WEB_DIR, path)):
        return send_from_directory(WEB_DIR, path)
    return send_from_directory(WEB_DIR, "index.html")


# ----------------------------------------------------------------- comfy probe

def _comfy_get(path, timeout=4):
    with urllib.request.urlopen(f"{COMFY_URL}{path}", timeout=timeout) as r:
        return json.load(r)


def list_checkpoints():
    try:
        oi = _comfy_get("/object_info/CheckpointLoaderSimple")
        opts = oi["CheckpointLoaderSimple"]["input"]["required"]["ckpt_name"][0]
        return list(opts)
    except Exception as exc:
        logger.warning("list_checkpoints: ComfyUI checkpoint query failed: %s", exc)
        return []


def list_krea2_models():
    """Krea 2 diffusion models ComfyUI has in diffusion_models/, as "krea2:<file>" (comfy.KREA2_PREFIX): they are not checkpoints."""
    try:
        oi = _comfy_get("/object_info/UNETLoader")
        opts = oi["UNETLoader"]["input"]["required"]["unet_name"][0]
        return sorted(comfy.KREA2_PREFIX + n for n in opts if str(n).lower().startswith("krea2_"))
    except Exception as exc:
        logger.warning("list_krea2_models: ComfyUI UNETLoader query failed: %s", exc)
        return []


def list_models():
    """Every model a job can name: the SDXL checkpoints, then the Krea 2 diffusion models."""
    return list_checkpoints() + list_krea2_models()


def _comfy_log_tail(n=40):
    try:
        with open(comfy_proc.COMFY_LOG, "rb") as f:
            return b"".join(f.readlines()[-n:]).decode("utf-8", "replace")
    except OSError:
        return ""


def _comfy_extra_status():
    pid = comfy_proc.managed_pid()
    return {
        "managed": pid is not None,
        "pid": pid,
        "autostart": comfy_proc.COMFY_AUTOSTART,
        "autostarting": comfy.any_job_starting_comfyui(),
        "lease_held": comfy_proc.lease_held(),
    }


def _last_guard_event():
    """The last pipeline GPU guard stop/refusal, or None. Resolved lazily so app.py imports even if gpu_session lacks it."""
    fn = getattr(gpu_session, "get_last_guard_event", None)
    if not callable(fn):
        return None
    try:
        return fn()
    except Exception:  # noqa: BLE001
        return None


@app.route("/api/comfy/status")
def comfy_status():
    try:
        st = _comfy_get("/system_stats", timeout=3)
        dev = (st.get("devices") or [{}])[0]
        return jsonify({
            "up": True,
            "vram_free": dev.get("vram_free"),
            "vram_total": dev.get("vram_total"),
            "checkpoints": list_models(),
            "last_guard_event": _last_guard_event(),
            **_comfy_extra_status(),
        })
    except Exception as exc:  # noqa: BLE001
        return jsonify({
            "up": False, "error": str(exc), "checkpoints": [],
            "log_tail": _comfy_log_tail(),
            "last_guard_event": _last_guard_event(),
            **_comfy_extra_status(),
        })


# ------------------------------------------------------------ Forge GPU session (family exclusion)
# One HTTP surface for every Forge component (VideoForge, scripts, ...) so they need no shared code.
# Protocol: agent-manager-gpu-broker Docs/GPU_FAMILY_PROTOCOL.md (PromptForge Docs/GPU_FAMILY_PROTOCOL.md is a pointer). acquire = pipeline's model evicted + ComfyUI up; heartbeat while
# working; release = lease dropped and ComfyUI stopped; yield = the pipeline asking for the card back.

def _gpu_forward(method, path):
    """When PromptForge is a broker client (GPU_BROKER_URL set) its /api/gpu routes proxy to the broker: one session, never two."""
    body = request.get_json(silent=True) if method == "POST" else None
    status, payload = gpu_client.forward(method, path, body)
    return jsonify(payload), status


@app.route("/api/gpu/status")
def gpu_status():
    if gpu_client.enabled():
        return _gpu_forward("GET", "/api/gpu/status")
    return jsonify(gpu_session.status())


@app.route("/api/gpu/cards")
def gpu_cards():
    """The GPU cards the broker knows and who holds each, for a card picker. Only a broker knows cards: in-process PromptForge has the one local GPU."""
    if gpu_client.enabled():
        return _gpu_forward("GET", "/api/gpu/cards")
    return jsonify({"cards": [], "broker": False})


@app.route("/api/gpu/acquire", methods=["POST"])
def gpu_acquire():
    if gpu_client.enabled():
        return _gpu_forward("POST", "/api/gpu/acquire")
    owner = str((request.get_json(silent=True) or {}).get("owner") or "").strip()[:40]
    if not owner:
        return jsonify({"error": "owner is required"}), 400
    try:
        return jsonify({**gpu_session.begin(owner), "status": gpu_session.status()})
    except (comfy_proc.ComfyUnavailable, gpu_session.SessionError) as exc:
        return jsonify({"error": str(exc)}), 503


@app.route("/api/gpu/heartbeat", methods=["POST"])
def gpu_heartbeat():
    if gpu_client.enabled():
        return _gpu_forward("POST", "/api/gpu/heartbeat")
    owner = str((request.get_json(silent=True) or {}).get("owner") or "").strip()[:40]
    if not gpu_session.touch(owner or None):
        return jsonify({"error": "no active session (the pipeline may have reclaimed the GPU)"}), 409
    return jsonify({"ok": True})


@app.route("/api/gpu/release", methods=["POST"])
def gpu_release():
    if gpu_client.enabled():
        return _gpu_forward("POST", "/api/gpu/release")
    return jsonify({"ended": gpu_session.end("released", stop_comfy=True), **{"comfy_up": comfy_proc.comfy_up()}})


@app.route("/api/gpu/yield", methods=["POST"])
def gpu_yield():
    if gpu_client.enabled():
        return _gpu_forward("POST", "/api/gpu/yield")
    return jsonify(gpu_session.yield_to_pipeline())


@app.route("/api/comfy/start", methods=["POST"])
def comfy_start():
    try:
        result = comfy_proc.ensure_comfyui_ready()
        return jsonify({"started": bool(result.get("started")), "up": comfy_proc.comfy_up(),
                        **_comfy_extra_status()})
    except comfy_proc.ComfyUnavailable as exc:
        reason = str(getattr(exc, "reason", None) or exc)
        tail = getattr(exc, "log_tail", None)
        if isinstance(tail, str):
            tail = tail.splitlines()
        if not tail:
            tail = _comfy_log_tail().splitlines()
        log_tail = [str(x) for x in (tail or [])]
        return jsonify({"ok": False, "reason": reason, "log_tail": log_tail,
                        "started": False, "up": False, "error": str(exc)}), 502


@app.route("/api/comfy/stop", methods=["POST"])
def comfy_stop():
    stopped = comfy_proc.stop_comfyui()
    comfy_proc.lease_release()
    return jsonify({"stopped": bool(stopped), "up": comfy_proc.comfy_up(),
                    **_comfy_extra_status()})


# -------------------------------------------------------------------- presets

def _presets_file_data():
    preset_chars = []
    for name in data.list_characters():
        doc = data.get_character(name)
        preset_chars.append({
            "source": "preset", "name": name,
            "default_outfit": doc.get("default_outfit"),
            # CharacterForge condition ladder (id + label), in worst-last order; [] if none
            "conditions": [{"id": r["id"], "name": r["name"]} for r in doc.get("conditions") or []],
        })
    cn = []
    for p in data.list_cn_positions():
        doc = data.get_cn_position(p)
        cn.append({"name": p, "people": doc.get("people", 1),
                   "tags": doc.get("tags", "")})

    return {
        "characters": {"preset": preset_chars},
        "styles": data.list_entries("styles"),
        "tones": data.list_entries("tones"),
        "backgrounds": data.list_entries("backgrounds"),
        "positions": data.list_entries("positions"),
        "poses": data.list_entries("poses"),
        "supporting": data.list_entries("supporting"),
        "expressions": data.list_entries("expressions"),
        "outfits": data.load_outfit_tree(),
        "colors": [data.get_entry("colors", k)[0] or k
                   for k in data.list_entries("colors")],
        "themes": [{"name": n, **themes.get_theme(n)} for n in themes.list_themes()],
        "cn_positions": cn,
        "view_tags": data.load_view_tags(),
        "randomizer": {
            "species": randomizer.species_choices(),
            "outfit_styles": randomizer.style_choices(),
        },
        "secondbrain_dir": secondbrain.SB_DIR or None,
    }


# One cache per NSFW state: the nsfw toggle changes data reads without touching any file.
_PRESETS_CACHES = {}


def _presets_sources():
    """Every file and directory under DATA_DIR at first use. Stat-only signature; a change to
    any listed file or directory invalidates the cache. Files in directories created after
    startup are not tracked; their parent directory's mtime still changes."""
    paths = []
    for root, _dirs, files in os.walk(data.DATA_DIR):
        paths.append(root)
        paths.extend(os.path.join(root, f) for f in files)
    return paths


@app.route("/api/presets")
def presets():
    nsfw = bool(data.nsfw_enabled())
    cache = _PRESETS_CACHES.get(nsfw)
    if cache is None:
        cache = _PRESETS_CACHES[nsfw] = PresetsCache(_presets_sources(), _presets_file_data)
    file_data = dict(cache.get())  # fresh top-level dict so callers cannot mutate the cached one
    # Live, never cached: the CharacterForge config and the Second Brain vault (SECOND_BRAIN_DIR is
    # outside DATA_DIR, so its changes are not signed) and the ComfyUI model lists.
    cf = cf_characters.configured()
    sb_chars = [] if cf else [{"source": "secondbrain", "name": n}
                              for n in secondbrain.list_characters()]
    file_data["characters"] = {**file_data["characters"], "secondbrain": sb_chars}
    models = list_models()
    file_data.update({
        "character_source": "characterforge" if cf else "local",
        "nsfw": nsfw,
        "checkpoints": models,
        "checkpoint_licenses": {m: licenses.lookup(m) for m in models},
    })
    return jsonify(file_data)


@app.route("/api/nsfw", methods=["GET", "POST"])
def nsfw_toggle():
    """Process-global NSFW toggle. GET reads it; POST {enabled: bool} sets it.
    While on, data.py merges the gitignored data/nsfw/ overlay into every read."""
    if request.method == "POST":
        b = request.get_json(force=True, silent=True) or {}
        data.set_nsfw(bool(b.get("enabled")))
    return jsonify({"enabled": data.nsfw_enabled()})


@app.route("/api/character/<source>/<path:name>")
def character(source, name):
    if source == "secondbrain":
        c = secondbrain.get_character(name)
        return (jsonify(c), 200) if c else (jsonify({"error": "not found"}), 404)
    if request.args.get("raw"):
        try:
            return jsonify({"name": name, "yaml": data.raw_character(name)})
        except FileNotFoundError:
            return jsonify({"error": "not found"}), 404
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
    doc = data.get_character(name)
    return (jsonify(doc), 200) if doc else (jsonify({"error": "not found"}), 404)


@app.route("/api/theme/<path:name>")
def theme(name):
    return jsonify(themes.resolve(name))


# ----------------------------------------------------------------------- pose

@app.route("/api/pose/<path:position>")
def pose_frame(position):
    r, tags = data.cn_canonical_rig(position)
    if r is None:
        return jsonify({"error": "no skeleton for that position"}), 404
    key = "rigs" if isinstance(r, list) else "rig"
    return jsonify({key: r, "tags": tags})


def _azel(b):
    return float(b.get("yaw", 0.0) or 0.0) * 3.141592653589793, \
        float(b.get("pitch", 0.0) or 0.0) * 1.5707963267948966


@app.route("/api/pose/render", methods=["POST"])
def pose_render():
    b = request.get_json(force=True, silent=True) or {}
    w = int(b.get("w", 1152))
    h = int(b.get("h", 896))
    az, el = _azel(b)
    frame = b.get("keypoints")
    if frame is None and (b.get("rig") or b.get("rigs")):
        frame = rig.project_frame(b.get("rigs") or b.get("rig"), az, el, w, h)
    if frame is None and b.get("position"):
        r, _ = data.cn_canonical_rig(b["position"])
        if r is None:
            return jsonify({"error": "unknown position"}), 404
        frame = rig.project_frame(r, az, el, w, h)
    if frame is None:
        return jsonify({"error": "keypoints, rig or position required"}), 400
    frame = pose_ops.transform(
        frame,
        mirror_h=bool(b.get("mirror")), scale=float(b.get("scale", 1.0)),
        offset_x=float(b.get("offset_x", 0.0)), offset_y=float(b.get("offset_y", 0.0)),
        canvas_w=w, canvas_h=h,
    )
    png = pose_ops.render_png(frame, w, h,
                              draw_hands=bool(b.get("draw_hands")),
                              draw_face=bool(b.get("draw_face")))
    return Response(png, mimetype="image/png")


@app.route("/api/save-pose", methods=["POST"])
def save_pose():
    b = request.get_json(force=True, silent=True) or {}
    try:
        path = data.save_cn_pose(
            b["position"], rig=b.get("rig"), rigs=b.get("rigs"),
            position_tags=b.get("position_tags", ""), people=int(b.get("people", 1)),
            update_yaml=bool(b.get("update_yaml", True)),
            overwrite=bool(b.get("overwrite", False)))
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": str(exc)}), 400
    return jsonify({"saved": path})


@app.route("/api/save-character", methods=["POST"])
def save_char():
    b = request.get_json(force=True, silent=True) or {}
    try:
        path = data.save_character(b["filename"], b["spec_yaml"])
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": str(exc)}), 400
    return jsonify({"saved": path})


@app.route("/api/character-template")
def character_template():
    path = os.path.join(data.CHAR_DIR, "_TEMPLATE.yaml")
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return jsonify({"yaml": fh.read()})
    except OSError as exc:  # noqa: BLE001
        return jsonify({"error": str(exc)}), 404


@app.route("/api/entry", methods=["POST"])
def entry_op():
    """Add / update / delete one entry in a data YAML from the UI's inline boxes.
    `action`: "add" (default) | "update" | "delete" | "get" (read current value)."""
    b = request.get_json(force=True, silent=True) or {}
    action = b.get("action", "add")
    try:
        if action == "get":
            tgt = b["target"]
            v = data.get_entry(tgt, b["key"])[0] if tgt in data.CATEGORIES else ""
            return jsonify({"value": v.strip()})
        tgt, path, key = b["target"], b.get("path") or [], b["key"]
        if action == "update":
            saved = data.update_entry(tgt, path, key,
                                      value=b.get("value"), fields=b.get("fields"))
        elif action == "delete":
            saved = data.delete_entry(tgt, path, key)
        else:
            saved = data.add_entry(tgt, path, key,
                                   value=b.get("value"), fields=b.get("fields"))
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": str(exc)}), 400
    return jsonify({"saved": saved})


@app.route("/api/randomize-character", methods=["POST"])
def randomize_character():
    b = request.get_json(force=True, silent=True) or {}
    seg, spec = randomizer.roll(
        int(b.get("seed", 0)),
        b.get("species", "random"), b.get("outfit_style", "random"),
        bool(b.get("vary_body", True)), bool(b.get("vary_hair", True)),
        bool(b.get("vary_eyes", True)), bool(b.get("vary_features", True)),
        bool(b.get("vary_accessories", True)))
    return jsonify({"segment": seg, "spec": spec})


# -------------------------------------------------------------- prompt preview

@app.route("/api/assemble", methods=["POST"])
def api_assemble():
    spec = request.get_json(force=True, silent=True) or {}
    return jsonify(assemble.assemble(spec))


# --------------------------------------------------------------- generation

_DEFAULTS = dict(cfg=6.0, steps=30, sampler="dpmpp_2m_sde", scheduler="karras",
                 seed=-1, width=1152, height=896, batch=1,
                 cn_strength=0.9, cn_end=0.8, layout="side by side - A left")


_GAZE_AT_CAMERA = {
    "looking at viewer", "looking at camera", "looking at another", "eye contact",
    "facing viewer", "facing the viewer", "front view", "front view, facing viewer",
    "looking back", "looking back at viewer",
}


def _face_away(text):
    """Drop gaze-toward-camera tokens — the 3/4-to-profile-back band."""
    return ", ".join(t.strip() for t in str(text).split(",")
                     if t.strip() and t.strip().lower() not in _GAZE_AT_CAMERA)


# --- full back view: face + front-of-body tokens all contradict the pose ------
_FACE_WORDS = {
    "eye", "eyes", "eyebrow", "eyebrows", "eyelash", "eyelashes", "pupil", "pupils",
    "iris", "gaze", "nose", "lips", "lip", "mouth", "teeth", "tooth", "fang", "fangs",
    "tongue", "snaggletooth", "blush", "blushing", "cheek", "cheeks", "smile",
    "smiling", "smirk", "grin", "grinning", "frown", "pout", "scowl", "smug",
    "expression", "wink", "ahegao", "drool", "saliva", "makeup", "lipstick",
    "eyeshadow", "facial", "freckle", "freckles", "eyepatch", "eyewear", "glasses",
}
_FRONT_BODY_WORDS = {
    "breast", "breasts", "cleavage", "nipple", "nipples", "areola", "areolae",
    "underboob", "sideboob", "busty", "bosom", "boob", "boobs", "navel", "belly",
}
_FACE_PHRASES = {
    "looking at viewer", "looking at camera", "looking at another", "eye contact",
    "open mouth", "closed eyes", "half-closed eyes", "parted lips", "facing viewer",
    "facing the viewer", "front view", "gentle expression", "soft features", "face",
    "flat chest", "small breasts", "medium breasts", "large breasts", "huge breasts",
    "bare breasts", "covered nipples",
}
_LOOK_BACK = ("looking back", "over the shoulder", "over-the-shoulder",
              "head turned", "turning head", "looking over")
_WORD_RE = re.compile(r"[a-z]+")


def _rear_strip(text):
    """Full back view: drop every face and front-of-torso token so 'back view'
    isn't outvoted. Skipped entirely if the subject is turning to face the
    viewer (looking back over the shoulder)."""
    low = text.lower()
    if any(p in low for p in _LOOK_BACK):
        return text
    out = []
    for tok in str(text).split(","):
        t = tok.strip()
        if not t:
            continue
        tl = t.lower()
        if tl in _FACE_PHRASES:
            continue
        words = set(_WORD_RE.findall(tl))
        if words & _FACE_WORDS or words & _FRONT_BODY_WORDS:
            continue
        out.append(t)
    return ", ".join(out)


def _frame_has_joints(frame):
    """True if any person in the frame has at least a few confident keypoints."""
    for person in frame.get("people", []):
        flat = person.get("pose_keypoints_2d") or []
        if sum(1 for i in range(2, len(flat), 3) if flat[i] > 0) >= 4:
            return True
    return False


def _cat_tags(category, value):
    """A preset key -> its tag string; anything else -> passed through."""
    v = (value or "").strip()
    if not v or v == "none":
        return ""
    if v in data.list_entries(category):
        return data.get_entry(category, v)[0]
    return v


MAX_STEPS = 60


def check_steps(value):
    """The optional `steps` field of a generation request: a whole number from 1 to MAX_STEPS (a numeric string such as "30" from a form is fine). Returns it as an int; raises ValueError otherwise."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError("steps must be a whole number from 1 to %d" % MAX_STEPS)
    try:
        n = float(value)
    except ValueError:
        raise ValueError("steps must be a whole number from 1 to %d" % MAX_STEPS) from None
    if not math.isfinite(n) or n != int(n) or not 1 <= n <= MAX_STEPS:
        raise ValueError("steps must be a whole number from 1 to %d" % MAX_STEPS)
    return int(n)


VERBATIM_POSITIVE_MAX, VERBATIM_NEGATIVE_MAX = 8000, 4000


def _apply_verbatim(j, verbatim, krea):
    """Replace the assembled prompt with the caller's exact text (the optional `verbatim` spec field {positive, negative}), used by the render job queue so a
    frozen prompt reaches ComfyUI unchanged. No theme, style, quality or default-negative tags are added. A Krea 2 model has no negative text in its graph, so
    its negative stays ''. Note: for an SDXL model with a LoRA stack the graph builder (core/comfy.py, loras.with_triggers) still prefixes the registry's
    trigger words to the positive at render time. Characters and pose skeletons are ignored in this mode."""
    err = "verbatim must be an object with a non-empty string positive and an optional string negative"
    if not isinstance(verbatim, dict):
        raise ValueError(err)
    positive, negative = verbatim.get("positive"), verbatim.get("negative", "")
    if not isinstance(positive, str) or not positive.strip() or not isinstance(negative, str):
        raise ValueError(err)
    if len(positive) > VERBATIM_POSITIVE_MAX:
        raise ValueError("verbatim.positive is longer than %d characters" % VERBATIM_POSITIVE_MAX)
    if len(negative) > VERBATIM_NEGATIVE_MAX:
        raise ValueError("verbatim.negative is longer than %d characters" % VERBATIM_NEGATIVE_MAX)
    j["positive"] = positive
    j["negative"] = "" if krea else negative
    j["prompt_used"] = {"positive": j["positive"], "negative": j["negative"]}
    j["n_chars"] = 0
    j["char_segments"] = []
    for k in ("region_a", "region_b", "base"):
        j.pop(k, None)
    if j.pop("skeleton_png", None):
        j["warnings"] = (j.get("warnings") or []) + ["pose skeleton ignored: a verbatim prompt has no characters"]
    return j


def resolve_job(spec):
    if spec.get("steps") is not None:
        spec = {**spec, "steps": check_steps(spec["steps"])}
    j = dict(_DEFAULTS)
    for k in _DEFAULTS:
        if spec.get(k) is not None:
            j[k] = spec[k]
    j["model"] = spec.get("model") or (list_checkpoints() or ["novaFurryXL_ilV140.safetensors"])[0]

    th = themes.resolve(spec.get("theme"))
    style_tags = _cat_tags("styles", spec.get("style")) or th["style"]
    setting_tags = _cat_tags("backgrounds", spec.get("setting")) or th["setting_bias"]
    tone_tags = _cat_tags("tones", spec.get("tone"))   # optional: no tone assembles exactly as before (normalize_kw drops empty parts)
    scene_tags = data.normalize_kw(setting_tags, style_tags, tone_tags, th["palette"], th["lighting"])

    chars = [c for c in (spec.get("characters") or []) if c][:2]
    n = len(chars)
    j["n_chars"] = n

    nsfw = False
    char_segs, char_negs, char_nsfw = [], [], []
    for c in chars:
        # per-character flag, recomputed each iteration (never carried over from a previous character)
        c_nsfw = bool(data.outfit_in_overlay(c.get("outfit") or {}) or data.entry_in_overlay(
                "expressions", c.get("expression") or ""))
        char_nsfw.append(c_nsfw)
        if c_nsfw:
            nsfw = True
        if c.get("source") == "secondbrain" and not c.get("text"):
            sb = secondbrain.get_character(c.get("name", ""))
            c = {**c, "text": sb.get("base", "")}
        seg, neg = assemble.character_segment(c)
        char_segs.append(seg)
        if neg:
            char_negs.append(neg)
    # per-character injected text + per-character NSFW flag, in card order — surfaced in /api/preview so
    # each character card can show exactly what it contributes to the prompt
    j["char_segments"] = [{"segment": s, "nsfw": f} for s, f in zip(char_segs, char_nsfw)]

    # pose / skeleton
    #
    # Two independent things come out of here:
    #   - `frame`: COCO-18 keypoints that become the ControlNet skeleton PNG —
    #     this alone drives the pose.
    #   - `pose_tags`: ONLY orbit-camera facing words (from yaw/pitch). A library
    #     pose's own `tags` (e.g. "standing, arms at sides") are deliberately NOT
    #     put in the prompt — they used to fight an edited skeleton.
    # The editor sends its live 3-D rig projection as `skeleton.people` (already
    # oriented — do not re-project it). An API caller may instead pass only
    # `pose_position` (+ yaw/pitch); then we project the stored rig here.
    pose_tags = ""
    frame = None
    sk = spec.get("skeleton") or {}
    pos_name = spec.get("pose_position")
    yaw = float(spec.get("yaw", 0.0) or 0.0)
    pitch = float(spec.get("pitch", 0.0) or 0.0)
    az, el = yaw * 3.141592653589793, pitch * 1.15   # inverse of editor exportYawPitch
    if yaw or pitch:
        pose_tags = data.orientation_tags(yaw, pitch)
    pk = (spec.get("pose_keywords") or "").strip()
    if pk:
        pose_tags = data.normalize_kw(pose_tags, pk)
    if pos_name and data.cn_position_in_overlay(pos_name):
        nsfw = True
    if pos_name and not sk.get("people"):
        # API fallback: a pose name but no edited skeleton -> project the stored rig.
        _rig, _ = data.cn_canonical_rig(pos_name)
        if _rig is not None:
            frame = rig.project_frame(_rig, az, el, j["width"], j["height"])
    if sk.get("people"):
        frame = {"people": sk["people"],
                 "canvas_width": j["width"], "canvas_height": j["height"]}
    # skip ControlNet if the projected skeleton collapsed to nothing usable
    if frame is not None and _frame_has_joints(frame):
        frame = pose_ops.transform(frame, canvas_w=j["width"], canvas_h=j["height"])
        j["skeleton_png"] = pose_ops.render_png(frame, j["width"], j["height"])
    j["pose_tags"] = pose_tags
    j["scene_tags"] = scene_tags

    # A rear camera contradicts the character's face/front-of-body tokens.
    #  - 3/4 .. near-profile-back (|yaw| > 0.55): just drop gaze-at-camera.
    #  - full back view (|yaw| >= 0.8): strip every face + breast/front token so
    #    "back view" isn't outvoted; skipped if the subject is looking back.
    rear_neg = ""
    ay = abs(yaw)
    if ay > 0.55:
        strip = _rear_strip if ay >= 0.8 else _face_away
        char_segs = [strip(s) for s in char_segs]
        pose_tags = data.normalize_kw(strip(pose_tags),
                                      "(facing away:1.2), back turned to viewer")
        j["pose_tags"] = pose_tags
        j["char_segments"] = [{"segment": s} for s in char_segs]
        if ay >= 0.8 and not any(p in " ".join(char_segs).lower()
                                 for p in _LOOK_BACK):
            rear_neg = ("looking at viewer, eye contact, facing viewer, front view, "
                        "face focus, portrait")

    j["negative"] = data.normalize_kw(
        (spec.get("negative") or "").strip(), rear_neg, *char_negs, th["negative_add"],
        assemble.DEFAULT_NEGATIVE)

    if n == 2:
        j["region_a"] = char_segs[0]
        j["region_b"] = char_segs[1]
        j["base"] = data.normalize_kw(assemble.DEFAULT_QUALITY, scene_tags, pose_tags)
        j["prompt_used"] = {"region_a": j["region_a"], "region_b": j["region_b"],
                            "base": j["base"], "negative": j["negative"]}
    else:
        built = assemble.assemble({
            "characters": chars, "scene_tags": scene_tags, "pose_tags": pose_tags,
            "char_segments": char_segs})
        j["positive"] = built["positive"]
        j["prompt_used"] = {"positive": j["positive"], "negative": j["negative"]}

    if comfy.is_krea2(j["model"]):
        # Krea 2 Turbo is distilled: 8 steps, cfg 1, euler/simple. The SDXL defaults would ruin it, so an unspecified value gets the Krea
        # one and an explicit one is honoured. There is no ControlNet for it: a pose skeleton is dropped, loudly.
        for k, v in (("steps", 8), ("cfg", 1.0), ("sampler", "euler"), ("scheduler", "simple")):
            if spec.get(k) is None:
                j[k] = v
        # The Krea graph has no negative text (its negative is a zeroed copy of the positive), so the SDXL default negative is not applied here and must
        # not be recorded as if it were: an unspecified negative is empty, an explicit one is left as resolve_job built it.
        if not (spec.get("negative") or "").strip():
            j["negative"] = ""
            if isinstance(j.get("prompt_used"), dict) and "negative" in j["prompt_used"]:
                j["prompt_used"]["negative"] = ""
        
        # Validate and handle LoRAs for Krea 2
        if "loras" in spec:
            try:
                j["loras"] = comfy.validate_krea2_loras(spec["loras"])
            except (ValueError, FileNotFoundError) as e:
                raise ValueError(f"Invalid LoRA configuration: {e}")
        
        # Round dimensions to multiples of 16 for Krea 2
        rounded_w, rounded_h, size_warning = comfy.round_krea2_size(j["width"], j["height"])
        if size_warning:
            j["warnings"] = j.get("warnings") or []
            j["warnings"].append(size_warning)
            j["width"] = rounded_w
            j["height"] = rounded_h
        
        if j.pop("skeleton_png", None):
            j["warnings"] = j.get("warnings") or []
            j["warnings"].append("pose skeleton ignored: Krea 2 has no ControlNet in PromptForge yet")
            # log it too: the warning rides on the job record / API response, but a caller expecting
            # a ControlNet pose would otherwise have no trace that the skeleton never reached ComfyUI
            logger.warning("job model %s: dropping pose skeleton (Krea 2 has no ControlNet in PromptForge yet)", j["model"])
        text = (spec.get("prompt_text") or "").strip()
        lead = (spec.get("prompt_lead") or "").strip()
        if lead and not text:
            # a sentence from the caller (a StoryForge shot) + the characters' descriptions + the style, as one natural-language prompt
            # Pass LoRAs to krea2_prompt for trigger prefixing
            text = comfy.krea2_prompt(lead, [x["segment"] for x in j["char_segments"]], j["scene_tags"], loras=j.get("loras"))
        if text:    # Krea 2 reads natural language: a caller may hand over the sentence prompt instead of the tag soup
            j["positive"] = text
            j["prompt_used"] = {"positive": text, "negative": j["negative"]}
    else:
        # SDXL / Illustrious model: validate the LoRA stack (file present, weights in range, base mismatch is a warning); build_graph chains it
        if spec.get("loras"):
            registry = loras_mod.load_registry()
            try:
                j["loras"], lora_warnings = loras_mod.validate_stack(spec["loras"], loras_mod.model_base(registry, j["model"]), registry=registry)
            except (ValueError, FileNotFoundError) as e:
                raise ValueError(f"Invalid LoRA configuration: {e}")
            if lora_warnings:
                j["warnings"] = (j.get("warnings") or []) + lora_warnings

    if spec.get("verbatim") is not None:
        j = _apply_verbatim(j, spec["verbatim"], comfy.is_krea2(j["model"]))
    j["spec"] = spec
    j["nsfw"] = nsfw
    return j


@app.route("/api/loras")
def loras_list():
    """The LoRA registry with `present` (is the file in ComfyUI's loras folder) and `fits` (the checkpoints the registry lists with the same base)."""
    registry = loras_mod.load_registry()
    folder = loras_mod.loras_dir()
    rows = []
    for e in registry["loras"]:
        row = dict(e)
        row["present"] = os.path.isfile(os.path.join(folder, e.get("file", "")))
        row["fits"] = sorted(c for c, b in registry["checkpoints"].items() if b == e.get("base"))
        row["licence"] = licenses.lookup(e.get("file", ""))      # what the model lets us sell (data/model-licenses.json)
        rows.append(row)
    return jsonify({"loras": rows, "checkpoints": registry["checkpoints"]})


# ---- model importer (server/core/model_importer.py): check a link, then import it after an explicit confirm ----
IMPORT_IO = {"fetcher": None, "downloader": None, "session": None, "session_status": None, "login": None}   # tests put fakes here; None means the real thing
_imports = {}                                          # job id -> {status: planning|downloading|verifying|done|error, bytes, total, result, error}
_import_lock = threading.Lock()
_import_running = [None]
_IMPORT_KEEP = 20


@app.route("/api/models/plan", methods=["POST"])
def models_plan():
    """The importer's plan for a Civitai or Hugging Face link: what would be installed, where, its licence and warnings. Downloads nothing."""
    b = request.get_json(silent=True) or {}
    key = model_importer.load_key()
    try:
        plan = model_importer.fetch_plan(str(b.get("url") or ""), IMPORT_IO["fetcher"], key, type_override=b.get("type") or None)
    except model_importer.ImportError_ as e:
        return jsonify({"error": model_importer._scrub(e, key)}), 400
    if "error" in plan:
        # an oversize refusal: the plan fields sit beside the error, with 422
        return jsonify(plan), 422
    return jsonify(plan)


@app.route("/api/models/import", methods=["POST"])
def models_import():
    """Import a model. Needs {url, confirm: true} (the boolean); the plan is rebuilt on the server, never taken from the browser. One import at a time."""
    b = request.get_json(silent=True) or {}
    if b.get("confirm") is not True:
        return jsonify({"error": "confirm must be true: check the plan first, then confirm the import"}), 400
    with _import_lock:
        if _import_running[0]:
            return jsonify({"error": "another import is running", "job": _import_running[0]}), 409
        jid = uuid.uuid4().hex
        _imports[jid] = {"id": jid, "status": "planning", "bytes": 0, "total": None, "result": None, "error": None}
        _import_running[0] = jid
        for old in list(_imports)[:-_IMPORT_KEEP]:
            _imports.pop(old, None)
    threading.Thread(target=_run_import, args=(_imports[jid], str(b.get("url") or ""), b.get("type") or None), daemon=True).start()
    return jsonify({"job": jid}), 202


@app.route("/api/models/key", methods=["PUT"])
def models_key_put():
    """Store the Civitai API key. Needs {api_key} in the JSON body; the key is never echoed back or logged."""
    b = request.get_json(silent=True)
    if not isinstance(b, dict):
        b = {}
    api_key = b.get("api_key")
    if not isinstance(api_key, str) or not api_key.strip():
        return jsonify({"error": "api_key is required: a non-empty string"}), 400
    model_importer.save_key(api_key.strip())
    return jsonify({"configured": True})


@app.route("/api/models/key", methods=["GET"])
def models_key_get():
    """Whether a Civitai API key is stored. Returns a bool only, never the key."""
    return jsonify({"configured": model_importer.key_status()})


@app.route("/api/models/key", methods=["DELETE"])
def models_key_delete():
    """Remove the stored Civitai API key."""
    model_importer.delete_key()
    return jsonify({"configured": False})


def _run_import(job, url, type_override):
    key = model_importer.load_key()
    try:
        plan = model_importer.fetch_plan(url, IMPORT_IO["fetcher"], key, type_override=type_override)
        job["status"], job["total"] = "downloading", plan["file"].get("size_bytes")
        real = IMPORT_IO["downloader"] or model_importer.default_downloader

        def download(u, dest, headers, max_bytes, progress):
            try:
                n = real(u, dest, headers, max_bytes, progress)
            except model_importer.AuthRequired:
                n = _download_via_session(job, u, dest)
            job["status"] = "verifying"
            return n

        def progress(got, total):
            job["bytes"] = got
            job["total"] = total or job["total"]
        job["result"] = model_importer.execute_plan(plan, downloader=download, key=key, progress=progress)
        job["status"] = "done"
    except model_importer.ImportError_ as e:
        job["status"], job["error"] = "error", model_importer._scrub(e, key)
    except Exception as e:  # noqa: BLE001 - the job must always end, never leave the lock held
        job["status"], job["error"] = "error", model_importer._scrub("unexpected error: %s" % e, key)
    finally:
        with _import_lock:
            _import_running[0] = None


def _download_via_session(job, url, dest):
    """Civitai answered 401/403: fetch through the owner's signed-in browser session (they signed in by hand once; no password is ever handled)."""
    sess = IMPORT_IO["session"] or (civitai_session.download if civitai_session.session_python() else None)
    if sess is None:
        raise model_importer.ImportError_("Civitai needs you signed in to download this file, and the sign-in helper was not found")
    job["via"] = "session"
    try:
        os.remove(dest)
    except OSError:
        pass
    try:
        sess(url, dest)
    except civitai_session.SessionError as e:
        if e.kind == "signed_out":
            job["needs_signin"] = True
            raise model_importer.ImportError_("Sign in to Civitai (button below), close the window, then press Import again.")
        raise model_importer.ImportError_("the signed-in download failed: %s" % e.message)
    return os.path.getsize(dest)


_session_cache = {"at": 0.0, "value": None}


@app.route("/api/models/session")
def models_session():
    """Whether the saved Civitai browser session is signed in (cached 60 s; ?refresh=1 re-checks). Never returns a name or cookie."""
    fresh = request.args.get("refresh") == "1"
    now = time.time()
    if fresh or _session_cache["value"] is None or now - _session_cache["at"] > 60:
        if _import_running[0]:
            return jsonify(_session_cache["value"] or {"signed_in": None, "available": True, "error": "an import is running"})
        _session_cache.update(at=now, value=(IMPORT_IO["session_status"] or civitai_session.status)())
    return jsonify(_session_cache["value"])


@app.route("/api/models/session/login", methods=["POST"])
def models_session_login():
    """Open the Civitai sign-in window (plain Brave on the saved profile). 409 while an import or another window is running."""
    if _import_running[0]:
        return jsonify({"error": "an import is running; wait for it to finish"}), 409
    try:
        (IMPORT_IO["login"] or civitai_session.start_login)()
    except civitai_session.SessionError as e:
        return jsonify({"error": e.message}), (409 if e.kind == "busy" else 503)
    _session_cache.update(at=0.0, value=None)
    return jsonify({"started": True}), 202


@app.route("/api/models/import/<job>")
def models_import_job(job):
    rec = _imports.get(job)
    return (jsonify(rec), 200) if rec else (jsonify({"error": "unknown job"}), 404)


@app.route("/api/preview", methods=["POST"])
def preview():
    spec = request.get_json(force=True, silent=True) or {}
    try:
        job = resolve_job(spec)
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": str(exc)}), 400
    return jsonify({"prompt_used": job["prompt_used"], "n_chars": job["n_chars"],
                    "pose_tags": job.get("pose_tags", ""),
                    "char_segments": job.get("char_segments", [])})


# ---- recipes (server/core/recipes.py): named krea2 recipes, generated by filling their slots ----
class _RecipeRequestError(Exception):
    def __init__(self, status, problems):
        super().__init__("; ".join(problems))
        self.status = status
        self.problems = problems


def _recipe_slot_problems(recipe, slots):
    # Slot consistency: the request must give a value for every slot the recipe declares, and no value for a slot it does not declare.
    declared, given = set(recipe.get("slots") or {}), set(slots)
    return ([f"missing value for slot '{s}'" for s in sorted(declared - given)]
            + [f"unknown slot '{s}': the recipe does not declare it" for s in sorted(given - declared)])


def _recipe_spec(body):
    # Turn a /api/generate body that names a recipe into a resolve_job spec. Raises _RecipeRequestError (404 unknown recipe, 400 bad request).
    name = body.get("recipe")
    try:
        recipe = recipes_mod.get_recipe(name)
    except ValueError as exc:
        raise _RecipeRequestError(500, [str(exc)])
    if recipe is None:
        raise _RecipeRequestError(404, [f"unknown recipe '{name}'"])
    model = recipe.get("model")
    if not model or not comfy.is_krea2(model):
        raise _RecipeRequestError(400, [f"recipe '{name}' must name a krea2 model"])
    slots = body.get("slots") or {}
    if not isinstance(slots, dict):
        raise _RecipeRequestError(400, ["slots must be a mapping"])
    problems = _recipe_slot_problems(recipe, slots)
    if problems:
        raise _RecipeRequestError(400, problems)
    try:
        prompt = recipes_mod.render_prompt(recipe, slots)
    except ValueError as exc:
        raise _RecipeRequestError(400, [str(exc)])
    spec = {"model": model, "prompt_text": prompt, "steps": recipe["steps"], "cfg": recipe["cfg"],
            "width": recipe["width"], "height": recipe["height"],
            "sampler": recipe.get("sampler"), "scheduler": recipe.get("scheduler")}
    loras = body.get("loras") if body.get("loras") is not None else recipe.get("loras")
    spec["loras"] = loras if loras is not None else []   # always present, so the Krea job carries a loras list even with none
    character = body.get("character")
    if character:
        if not isinstance(character, dict):
            raise _RecipeRequestError(400, ["character must be an object"])
        spec["characters"] = [character]
    # Seed rules: an explicit seed is used as given; otherwise use_example_seed picks the recipe's example_seed; otherwise the default applies.
    seed = body.get("seed")
    if seed is None and body.get("use_example_seed"):
        seed = recipe.get("example_seed")
        if seed is None:
            raise _RecipeRequestError(400, [f"recipe '{name}' has no example_seed"])
    if seed is not None:
        if not isinstance(seed, int) or isinstance(seed, bool):
            raise _RecipeRequestError(400, ["seed must be an integer"])
        spec["seed"] = seed
    if body.get("card"):
        spec["card"] = body["card"]
    return spec


@app.route("/api/recipes", methods=["GET"])
def recipes_list():
    try:
        docs = recipes_mod.load_recipes()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 500
    return jsonify(list(docs.values()))


@app.route("/api/recipes/<name>")
def recipes_get(name):
    try:
        doc = recipes_mod.get_recipe(name)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 500
    if doc is None:
        return jsonify({"error": f"unknown recipe '{name}'"}), 404
    return jsonify(doc)


@app.route("/api/recipes", methods=["POST"])
def recipes_save():
    body = request.get_json(force=True, silent=True)
    if not isinstance(body, dict):
        return jsonify({"problems": ["recipe must be a JSON object"]}), 400
    problems = recipes_mod.validate_recipe(body)
    if problems:
        return jsonify({"problems": problems}), 400
    try:
        recipes_mod.save_recipe(body, overwrite=False)   # overwrite guard: an existing name is refused, never replaced
    except FileExistsError as exc:
        return jsonify({"problems": [str(exc)]}), 409
    return jsonify({"saved": True, "name": body["name"]}), 201


@app.route("/api/generate", methods=["POST"])
def generate():
    spec = request.get_json(force=True, silent=True) or {}
    if spec.get("recipe") is not None:
        # a recipe request builds the same spec, then goes through the same resolve_job / comfy.start below
        try:
            spec = _recipe_spec(spec)
        except _RecipeRequestError as exc:
            return jsonify({"error": "; ".join(exc.problems), "problems": exc.problems}), exc.status
    try:
        job = resolve_job(spec)
        if "prompt_text" in spec:
            job["prompt_text"] = spec["prompt_text"]   # the prompt as sent (the recipe's rendered text on a recipe job)
        if spec.get("card"):
            job["card"] = str(spec["card"]).strip()[:40]   # the broker card this job runs on (GET /api/gpu/cards); absent = the broker's default
        jid = comfy.start(job, GALLERY_DIR)
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": str(exc)}), 400
    return jsonify({"job_id": jid, "prompt_used": job["prompt_used"], "seed": job["seed"],
                    "warnings": job.get("warnings") or []})


_REPAIRS = {}   # job_id -> (original RGBA, mask L): kept so the finished picture can be pasted back through the mask


def _parse_background(raw):
    """Optional `background` form field: #rrggbb or rrggbb. Returns (rgb tuple or None, error string or None); None means the default grey."""
    raw = (raw or "").strip().lstrip("#")
    if not raw:
        return None, None
    if not re.fullmatch(r"[0-9a-fA-F]{6}", raw):
        return None, "background must be a hex colour like #f4e8cd"
    return tuple(int(raw[i:i + 2], 16) for i in (0, 2, 4)), None


def _repair_job_defaults(form, model):
    """Steps / cfg / sampler / scheduler / pose / warnings shared by /api/regenerate and /api/repair. An SDXL model keeps the old defaults
    (steps 28, cfg 5.0, pose as requested); a Krea 2 model is distilled (8 steps, cfg 1.0, euler/simple unless the form says
    otherwise) and has no ControlNet here, so a requested pose is ignored with a warning on the job record."""
    krea = comfy.is_krea2(model)
    out = {"steps": int(form.get("steps") or (8 if krea else 28)),
           "cfg": float(form.get("cfg") or (1.0 if krea else 5.0)), "warnings": []}
    if krea:
        out["sampler"], out["scheduler"] = "euler", "simple"
        if form.get("pose", "") not in ("", "0", "false"):
            out["warnings"].append("pose skeleton ignored: Krea 2 has no ControlNet in PromptForge yet")
            logger.warning("job model %s: ignoring pose request (Krea 2 has no ControlNet in PromptForge yet)", model)
    return out


@app.route("/api/repair", methods=["POST"])
def api_repair():
    """Inpaint. multipart: image (PNG, alpha = holes), mask (PNG, white = repaint, optional), prompt, negative,
    denoise (0.3-1.0, default 0.7), seed, model, steps, cfg. Returns {job_id}; poll /api/job/<id>, then GET
    /api/repair/<id>/result.png for the original with only the masked part replaced."""
    from PIL import Image
    from core import repair
    f = request.files.get("image")
    if not f:
        return jsonify({"error": "image is required"}), 400
    try:
        img = Image.open(f.stream).convert("RGBA")
        m = request.files.get("mask")
        mask = Image.open(m.stream).convert("L") if m else Image.new("L", img.size, 0)
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"bad image: {exc}"}), 400
    prompt = (request.form.get("prompt") or "").strip()
    if not prompt:
        return jsonify({"error": "prompt is required"}), 400
    bg, bg_err = _parse_background(request.form.get("background"))
    if bg_err:
        return jsonify({"error": bg_err}), 400
    model = request.form.get("model") or (list_checkpoints() or ["novaFurryXL_ilV140.safetensors"])[0]
    img_png, mask_png, size = repair.prepare(img, mask, snap=16 if comfy.is_krea2(model) else 8, background=bg or repair.GREY)
    denoise = min(1.0, max(0.2, float(request.form.get("denoise") or 0.7)))
    j = dict(_DEFAULTS)
    j.update(
        positive=prompt, negative=(request.form.get("negative") or "").strip(),
        denoise=denoise, seed=int(request.form.get("seed") or -1),
        width=size[0], height=size[1], n_chars=1, model=model,
        repair_image_png=img_png, repair_mask_png=mask_png,
        spec={"repair": True, "prompt": prompt, "denoise": denoise, "source": f.filename or "",
              "background": "#%02x%02x%02x" % (bg or repair.GREY)},
        prompt_used={"positive": prompt, "negative": ""})
    j.update(_repair_job_defaults(request.form, model))
    try:
        jid = comfy.start(j, GALLERY_DIR)
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": str(exc)}), 400
    _REPAIRS[jid] = (img, mask)
    while len(_REPAIRS) > 20:
        _REPAIRS.pop(next(iter(_REPAIRS)))
    return jsonify({"job_id": jid, "seed": j["seed"], "model": j["model"]})


@app.route("/api/regenerate", methods=["POST"])
def api_regenerate():
    """Redraw a whole character using the picture as the reference. multipart: image (PNG; transparency is
    flattened onto grey) OR from_gallery (a gallery relpath such as 2026-11/abcd1234_0.png, read from the
    gallery on the server; an uploaded image wins when both are sent), prompt, negative, denoise (0.3-1.0,
    default 0.65), pose (1 = hold the pose with the openpose ControlNet, default 1), seed, model, steps, cfg.
    Returns {job_id}; poll /api/job/<id>, then GET /api/regenerate/<id>/result.png."""
    from PIL import Image
    from core import repair
    f = request.files.get("image")
    from_gallery = (request.form.get("from_gallery") or "").strip()
    prompt = (request.form.get("prompt") or "").strip()
    if not (f or from_gallery) or not prompt:
        return jsonify({"error": "image (or from_gallery) and prompt are required"}), 400
    if f:
        stream, source = f.stream, f.filename or ""
    else:
        gp = _safe_gallery_path(from_gallery)
        if gp is None:
            return jsonify({"error": "from_gallery must be a file inside the gallery"}), 400
        if not os.path.isfile(gp):
            return jsonify({"error": "gallery image not found"}), 400
        stream, source = gp, from_gallery
    try:
        img = Image.open(stream).convert("RGBA")
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"bad image: {exc}"}), 400
    bg, bg_err = _parse_background(request.form.get("background"))
    if bg_err:
        return jsonify({"error": bg_err}), 400
    model = request.form.get("model") or (list_checkpoints() or ["novaFurryXL_ilV140.safetensors"])[0]
    img_png, _, size = repair.prepare(img, Image.new("L", img.size, 0), snap=16 if comfy.is_krea2(model) else 8,
                                      background=bg or repair.GREY)
    denoise = min(1.0, max(0.3, float(request.form.get("denoise") or 0.65)))
    j = dict(_DEFAULTS)
    j.update(
        positive=prompt, negative=(request.form.get("negative") or "").strip(),
        denoise=denoise, pose=request.form.get("pose", "1") not in ("0", "false", ""),
        seed=int(request.form.get("seed") or -1), width=size[0], height=size[1], n_chars=1, model=model,
        repair_image_png=img_png,
        spec={"regenerate": True, "prompt": prompt, "denoise": denoise, "source": source,
              "background": "#%02x%02x%02x" % (bg or repair.GREY)},
        prompt_used={"positive": prompt, "negative": ""})
    j.update(_repair_job_defaults(request.form, model))
    if comfy.is_krea2(model):
        j["pose"] = False
    try:
        jid = comfy.start(j, GALLERY_DIR)
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": str(exc)}), 400
    return jsonify({"job_id": jid, "seed": j["seed"], "model": j["model"], "pose": j["pose"]})


@app.route("/api/regenerate/<jid>/result.png")
def api_regenerate_result(jid):
    rec = comfy.get_job(jid)
    if not rec:
        return jsonify({"error": "unknown job"}), 404
    if rec.get("status") != "done" or not rec.get("images"):
        return jsonify({"error": "not finished", "status": rec.get("status")}), 409
    with open(_safe_gallery_path(rec["images"][0]), "rb") as fh:
        return Response(fh.read(), mimetype="image/png")


@app.route("/api/repair/<jid>/result.png")
def api_repair_result(jid):
    import io
    from PIL import Image
    from core import repair
    rec, orig = comfy.get_job(jid), _REPAIRS.get(jid)
    if not rec or not orig:
        return jsonify({"error": "unknown repair job"}), 404
    if rec.get("status") != "done" or not rec.get("images"):
        return jsonify({"error": "not finished", "status": rec.get("status")}), 409
    path = _safe_gallery_path(rec["images"][0])
    out = repair.finish(orig[0], orig[1], Image.open(path))
    buf = io.BytesIO()
    out.save(buf, "PNG")
    return Response(buf.getvalue(), mimetype="image/png")


SSE_PING_S = 15


@app.route("/api/events")
def api_events():
    """Server-sent events for the gallery: `gallery-new` {job, images, nsfw} when a generation finishes, `gallery-removed` {file} when an
    image is deleted. A `: ping` comment goes out when idle so proxies keep the stream open; the subscriber is released on disconnect."""
    q = events.subscribe()
    if q is None:
        return jsonify({"error": "too many event streams open"}), 503

    def stream():
        try:
            yield "retry: 3000\n\n"
            while True:
                try:
                    name, payload = q.get(timeout=SSE_PING_S)
                except queue.Empty:
                    yield ": ping\n\n"
                    continue
                yield f"event: {name}\ndata: {payload}\n\n"
        finally:
            events.unsubscribe(q)

    return Response(stream(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.route("/api/job/<jid>")
def job(jid):
    rec = comfy.get_job(jid)
    if not rec:
        return jsonify({"error": "unknown job"}), 404
    return jsonify(rec)


def _sidecar_path_for(rel):
    d, base = os.path.split(rel)
    return os.path.join(GALLERY_DIR, d, base.split("_")[0] + ".json")


def _image_is_nsfw(rel):
    """Sidecar `nsfw` flag for a gallery image relpath (missing sidecar / key
    defaults to False, so images predating this feature stay visible)."""
    try:
        with open(_sidecar_path_for(rel)) as fh:
            return bool(json.load(fh).get("nsfw"))
    except (OSError, ValueError):
        return False


def _gallery_pngs():
    """(relpath, mtime) for every gallery PNG, recursing month sub-dirs, skipping
    the hidden .thumbs cache. NSFW-tagged images are omitted while the NSFW
    toggle is off. Newest first."""
    show_nsfw = data.nsfw_enabled()
    rows = []
    for root, dirs, files in os.walk(GALLERY_DIR):
        dirs[:] = [d for d in dirs if d != thumbs.THUMB_SUBDIR and not d.startswith('.')]     # .thumbs, and the sweep's .trash
        for f in files:
            if f.endswith(".png"):
                fp = os.path.join(root, f)
                rel = os.path.relpath(fp, GALLERY_DIR)
                if not show_nsfw and _image_is_nsfw(rel):
                    continue
                try:
                    rows.append((rel, os.path.getmtime(fp)))
                except OSError:
                    pass
    rows.sort(key=lambda r: r[1], reverse=True)
    return rows


def _safe_gallery_path(name):
    """Resolve a client-supplied gallery relpath, refusing anything outside."""
    p = os.path.abspath(os.path.join(GALLERY_DIR, name))
    root = os.path.abspath(GALLERY_DIR)
    return p if (p == root or p.startswith(root + os.sep)) else None


def _gallery_names():
    """{normalised name: display name} for every CharacterForge character, to match gallery images against."""
    return {gallery_chars.norm(n): n for n in cf_characters.character_names()} if cf_characters.configured() else {}


def _gallery_info(rel, names):
    """(characters, link count) of one gallery image, from its cached sidecar."""
    raw = gallery_chars.raw_for(_sidecar_path_for(rel))
    return gallery_chars.resolve(raw, names), raw["links"]


def _link_badge(rel):
    """{"name", "role", "more"} for a tile's "-> Name . role" badge (first link plus how many others), or None when the image has no links."""
    links = gallery_chars.raw_for(_sidecar_path_for(rel))["linkList"]
    return {"name": links[0]["name"], "role": links[0]["role"], "more": len(links) - 1} if links else None


@app.route("/api/gallery")
def gallery():
    """Newest-first page of gallery image relpaths (no sidecar meta — see /api/gallery-meta), each with the characters it shows
    ([{name, guessed}]). ?offset= &limit= for infinite scroll; ?character=<name or slug> keeps images of that character
    ("none" = images with no character); ?linked=none|any keeps images without / with links to a character entry; ?commercial=1 keeps only images
    whose recorded model licence says they may be sold (older images with no record count as unverified and are left out). Each item also carries
    commercial_use for its badge."""
    if not os.path.isdir(GALLERY_DIR):
        return jsonify({"items": [], "total": 0, "offset": 0, "limit": 0})
    try:
        offset = max(0, int(request.args.get("offset", 0)))
        limit = max(1, min(500, int(request.args.get("limit", 60))))
    except ValueError:
        offset, limit = 0, 60
    rows = _gallery_pngs()
    names = _gallery_names()
    who = request.args.get("character", "").strip()
    linked = request.args.get("linked", "").strip()
    only_sellable = request.args.get("commercial", "").strip() == "1"
    if only_sellable:
        rows = [(rel, ts) for rel, ts in rows if licenses.sidecar_info(_sidecar_path_for(rel))[0] == "yes"]
    infos = {}
    if who or linked in ("none", "any"):
        keep = []
        for rel, ts in rows:
            infos[rel] = _gallery_info(rel, names)
            chars, nlinks = infos[rel]
            if who == "none" and chars or who and who != "none" and gallery_chars.norm(who) not in {gallery_chars.norm(c["name"]) for c in chars}:
                continue
            if (linked == "none" and nlinks) or (linked == "any" and not nlinks):
                continue
            keep.append((rel, ts))
        rows = keep
    page = rows[offset:offset + limit]
    return jsonify({
        "items": [{"file": rel, "ts": ts, "characters": (infos.get(rel) or _gallery_info(rel, names))[0],
                   "commercial_use": licenses.sidecar_info(_sidecar_path_for(rel))[0], "link": _link_badge(rel)} for rel, ts in page],
        "total": len(rows), "offset": offset, "limit": limit,
    })


@app.route("/api/gallery-characters")
def gallery_characters():
    """Counts for the gallery's character filter: [{name, count, guessed}] most images first, plus how many images show no character."""
    names, counts, none, total = _gallery_names(), {}, 0, 0
    for rel, _ts in _gallery_pngs():
        total += 1
        chars = _gallery_info(rel, names)[0]
        none += 0 if chars else 1
        for c in chars:
            row = counts.setdefault(c["name"], {"name": c["name"], "count": 0, "guessed": 0})
            row["count"] += 1
            row["guessed"] += 1 if c["guessed"] else 0
    return jsonify({"characters": sorted(counts.values(), key=lambda r: (-r["count"], r["name"].lower())), "none": none, "total": total})


def _target_or_404(name):
    """(base url, error response) for a link target name from PROMPTFORGE_LINK_TARGETS."""
    base = link_targets.targets().get(name)
    return (base, None) if base else (None, (jsonify({"error": "unknown link target %r" % name}), 404))


@app.route("/api/link-targets")
def link_targets_list():
    """Every configured link target with its descriptor and entries (and, with ?file=<gallery relpath>, the entries that image names for certain).
    An unreachable target is listed with reachable:false and a message instead of failing the whole answer."""
    out = []
    meta = None
    if request.args.get("file"):
        p = _safe_gallery_path(request.args["file"])
        sp = _sidecar_path_for(request.args["file"]) if p else None
        meta = link_targets.read_sidecar(sp) if sp else {}
        meta["characters"] = gallery_chars.resolve(gallery_chars.raw_for(sp), _gallery_names()) if sp else []
    for name, base in link_targets.targets().items():
        try:
            desc = link_targets.descriptor(base)
            rows = link_targets.entries(base, desc)
            out.append({"name": name, "url": base, "reachable": True, "label": desc.get("label") or name, "forge": desc.get("forge") or name,
                        "roles": desc.get("roles") or [], "categories": desc.get("categories") or [], "max_per_role": desc.get("max_per_role") or 10,
                        "verdicts": desc.get("verdicts") or [], "entries": rows,
                        "preselect": link_targets.preselect((meta or {}).get("characters"), rows) if meta else []})
        except link_targets.TargetUnreachable as e:
            out.append({"name": name, "url": base, "reachable": False, "error": "%s is not reachable (%s). Start it and try again; the image was not touched." % (name, e)})
    return jsonify({"targets": out})


@app.route("/api/link-targets/<target>/counts/<slug>")
def link_target_counts(target, slug):
    """{role: n} of pictures already linked to one entry on the target."""
    base, err = _target_or_404(target)
    if err:
        return err
    try:
        return jsonify({"slug": slug, "counts": link_targets.counts(base, link_targets.descriptor(base), slug)})
    except link_targets.TargetUnreachable as e:
        return jsonify({"error": "%s is not reachable (%s)" % (target, e)}), 502


@app.route("/api/gallery/<path:name>/assign", methods=["POST"])
def gallery_assign(name):
    """Copy this gallery image to entries on a link target: {target?, targets:[{slug, role}], tag?, note?, verdict?, replace?:{slug: imageId}, names?:{slug: name}}.
    Answers {results:[...]} one per target (a 409 role-full carries the target's entries so the page can offer replace); 502 when the target cannot be
    reached at all. The gallery file is only read."""
    p = _safe_gallery_path(name)
    if not p or not os.path.isfile(p) or not p.endswith(".png"):
        return jsonify({"error": "no such gallery image"}), 404
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or not isinstance(body.get("targets"), list) or not body["targets"]:
        return jsonify({"error": "targets [{slug, role}] required"}), 400
    tname = body.get("target") or next(iter(link_targets.targets()), "")
    base, err = _target_or_404(tname)
    if err:
        return err
    try:
        results = link_targets.assign(base, name, p, _sidecar_path_for(name), body)
    except link_targets.TargetUnreachable as e:
        return jsonify({"error": "%s is not reachable (%s). The image was not touched." % (tname, e), "results": []}), 502
    return jsonify({"target": tname, "results": results})


_CLEAN_MIME = {"PNG": "image/png", "WEBP": "image/webp", "JPEG": "image/jpeg"}
_CLEAN_MAX = 50


def _clean_gallery_file(name):
    """(clean bytes, report, download name) for gallery image relpath `name`; the gallery file is only read. Raises LookupError for a
    bad or unknown path and clean.CleanError for a file that cannot be cleaned. Each clean copy is logged (source, hash, no prompt text)."""
    p = _safe_gallery_path(name)
    if not p or not os.path.isfile(p):
        raise LookupError(name)
    with open(p, "rb") as fh:
        data = fh.read()
    out, report = clean.strip_image(data)
    clean.log_export("gallery:" + name, out, report["removed"])
    return out, report, "clean_" + os.path.basename(p)


@app.route("/api/gallery-clean/<path:name>")
def gallery_clean(name):
    """A clean copy of a gallery image (no embedded checkpoint, LoRAs, prompt or seed) as a download. The gallery original is not touched."""
    try:
        out, report, fname = _clean_gallery_file(name)
    except LookupError:
        return jsonify({"error": "not found"}), 404
    except clean.CleanError as e:
        return jsonify({"error": str(e)}), 415
    return Response(out, mimetype=_CLEAN_MIME[report["format"]], headers={"Content-Disposition": 'attachment; filename="%s"' % fname})


@app.route("/api/gallery-clean", methods=["POST"])
def gallery_clean_many():
    """POST {names: [relpath, ...]} (at most 50) -> a zip of clean copies."""
    names = (request.get_json(silent=True) or {}).get("names")
    if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
        return jsonify({"error": "names must be a non-empty list of gallery paths"}), 400
    if len(names) > _CLEAN_MAX:
        return jsonify({"error": "at most %d images at once" % _CLEAN_MAX}), 400
    buf, used = io.BytesIO(), set()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for n in names:
            try:
                out, _report, fname = _clean_gallery_file(n)
            except LookupError:
                return jsonify({"error": "not found: %s" % n}), 404
            except clean.CleanError as e:
                return jsonify({"error": "%s: %s" % (n, e)}), 415
            base, k = fname, 1
            while fname in used:
                k += 1
                fname = "%d_%s" % (k, base)
            used.add(fname)
            z.writestr(fname, out)
    return Response(buf.getvalue(), mimetype="application/zip", headers={"Content-Disposition": 'attachment; filename="clean_images.zip"'})


@app.route("/api/gallery-recipe/<path:name>")
def gallery_recipe(name):
    """How a gallery image was made, read from its embedded metadata: {meta: imgmeta.read, match: imgmeta.match_registry} (404 for an unknown image)."""
    p = _safe_gallery_path(name)
    if not p or not os.path.isfile(p):
        return jsonify({"error": "not found"}), 404
    meta = imgmeta.read(p)
    try:
        installed = os.listdir(loras_mod.loras_dir())
    except OSError:
        installed = None
    return jsonify({"meta": meta, "match": imgmeta.match_registry(meta, loras_mod.load_registry(), installed)})


@app.route("/api/gallery-meta/<path:name>")
def gallery_meta(name):
    """The sidecar dict for a gallery image relpath (spec / prompt_used / seed …)."""
    p = _safe_gallery_path(name)
    if not p:
        return jsonify({}), 400
    d, base = os.path.split(p)
    sp = os.path.join(d, base.split("_")[0] + ".json")
    try:
        with open(sp) as fh:
            meta = json.load(fh)
    except OSError:
        return jsonify({})
    if isinstance(meta, dict):   # who this image shows, so the lightbox can name them
        meta["characters"] = gallery_chars.resolve(gallery_chars.raw_for(sp), _gallery_names())
    return jsonify(meta)


@app.route("/api/thumb/<path:name>")
def thumb(name):
    """Cached ~512px WebP thumbnail for a gallery image (lazily generated)."""
    dst = thumbs.ensure_thumb(GALLERY_DIR, name)
    if not dst:
        return send_from_directory(GALLERY_DIR, name)   # fall back to the original
    return send_from_directory(GALLERY_DIR, os.path.relpath(dst, GALLERY_DIR))


@app.route("/api/image/<path:name>", methods=["GET", "DELETE"])
def image(name):
    p = _safe_gallery_path(name)
    if not p:
        return jsonify({"error": "bad path"}), 400
    if request.method == "DELETE":
        deleted = []
        if os.path.isfile(p):
            os.remove(p)
            deleted.append(name)
        d, base = os.path.split(p)
        stem = base.split("_")[0]
        tp = os.path.join(d, thumbs.THUMB_SUBDIR, os.path.splitext(base)[0] + ".webp")
        if os.path.isfile(tp):
            os.remove(tp)
        # drop the sidecar once no image for that job remains
        if os.path.isdir(d) and not any(
                f.startswith(stem + "_") and f.endswith(".png") for f in os.listdir(d)):
            sp = os.path.join(d, stem + ".json")
            if os.path.isfile(sp):
                os.remove(sp)
        if deleted:
            events.publish("gallery-removed", {"file": name})
        return jsonify({"deleted": deleted})
    return send_from_directory(GALLERY_DIR, name)


# ---- the Library: pictures worth keeping (server/core/library.py); the gallery itself is never changed by any of these ----
def _library_error(e):
    if isinstance(e, library.NotFound):
        return jsonify({"error": str(e)}), 404
    return jsonify({"error": str(e)}), 400


@app.route("/api/library", methods=["GET", "POST"])
def library_collection():
    try:
        if request.method == "GET":
            return jsonify({"items": library.list_items(request.args.get("q", ""), request.args.get("tag", ""))})
        b = request.get_json(silent=True) or {}
        rec, created = library.save(b.get("file"), b.get("note", ""), b.get("tags", []), b.get("reason", "manual"), gallery_dir=GALLERY_DIR)
        return jsonify(rec), (201 if created else 200)
    except (library.LibraryError, library.NotFound) as e:
        return _library_error(e)


@app.route("/api/library/<iid>", methods=["GET", "PATCH", "DELETE"])
def library_item(iid):
    try:
        if request.method == "DELETE":
            library.remove(iid)
            library.purge_trash()
            return jsonify({"removed": iid})
        if request.method == "PATCH":
            b = request.get_json(silent=True) or {}
            return jsonify(library.update(iid, b.get("note"), b.get("tags")))
        return jsonify(library.get(iid))
    except (library.LibraryError, library.NotFound) as e:
        return _library_error(e)


@app.route("/api/library/<iid>/image")
def library_image(iid):
    try:
        p = library.picture_path(iid)
    except (library.LibraryError, library.NotFound) as e:
        return _library_error(e)
    return send_from_directory(os.path.dirname(p), os.path.basename(p))


# ---- the 7-day gallery sweep (server/core/gallery_sweep.py): a dry run by default, switched on only by the owner ----
@app.route("/api/sweep/plan")
def sweep_plan():
    return jsonify(gallery_sweep.plan(gallery_dir=GALLERY_DIR))


@app.route("/api/sweep/enable", methods=["POST"])
def sweep_enable():
    return jsonify({"enabled": gallery_sweep.set_enabled(True)})


@app.route("/api/sweep/disable", methods=["POST"])
def sweep_disable():
    return jsonify({"enabled": gallery_sweep.set_enabled(False)})


@app.route("/api/sweep/run", methods=["POST"])
def sweep_run():
    try:
        return jsonify(gallery_sweep.apply(gallery_dir=GALLERY_DIR))
    except gallery_sweep.SweepOff as e:
        return jsonify({"error": str(e)}), 403


# ---- hand-offs from the library forges (server/core/handoff.py): a picture to tweak or an empty slot to fill; they live one hour ----
def _handoff_error(e):
    return jsonify({"error": str(e)}), (404 if isinstance(e, handoff.NotFound) else 400)


@app.route("/api/handoff", methods=["POST"])
def handoff_create():
    try:
        raw = request.form.get("payload") if request.files or request.form else None
        payload = json.loads(raw) if raw else (request.get_json(silent=True) or {})
        up = request.files.get("image")
        data, ext = (None, ".png")
        if up is not None:
            data = up.stream.read(handoff.MAX_IMAGE_BYTES + 1)
            ext = os.path.splitext(up.filename or "")[1] or {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}.get((up.mimetype or "").lower(), ".png")
        hid = handoff.create(payload, data, ext)
        return jsonify({"id": hid, "url": "/?handoff=" + hid}), 201
    except ValueError as e:                       # HandoffError and bad JSON
        return _handoff_error(e)


@app.route("/api/handoff/<hid>")
def handoff_get(hid):
    try:
        rec = handoff.get(hid)
    except (handoff.HandoffError, handoff.NotFound) as e:
        return _handoff_error(e)
    out = handoff.resolve(rec)
    if rec.get("image"):
        out["image_url"] = "/api/handoff/%s/image" % hid
    return jsonify({"id": hid, "payload": out})


@app.route("/api/handoff/<hid>/image")
def handoff_image(hid):
    try:
        p = handoff.image_path(hid)
    except (handoff.HandoffError, handoff.NotFound) as e:
        return _handoff_error(e)
    return send_from_directory(os.path.dirname(p), os.path.basename(p))


jobs_routes.register(app)      # /api/jobs: the render job queue (server/core/jobs_routes.py)


if __name__ == "__main__":
    if gallery_sweep.enabled():
        gallery_sweep.apply(gallery_dir=GALLERY_DIR)      # only when the owner switched the sweep on
    library.purge_trash()
    os.makedirs(GALLERY_DIR, exist_ok=True)
    app.run(host="127.0.0.1", port=int(os.environ.get("PROMPTFORGE_PORT", 7430)),
            debug=bool(os.environ.get("PROMPTFORGE_DEBUG")), threaded=True)
