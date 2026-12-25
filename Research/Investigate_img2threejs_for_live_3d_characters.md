---
tags: [live 3d, github, research, tool evaluation, threejs]
source: https://github.com/img2threejs/img2threejs
---

# Investigate img2threejs for live 3D characters

Source: https://github.com/img2threejs/img2threejs

## What is confirmed

- Earlier read-only pass (unverified in this pass): img2threejs builds editable Three.js models from a single photo, and can optionally call Hyper3D or Tripo to produce quick textured GLB drafts. This came from a raw README excerpt that was not re-read here.
- The full README could not be retrieved in this pass. The fetch returned only the GitHub page shell, so nothing below is confirmed from the README itself.

## Tool facts (README not retrieved)

- Install steps: unverified. The README was not readable in this pass.
- API: unverified. The README was not readable in this pass.
- Output format (GLB, glTF, or other): unverified. The README was not readable in this pass.
- License: unverified. Must be read from the repository before any adoption.

## Current state in promptforge

- The repo has no Three.js or 3D code. Searches for `threejs` and `three.js` returned nothing.
- Characters come from CharacterForge markdown notes, read by `server/core/cf_characters.py`.
- `_load` builds each character as `{name, weight, base, default_outfit, negative_add, _slug}`, plus `conditions` when the note defines a ladder.
- `_conditions` parses the ladder rungs `{id, name, keywords, negative}`.
- `_get_index` caches the index and rebuilds it when a directory or `.md` mtime changes.
- `get_character` looks up a character by slug or display name, case-insensitively.

## Mapping onto character data

A 3D character would need these existing fields as its source: `name`, `base`, `default_outfit`, `conditions`. The 3D output would sit beside these fields and would not replace them. This assumes these are the only character fields the app reads; unverified beyond `_load`.

## Live character

Assumed meaning (verify with the requester): a browser-rendered, animated Three.js character driven by the existing character data.

Any real-time update path must be driven by an event, such as a file change or a user action. It must never be a timer loop.

## Hazards

- Hyper3D and Tripo are cloud services. Any character data sent to them leaves the machine.
- Fields that would be sent to Hyper3D or Tripo: `name`, `base`, `default_outfit`, `conditions`, `negative_add`.
- Owner approval is required before any send to Hyper3D or Tripo.
- Local-first: the README excerpt read so far shows no local, non-cloud generation path. This stays unknown until the full README is read.
- Any Hyper3D or Tripo API key must come from config, not code. It is a required setting.
- Licensing: unverified, see above. License review stays manual.

## Verdict

Verdict: spike. Reason: the README could not be fully read and no local path is confirmed, so a small test is needed before any adoption decision.

First next step: convert one sample character to GLB with img2threejs, render it in a browser page, and report the result.

## Milestones

Milestone: read the full README and record install steps, API, output format, and license as verified or unverified.
Milestone: spike one sample character through img2threejs to GLB and render it in a browser page.
Milestone: integrate a GLB loader for the rendered character.
Milestone: add the event-driven live update path.
Milestone: add phone-width rendering.
