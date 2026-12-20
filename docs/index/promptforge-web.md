# promptforge: web/

<!-- wiki-index:start -->
Back to the [[doc/index/promptforge|repo map]].

## app

- `web/app-init.js` -- It defines UI initialization functions for queue summaries, run buttons, and preset selects with error handling.
- `web/app-init.test.js` -- A Node test file verifying that initApp handles never-resolving, later-resolving, and rejecting presets with retry.
- `web/app.js` -- The file defines a JavaScript SPA with DOM helpers, sampler logic, boot function, and utility functions.

## assign

- `web/assign-model.js` -- Pure helpers for a lightbox assign panel: grouping entries, role options, result descriptions, and API exports.
- `web/assign.js` -- A JavaScript module defining lightbox assign panel helpers including preselection, badge labels, DOM builders, and API posting functions.

## queue

- `web/queue.js` -- It defines pure functions for queue estimates, run outcomes, requester grouping, and header text formatting.
- `web/queue.test.js` -- Tests for refused reasons, stale reasons, and started-toast gating in queue.js.

## other

- `web/editor.js` -- A JavaScript skeleton editor defining a 15-joint 3D rig with FABRIK IK and COCO-18 mapping.
- `web/handoff.js` -- A self-contained module exposing validation, spec construction, description, and handoff ID extraction helpers.
- `web/index.html` -- An HTML page with UI controls for characters, themes, settings, styles, poses, models, LoRAs, and advanced generation parameters.
- `web/library.js` -- It exports parseTags, filterItems, sortNewest, savedSet, and tagCounts helpers for a library view.
- `web/licences.js` -- Defines model licence badge functions and constants for commercial use verdicts.
- `web/model-defaults.js` -- It defines sampler defaults for SDXL and Krea 2 models and provides functions to swap between them.
- `web/models.js` -- Pure functions for LoRA selection, model import planning, progress text, Civitai session status, and API key warnings.
- `web/recipe.js` -- Pure functions that extract image metadata into summary rows and a spec object for the lightbox recipe section.
- `web/style.css` -- CSS defining dark theme variables, layout, form controls, cards, grids, tag editor, preview, and canvas editor styles.
- `web/tile-dedupe.js` -- It exports a freshFiles function that filters files not in a shown set.
<!-- wiki-index:end -->
