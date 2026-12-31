"""Recipe core: load, validate, save and render krea2 recipes.

Recipes are YAML files under ``<DATA_DIR>/recipes`` (``PROMPTFORGE_DATA_DIR``
aware, via ``data.DATA_DIR``). ``save_recipe`` is the only writer; route modules
go through this module. Recipe files are parsed with the same ``yaml.safe_load``
approach as ``data._load_yaml``, but a malformed file is reported by name rather
than silently becoming an empty recipe.
"""

import os
import re
import tempfile

import yaml

from . import data

ENGINE = "krea2"
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
PLACEHOLDER_RE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")

REQUIRED_KEYS = ("name", "engine", "width", "height", "steps", "cfg", "slots")


def recipes_dir():
    """Default recipe directory, resolved at call time from DATA_DIR."""
    return os.path.join(data.DATA_DIR, "recipes")


def _read_recipe_file(path):
    """Parse one recipe file. Raises ValueError naming the file on bad YAML."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data_ = yaml.safe_load(fh)
    except yaml.YAMLError as exc:
        raise ValueError(f"failed to parse recipe file {path}: {exc}") from exc
    if not isinstance(data_, dict):
        raise ValueError(f"recipe file {path} must contain a mapping")
    return data_


def load_recipes(dir=None):
    """Return ``{name: doc}`` for every ``*.yaml`` in ``dir``.

    A missing directory yields ``{}``. Files that fail to parse are not dropped
    silently: after loading the rest, a ValueError naming every bad file is raised.
    """
    d = dir if dir is not None else recipes_dir()
    try:
        filenames = sorted(os.listdir(d))
    except FileNotFoundError:
        return {}
    out, bad = {}, []
    for fn in filenames:
        if not fn.endswith(".yaml") or fn.startswith("."):
            continue
        path = os.path.join(d, fn)
        try:
            doc = _read_recipe_file(path)
        except ValueError as exc:
            bad.append(str(exc))
            continue
        out[os.path.splitext(fn)[0]] = doc
    if bad:
        raise ValueError("; ".join(bad))
    return out


def get_recipe(name):
    """Return the recipe doc named ``name`` from the default directory, or None."""
    if not isinstance(name, str) or not SLUG_RE.match(name):
        return None
    path = os.path.join(recipes_dir(), name + ".yaml")
    if not os.path.isfile(path):
        return None
    return _read_recipe_file(path)


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def validate_recipe(doc):
    """Return a list of problem strings; an empty list means the recipe is valid."""
    if not isinstance(doc, dict):
        return ["recipe must be a mapping"]
    problems = []
    for key in REQUIRED_KEYS:
        if key not in doc:
            problems.append(f"missing required key '{key}'")
    if problems:
        return problems

    if doc["engine"] != ENGINE:
        problems.append(f"engine must be '{ENGINE}', got {doc['engine']!r}")

    name = doc["name"]
    if not isinstance(name, str) or not SLUG_RE.match(name):
        problems.append(f"name {name!r} is not a safe slug (lowercase letters, digits, '_' or '-')")

    for dim in ("width", "height"):
        v = doc[dim]
        if not _is_int(v):
            problems.append(f"{dim} must be an integer, got {v!r}")
        elif v % 16 != 0 or not 256 <= v <= 2048:
            problems.append(f"{dim} {v} must be a multiple of 16 within 256..2048")

    steps = doc["steps"]
    if not _is_int(steps) or not 1 <= steps <= 100:
        problems.append(f"steps {steps!r} must be an integer within 1..100")

    cfg = doc["cfg"]
    if not _is_number(cfg) or not 0 <= cfg <= 30:
        problems.append(f"cfg {cfg!r} must be a number within 0..30")

    loras = doc.get("loras")
    if loras is not None:
        if not isinstance(loras, list):
            problems.append("loras must be a list")
        else:
            for i, lora in enumerate(loras):
                if not isinstance(lora, dict):
                    problems.append(f"lora[{i}] must be a mapping")
                    continue
                if "name" not in lora:
                    problems.append(f"lora[{i}] missing 'name'")
                if "weight" not in lora:
                    problems.append(f"lora[{i}] missing 'weight'")
                elif not _is_number(lora["weight"]) or not -2 <= lora["weight"] <= 2:
                    problems.append(f"lora[{i}] weight {lora['weight']!r} must be a number within -2..2")
                if "trigger" not in lora:
                    problems.append(f"lora[{i}] missing 'trigger'")

    slots = doc["slots"]
    template = doc.get("prompt_template") or doc.get("template") or ""
    if not isinstance(template, str):
        problems.append("template must be a string")
        template = ""

    if isinstance(slots, list):
        if not all(isinstance(s, str) for s in slots):
            problems.append("slots must be a list of strings or a mapping")
            slot_names = set()
        else:
            slot_names = set(slots)
    elif isinstance(slots, dict):
        slot_names = set(slots.keys())
    else:
        problems.append("slots must be a mapping or a list of strings")
        slot_names = set()

    used = set(PLACEHOLDER_RE.findall(template))
    for slot in sorted(used - slot_names):
        problems.append(f"template placeholder '{{{slot}}}' is missing from slots")
    for slot in sorted(slot_names - used):
        problems.append(f"slot '{slot}' is not used in the template")
    return problems


def save_recipe(doc, overwrite=False, dir=None):
    """Validate and atomically write ``doc`` to ``<dir>/<name>.yaml``.

    Raises ValueError on validation problems and FileExistsError when the file
    exists and ``overwrite`` is false. Returns the written path. On a failed
    write the temp file is removed and the exception re-raised.
    """
    problems = validate_recipe(doc)
    if problems:
        raise ValueError("invalid recipe: " + "; ".join(problems))
    d = dir if dir is not None else recipes_dir()
    os.makedirs(d, exist_ok=True)
    target = os.path.join(d, doc["name"] + ".yaml")
    if os.path.exists(target) and not overwrite:
        raise FileExistsError(f"recipe '{doc['name']}' already exists; pass overwrite=True to replace it")
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".recipe-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            yaml.safe_dump(doc, fh, sort_keys=False, allow_unicode=True)
        os.replace(tmp, target)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    return target


def render_prompt(recipe, values):
    """Substitute ``{slot}`` placeholders in the recipe template from ``values``.

    Raises ValueError naming every slot that has no value.
    """
    values = values or {}
    template = recipe.get("prompt_template") or recipe.get("template", "") if isinstance(recipe, dict) else ""
    missing = []

    def _sub(m):
        slot = m.group(1)
        v = values.get(slot)
        if v is None:
            if slot not in missing:
                missing.append(slot)
            return ""
        return str(v)

    out = PLACEHOLDER_RE.sub(_sub, template)
    if missing:
        raise ValueError("missing value for slot(s): " + ", ".join(missing))
    return out
