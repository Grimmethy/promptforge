# promptforge: server/core/

<!-- wiki-index:start -->
Back to the [[doc/index/promptforge|repo map]].

## comfy

- `server/core/comfy.py` -- It defines ComfyUI graph building, HTTP helpers, and a lease refresher with imports and constants.
- `server/core/comfy_proc.py` -- It defines GPU coordination logic for starting ComfyUI, including lease management and VRAM checks.

## gallery

- `server/core/gallery_chars.py` -- It defines functions to map gallery image sidecar data to character names with guessing logic.
- `server/core/gallery_refs.py` -- It defines functions to find gallery picture references in source files using a regex pattern.
- `server/core/gallery_sweep.py` -- It defines a 7-day gallery sweep that moves old pictures to trash unless they are in the library or referenced.

## gpu

- `server/core/gpu_client.py` -- A Python module defining a GPU broker client with acquire, heartbeat, release, status, cards, and forward functions.
- `server/core/gpu_session.py` -- The file defines a Forge GPU session manager that exclusively controls the GPU for ComfyUI while blocking Ollama.

## job

- `server/core/job_plan.py` -- Pure functions ordering queued jobs by priority and requester, plus timing file helpers and per-job duration estimates.
- `server/core/job_run.py` -- It defines route helpers for the Run queue button that read and write files and start or signal a supervisor.

## jobs

- `server/core/jobs.py` -- It defines a job queue with constants, classes, validation, and file storage functions.
- `server/core/jobs_routes.py` -- HTTP routes for a render job queue with loopback-only write enforcement and a tailnet gateway admission check.

## link

- `server/core/link_targets.py` -- The file defines functions for linking gallery images to entries in another forge via HTTP multipart uploads.
- `server/core/link_targets_api.py` -- It defines functions to assign gallery images to link targets and list configured link targets with their entries.

## other

- `server/core/__init__.py` -- an empty file
- `server/core/assemble.py` -- It defines functions to convert shot specifications into positive and negative prompt strings using character segments and scene tags.
- `server/core/cf_characters.py` -- It defines functions to read CharacterForge markdown character files and build an indexed dictionary of parsed character data.
- `server/core/civitai_session.py` -- It defines functions to manage a Civitai browser session via subprocess, including status checks, downloads, and login.
- `server/core/clean.py` -- The file defines functions to strip embedded metadata from PNG, WebP, JPEG, and video files.
- `server/core/data.py` -- It defines preset data loading, NSFW toggling, keyword helpers, and character listing.
- `server/core/events.py` -- It defines an in-process event fan-out system with subscriber queues, publish, subscribe, and unsubscribe functions.
- `server/core/handoff.py` -- It defines hand-off records with image or slot kinds, stored as JSON and picture files in a directory.
- `server/core/imgmeta.py` -- It reads generation metadata from images in ComfyUI, Tungsten, or A1111 formats using PIL.
- `server/core/library.py` -- The file defines a Python library module with classes, constants, and functions for managing a picture collection.
- `server/core/licenses.py` -- It defines functions to load a JSON model licence registry, look up licences by model name, and read sidecar files.
- `server/core/loras.py` -- It defines LoRA registry functions, validation, and trigger injection for SDXL and Illustrious paths.
- `server/core/model_importer.py` -- A Python module parsing Civitai or Hugging Face links into a plan for verified model file placement.
- `server/core/pose_ops.py` -- The file defines functions to load, save, transform, and render OpenPose keypoint frames with pose data.
- `server/core/presets_cache.py` -- A Python class implementing a mtime and size keyed cache for file-backed presets data with thread-safe get and load operations.
- `server/core/randomizer.py` -- A Python module defining a seeded character randomizer that generates keywords and a spec dictionary from trait and outfit pools.
- `server/core/repair.py` -- The file defines functions to resize an image and mask, send them to ComfyUI for inpainting, and composite the result back onto the original.
- `server/core/rig.py` -- It defines a 14-joint 3D stick rig with bone lengths, depth priors, and functions to build, normalize, and constrain it.
- `server/core/run_log.py` -- It defines a RunLog class for appending timing events to JSONL files and functions to summarize them.
- `server/core/secondbrain.py` -- Read-only Second Brain integration that lists character notes and turns them into character specs.
- `server/core/test_gpu_session.py` -- It defines test classes Base, PipelineYieldGuardEventTest, and StatusReadyIsJsonSafeTest with setUp methods and test methods.
- `server/core/themes.py` -- It defines Python functions to load, list, and resolve theme presets from a YAML data file.
- `server/core/thumbs.py` -- It defines a thumb_rel helper, an _within path validator, and an ensure_thumb function that lazily generates cached WebP thumbnails.
- `server/core/yaml_insert.py` -- A Python module implementing line-level text surgery to insert, update, or delete a single key in a YAML file while preserving comments.
<!-- wiki-index:end -->
