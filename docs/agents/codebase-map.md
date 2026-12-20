# Codebase Map

Where each file of promptforge is, and what it is for. Written once by the wiki index from git's file list; add or correct
rows by hand. The last column of each table, Context, holds wiki links only.

## Section 1 — root folder

| File | What it is for | Context |
|---|---|---|
| `.gitignore` | The file lists directories and files to be ignored by git version control. | [[doc/index/promptforge-root]] |
| `LICENSE` | It grants MIT license permissions for software copyrighted in 2026 by Grimmethy, including standard disclaimers and conditions. | [[doc/index/promptforge-root]] |
| `README.md` | It describes PromptForge Studio, a Flask web app that generates still images via ComfyUI's HTTP API. | [[doc/index/promptforge-root]] |
| `package.json` | It defines a Node package named promptforge with a description stating it is a ComfyUI-driven image generator with Python and static web UI components. | [[doc/index/promptforge-root]] |
| `register.js` | It exports an empty object and explains that PromptForge is a standalone web app, not an agent-manager plugin. | [[doc/index/promptforge-root]] |
| `requirements.txt` | Lists six Python packages with minimum version constraints for Flask, PyYAML, NumPy, OpenCV, and Pillow. | [[doc/index/promptforge-root]] |
| `run.sh` | It creates a virtual environment, installs dependencies, and runs server/app.py on port 7430. | [[doc/index/promptforge-root]] |

## Section 2 — `Docs/`

| File | What it is for | Context |
|---|---|---|
| `Docs/ARCH_REVIEW_CANDIDATES.md` | AC-1 through AC-4 document architecture review candidates with problems, solutions, and benefits. | [[doc/index/promptforge-docs]] |
| `Docs/FUNCTION_LENGTH_CANDIDATES.md` | The file lists two function decomposition candidates with strengths, file paths, code snippets, problems, solutions, and benefits. | [[doc/index/promptforge-docs]] |
| `Docs/GPU_FAMILY_PROTOCOL.md` | It describes a moved GPU protocol document, its location, and PromptForge's role as a client of the broker. | [[doc/index/promptforge-docs]] |
| `Docs/KREA2.md` | The file documents Krea 2 Turbo integration in PromptForge, including model files, job processing, and LoRA support. | [[doc/index/promptforge-docs]] |
| `Docs/OBSERVABILITY_FIX_CANDIDATES.md` | The file lists three observability fix candidates for ComfyUI server code with code snippets, problems, solutions, and benefits. | [[doc/index/promptforge-docs]] |
| `Docs/PERFORMANCE_FIX_CANDIDATES.md` | Lists four performance fix candidates with code snippets, problems, solutions, and benefits. | [[doc/index/promptforge-docs]] |
| `Docs/REFERENCES.md` | Lists five GitHub reference projects for PromptForge with descriptions and reasons for relevance. | [[doc/index/promptforge-docs]] |
| `Docs/comfyui-stopped-by-gpu-guard.md` | The file describes ComfyUI being stopped by a GPU guard due to a custom-node import exceeding a 90-second lease TTL. | [[doc/index/promptforge-docs]] |

## Section 3 — `data/`

| File | What it is for | Context |
|---|---|---|
| `data/backgrounds.yaml` | The file defines ten background scene descriptions with associated visual keywords and one empty entry. | [[doc/index/promptforge-data]] |
| `data/colors.yaml` | A YAML map of color names to tag strings for clothing colors. | [[doc/index/promptforge-data]] |
| `data/expressions.yaml` | A YAML file defining facial expression tags for characters, with entries like flat, grim, shy, and angry. | [[doc/index/promptforge-data]] |
| `data/loras.json` | A LoRA registry mapping model files to bases, triggers, weights, and aliases for ComfyUI. | [[doc/index/promptforge-data]] |
| `data/model-licenses.json` | A JSON file mapping ComfyUI model filenames to their license details, commercial use status, and verification dates. | [[doc/index/promptforge-data]] |
| `data/outfits.yaml` | The file defines a universal outfit pool with tag-fragment strings organized by gender, genre, subgenre, and key. | [[doc/index/promptforge-data]] |
| `data/poses.yaml` | The file defines body pose entries with keys and descriptions for various standing, kneeling, and lying positions. | [[doc/index/promptforge-data]] |
| `data/positions.yaml` | The file defines interaction and camera framing entries including solo portraits, two character side by side, embrace, pov, low angle hero shot, and high angle. | [[doc/index/promptforge-data]] |
| `data/role-keywords.json` | The file defines ten pose, action, expression, and neutral-reference character roles with keywords for image generation. | [[doc/index/promptforge-data]] |
| `data/sites.toml` | It lists civitai.com as a site to sign in to by hand, noting that PromptForge never types or stores the password. | [[doc/index/promptforge-data]] |
| `data/styles.yaml` | The file defines art style entries with associated rendering tags for image generation. | [[doc/index/promptforge-data]] |
| `data/supporting.yaml` | It defines YAML entries for supporting character presets including human males, guards, goblin crowds, prisoners, cultists, and familiars. | [[doc/index/promptforge-data]] |
| `data/sweep-reference-sources.json` | It lists four forges with their repo names and JSON globs for gallery picture name references. | [[doc/index/promptforge-data]] |
| `data/themes.yaml` | The file defines nine theme presets with style, setting, palette, lighting, and negative prompt configurations. | [[doc/index/promptforge-data]] |
| `data/tones.yaml` | A YAML file defining six tone entries with comma-separated tags for expression, camera, and lighting. | [[doc/index/promptforge-data]] |

## Section 4 — `data/characters/`

| File | What it is for | Context |
|---|---|---|
| `data/characters/_TEMPLATE.yaml` | It is a YAML template for adding a character with fields for name, weight, base traits, default outfit, and negative additions. | [[doc/index/promptforge-data-characters]] |
| `data/characters/cindy.yaml` | The file defines a character named Cindy with physical traits, a default outfit, and an empty negative prompt. | [[doc/index/promptforge-data-characters]] |
| `data/characters/gobs.yaml` | The file defines a goblin girl character named Gobs with green skin and orange hair, including prompts and negative prompts. | [[doc/index/promptforge-data-characters]] |
| `data/characters/lucky.yaml` | The file defines a character named Lucky the Pocket Gnome with visual descriptions and outfit settings. | [[doc/index/promptforge-data-characters]] |
| `data/characters/marcus.yaml` | The file defines a character named Marcus with a dark-skinned male base prompt and negative blocks for green skin and goblin features. | [[doc/index/promptforge-data-characters]] |

## Section 5 — `data/cn_positions/`

| File | What it is for | Context |
|---|---|---|
| `data/cn_positions/_view_tags.yaml` | Maps camera view keys to descriptive prompt tags for use by a Position ControlNet node. | [[doc/index/promptforge-data-cn-positions]] |
| `data/cn_positions/all_fours.yaml` | It defines a game called All Fours for one person with tags and a skeleton file reference. | [[doc/index/promptforge-data-cn-positions]] |
| `data/cn_positions/bent_over.yaml` | The file defines a pose named Bent Over with one person, specific tags, and a skeleton reference. | [[doc/index/promptforge-data-cn-positions]] |
| `data/cn_positions/face_to_face_standing.yaml` | It defines a two-person face-to-face standing pose with hetero and kissing tags using a JSON skeleton file. | [[doc/index/promptforge-data-cn-positions]] |
| `data/cn_positions/kneeling.yaml` | The file defines a Kneeling pose for one person with tags and a skeleton reference. | [[doc/index/promptforge-data-cn-positions]] |
| `data/cn_positions/laying_on_back.yaml` | It defines a pose named Laying on back with one person, six tags, and a skeleton file reference. | [[doc/index/promptforge-data-cn-positions]] |
| `data/cn_positions/sitting.yaml` | The file defines a sitting pose with one person, tags, and a skeleton reference. | [[doc/index/promptforge-data-cn-positions]] |
| `data/cn_positions/standing.yaml` | The file defines a standing pose with one person, specific tags, and references a skeleton file. | [[doc/index/promptforge-data-cn-positions]] |

## Section 6 — `data/cn_positions/keypoints/`

| File | What it is for | Context |
|---|---|---|
| `data/cn_positions/keypoints/all_fours.json` | It defines a 15-joint human skeleton rig with root at waist, listing joint coordinates and bone lengths. | [[doc/index/promptforge-data-cn-positions-keypoints]] |
| `data/cn_positions/keypoints/bent_over.json` | It defines a 3D skeleton rig with joint coordinates and bone lengths for a bent-over pose. | [[doc/index/promptforge-data-cn-positions-keypoints]] |
| `data/cn_positions/keypoints/face_to_face_standing.json` | The file contains two rigs with 3D joint coordinates and bone lengths for a standing human figure. | [[doc/index/promptforge-data-cn-positions-keypoints]] |
| `data/cn_positions/keypoints/kneeling.json` | It defines a 15-joint skeleton rig with root waist, joint coordinates, and eight bone lengths. | [[doc/index/promptforge-data-cn-positions-keypoints]] |
| `data/cn_positions/keypoints/laying_on_back.json` | It defines a 3D skeleton rig with joint coordinates and bone lengths for a laying-on-back pose. | [[doc/index/promptforge-data-cn-positions-keypoints]] |
| `data/cn_positions/keypoints/sitting.json` | The file defines a 3D skeleton rig with 15 joint coordinates and 8 bone lengths for a sitting pose. | [[doc/index/promptforge-data-cn-positions-keypoints]] |
| `data/cn_positions/keypoints/standing.json` | It defines a standing pose rig with 16 joint coordinates and 8 bone lengths. | [[doc/index/promptforge-data-cn-positions-keypoints]] |

## Section 7 — `data/randomizer/`

| File | What it is for | Context |
|---|---|---|
| `data/randomizer/outfit_pools.yaml` | The file defines outfit pools for a character randomizer, keyed by style categories including cute, fantasy, bdsm, casual, and formal. | [[doc/index/promptforge-data-randomizer]] |
| `data/randomizer/traits.yaml` | It defines weighted trait pools for a character randomizer, including species, body, skin, hair, eyes, and accessories. | [[doc/index/promptforge-data-randomizer]] |

## Section 8 — `data/slot-banks/`

| File | What it is for | Context |
|---|---|---|
| `data/slot-banks/characters.json` | The file defines character reference slots including neutral poses, actions, expressions, and settings with tags and descriptions. | [[doc/index/promptforge-data-slot-banks]] |
| `data/slot-banks/defaults.json` | It defines negative prompts, image sizes, priority list, and a target count for slot banks. | [[doc/index/promptforge-data-slot-banks]] |
| `data/slot-banks/overrides.json` | The file defines always_clothed true for Zap and Zip entries. | [[doc/index/promptforge-data-slot-banks]] |

## Section 9 — `gallery/`

| File | What it is for | Context |
|---|---|---|
| `gallery/.gitkeep` | an empty file | [[doc/index/promptforge-gallery]] |

## Section 10 — `scripts/`

| File | What it is for | Context |
|---|---|---|
| `scripts/civitai_fetch.py` | A Python script that uses Playwright and site_sessions to check Civitai login status or download a file via a signed-in browser session. | [[doc/index/promptforge-scripts]] |
| `scripts/clean_images.py` | A Python script that removes embedded metadata from images and videos, logging removals to a JSONL file. | [[doc/index/promptforge-scripts]] |
| `scripts/shard_gallery.py` | Moves PNG and JSON files from a gallery folder into YYYY-MM subfolders by mtime and warms thumbnails. | [[doc/index/promptforge-scripts]] |
| `scripts/split_nsfw.py` | A Python script that moves explicit content from tracked YAML files into a gitignored NSFW overlay directory. | [[doc/index/promptforge-scripts]] |

## Section 11 — `scripts/jobs/`

| File | What it is for | Context |
|---|---|---|
| `scripts/jobs/test_run_log.py` | Tests for swap_kind, window_run supervision, and unwritable run log event reporting. | [[doc/index/promptforge-scripts-jobs]] |
| `scripts/jobs/test_runner_timing_log.py` | Tests that timing write failures are logged without aborting the job and that successful writes produce no error messages. | [[doc/index/promptforge-scripts-jobs]] |
| `scripts/jobs/__init__.py` | It describes a command line for the render job queue supporting add, status, show, hold, release, and remove operations. | [[doc/index/promptforge-scripts-jobs]] |
| `scripts/jobs/__main__.py` | It imports main from cli and exits with its return value when run as a script. | [[doc/index/promptforge-scripts-jobs]] |
| `scripts/jobs/cli.py` | A Python CLI for managing render jobs with commands for adding, listing, running, estimating, and controlling windows. | [[doc/index/promptforge-scripts-jobs]] |
| `scripts/jobs/destinations.py` | It defines a function that delivers images to none, a copy directory, or CharacterForge. | [[doc/index/promptforge-scripts-jobs]] |
| `scripts/jobs/runner.py` | A Python script that runs queued image generation jobs through PromptForge with retry logic and exit codes. | [[doc/index/promptforge-scripts-jobs]] |
| `scripts/jobs/window_run.py` | A Python script that runs a single render window by taking Forge mode, executing a job, and leaving Forge mode. | [[doc/index/promptforge-scripts-jobs]] |

## Section 12 — `scripts/slot_fill/`

| File | What it is for | Context |
|---|---|---|
| `scripts/slot_fill/README.md` | A breadth-first batch engine that fills image slots for library forges using PromptForge across ten rounds. | [[doc/index/promptforge-scripts-slot-fill]] |
| `scripts/slot_fill/__init__.py` | A docstring describing a slot-fill engine that fills image slots breadth first through PromptForge. | [[doc/index/promptforge-scripts-slot-fill]] |
| `scripts/slot_fill/__main__.py` | Defines a main entry point that calls the cli module's main function and exits with its return code. | [[doc/index/promptforge-scripts-slot-fill]] |
| `scripts/slot_fill/adapter.py` | Defines an Adapter base class with methods for entries, roles, counts, target, build_spec, and link. | [[doc/index/promptforge-scripts-slot-fill]] |
| `scripts/slot_fill/banks.py` | It defines a Banks class and load function to read JSON variation banks and validate them. | [[doc/index/promptforge-scripts-slot-fill]] |
| `scripts/slot_fill/cli.py` | Defines CLI subcommands run, status, and report for a slot-filling pipeline with breadth-first filling and disk usage reporting. | [[doc/index/promptforge-scripts-slot-fill]] |
| `scripts/slot_fill/engine.py` | It defines a breadth-first run loop that generates images for entries and roles, with state tracking and failure handling. | [[doc/index/promptforge-scripts-slot-fill]] |
| `scripts/slot_fill/errors.py` | Defines SlotFillError, a RuntimeError subclass for slot-fill engine failures. | [[doc/index/promptforge-scripts-slot-fill]] |
| `scripts/slot_fill/headroom.py` | It defines headroom profiles with thresholds and functions to check system load against them. | [[doc/index/promptforge-scripts-slot-fill]] |
| `scripts/slot_fill/pf_client.py` | A PromptForge client that generates one picture and manages GPU sessions using only the standard library. | [[doc/index/promptforge-scripts-slot-fill]] |
| `scripts/slot_fill/report.py` | It defines functions to read a JSONL manifest, build contact sheets with Pillow, and write a summary markdown report. | [[doc/index/promptforge-scripts-slot-fill]] |

## Section 13 — `scripts/slot_fill/adapters/`

| File | What it is for | Context |
|---|---|---|
| `scripts/slot_fill/adapters/__init__.py` | It declares one adapter per library forge for the engine's Adapter interface. | [[doc/index/promptforge-scripts-slot-fill-adapters]] |
| `scripts/slot_fill/adapters/characterforge.py` | A Python module defining a CharacterForge slot-fill adapter with HTTP API helpers, clothing tag stripping, outfit selection, and multipart upload support. | [[doc/index/promptforge-scripts-slot-fill-adapters]] |
| `scripts/slot_fill/adapters/objectforge.py` | A stub ObjectForge adapter that lists wanted objects and raises NotImplementedError for counts, build_spec, and link. | [[doc/index/promptforge-scripts-slot-fill-adapters]] |

## Section 14 — `server/`

| File | What it is for | Context |
|---|---|---|
| `server/presets-cache.js` | It exports a createPresetsCache function that caches values by file signature. | [[doc/index/promptforge-server]] |
| `server/presets-cache.test.js` | Tests for presets-cache.js covering cache hits, rebuilds on change, concurrent cold calls, and failure recovery. | [[doc/index/promptforge-server]] |
| `server/app.py` | It is a Python Flask backend file containing server code, imports, and route definitions. | [[doc/index/promptforge-server]] |

## Section 15 — `server/core/`

| File | What it is for | Context |
|---|---|---|
| `server/core/comfy.py` | It defines ComfyUI graph building, HTTP helpers, and a lease refresher with imports and constants. | [[doc/index/promptforge-server-core]] |
| `server/core/comfy_proc.py` | It defines ComfyUI startup logic with GPU lease coordination, environment-configured constants, and health probes for ComfyUI and Ollama. | [[doc/index/promptforge-server-core]] |
| `server/core/gallery_chars.py` | It defines functions to extract character names from gallery image sidecar files using a name cache and mtime-based caching. | [[doc/index/promptforge-server-core]] |
| `server/core/gallery_refs.py` | It defines functions to find gallery picture references in source files using a regex pattern. | [[doc/index/promptforge-server-core]] |
| `server/core/gallery_sweep.py` | It defines a 7-day gallery sweep that moves old pictures to trash unless they are in the library or referenced. | [[doc/index/promptforge-server-core]] |
| `server/core/gpu_client.py` | A Python client for a GPU broker with acquire, heartbeat, release, and job-hold functions. | [[doc/index/promptforge-server-core]] |
| `server/core/gpu_session.py` | It defines a GPU session manager that acquires a lease, evicts Ollama models, starts ComfyUI, and runs a keeper thread to maintain the lease. | [[doc/index/promptforge-server-core]] |
| `server/core/job_plan.py` | Pure functions ordering queued jobs by priority and requester, plus timing file helpers and per-job duration estimates. | [[doc/index/promptforge-server-core]] |
| `server/core/job_run.py` | It defines route helpers for the Run queue button that read and write files and start or signal a supervisor. | [[doc/index/promptforge-server-core]] |
| `server/core/jobs.py` | It defines a job queue with constants, classes, validation, and file storage functions. | [[doc/index/promptforge-server-core]] |
| `server/core/jobs_routes.py` | HTTP routes for a render job queue with loopback-only write enforcement and a tailnet gateway admission check. | [[doc/index/promptforge-server-core]] |
| `server/core/link_targets.py` | The file defines functions for linking gallery images to entries in another forge via HTTP multipart POST requests. | [[doc/index/promptforge-server-core]] |
| `server/core/link_targets_api.py` | It defines functions to assign gallery images to link targets and list configured link targets with their entries. | [[doc/index/promptforge-server-core]] |
| `server/core/__init__.py` | an empty file | [[doc/index/promptforge-server-core]] |
| `server/core/assemble.py` | It defines functions to convert shot specifications into positive and negative prompt strings using character segments and scene tags. | [[doc/index/promptforge-server-core]] |
| `server/core/cf_characters.py` | Reads CharacterForge Markdown character files with YAML frontmatter and Danbooru keyword blocks. | [[doc/index/promptforge-server-core]] |
| `server/core/civitai_session.py` | It defines functions to manage a Civitai browser session via subprocess, including status checks, downloads, and login. | [[doc/index/promptforge-server-core]] |
| `server/core/clean.py` | The file defines functions to strip embedded metadata from PNG, WebP, JPEG, and video files. | [[doc/index/promptforge-server-core]] |
| `server/core/data.py` | It defines preset data loading, NSFW toggling, keyword helpers, and character listing. | [[doc/index/promptforge-server-core]] |
| `server/core/events.py` | It defines an in-process event fan-out system with subscriber queues, publish, subscribe, and unsubscribe functions. | [[doc/index/promptforge-server-core]] |
| `server/core/handoff.py` | It defines hand-off records with image or slot kinds, stored as JSON and picture files in a directory. | [[doc/index/promptforge-server-core]] |
| `server/core/imgmeta.py` | It reads generation metadata from images in ComfyUI, Tungsten, or A1111 formats using PIL. | [[doc/index/promptforge-server-core]] |
| `server/core/library.py` | The file defines a Python library module with classes, constants, and functions for managing a picture collection. | [[doc/index/promptforge-server-core]] |
| `server/core/licenses.py` | It defines functions to load a JSON model licence registry, look up licences by model name, and read sidecar files. | [[doc/index/promptforge-server-core]] |
| `server/core/loras.py` | It defines LoRA registry functions, validation, and trigger injection for SDXL and Illustrious paths. | [[doc/index/promptforge-server-core]] |
| `server/core/model_importer.py` | A Python module parsing Civitai or Hugging Face links into a plan for verified model file placement. | [[doc/index/promptforge-server-core]] |
| `server/core/pose_ops.py` | The file defines functions to load, save, transform, and render OpenPose keypoint frames with pose data. | [[doc/index/promptforge-server-core]] |
| `server/core/presets_cache.py` | A Python class implementing a mtime and size keyed cache for file-backed presets data with thread-safe get and load operations. | [[doc/index/promptforge-server-core]] |
| `server/core/randomizer.py` | A Python module defining a seeded character randomizer that generates keywords and a spec dictionary from trait and outfit pools. | [[doc/index/promptforge-server-core]] |
| `server/core/repair.py` | The file defines functions to resize an image and mask, send them to ComfyUI for inpainting, and composite the result back onto the original. | [[doc/index/promptforge-server-core]] |
| `server/core/rig.py` | It defines a 14-joint 3D stick rig with bone lengths, depth priors, and functions to build, normalize, and constrain it. | [[doc/index/promptforge-server-core]] |
| `server/core/run_log.py` | It defines a RunLog class for appending timing events to JSONL files and functions to summarize them. | [[doc/index/promptforge-server-core]] |
| `server/core/secondbrain.py` | Read-only Second Brain integration that lists character notes and turns them into character specs. | [[doc/index/promptforge-server-core]] |
| `server/core/test_gpu_session.py` | It defines a Base test class with mocked fixtures and a ComfyUpWaitTest class for gpu_session tests. | [[doc/index/promptforge-server-core]] |
| `server/core/themes.py` | It defines Python functions to load, list, and resolve theme presets from a YAML data file. | [[doc/index/promptforge-server-core]] |
| `server/core/thumbs.py` | It defines a thumb_rel helper, an _within path validator, and an ensure_thumb function that lazily generates cached WebP thumbnails. | [[doc/index/promptforge-server-core]] |
| `server/core/yaml_insert.py` | A Python module implementing line-level text surgery to insert, update, or delete a single key in a YAML file while preserving comments. | [[doc/index/promptforge-server-core]] |

## Section 16 — `server/core/vendor/`

| File | What it is for | Context |
|---|---|---|
| `server/core/vendor/__init__.py` | an empty file | [[doc/index/promptforge-server-core-vendor]] |
| `server/core/vendor/dwpose_draw.py` | It defines Keypoint, BodyResult, PoseResult NamedTuples and draw functions for body, hand, and face poses using OpenCV and numpy. | [[doc/index/promptforge-server-core-vendor]] |

## Section 17 — `test/`

| File | What it is for | Context |
|---|---|---|
| `test/test_assign_model.py` | Python unittest file that runs node to test pure helpers in web/assign-model.js. | [[doc/index/promptforge-test]] |
| `test/test_cf_characters.py` | A Python unittest module testing the cf_characters module's character listing, retrieval, shadowing, and legacy name resolution. | [[doc/index/promptforge-test]] |
| `test/test_civitai_fetch.py` | Tests civitai_fetch fetch and status functions using fake sessions, contexts, pages, and download objects. | [[doc/index/promptforge-test]] |
| `test/test_civitai_session.py` | The file contains Python unit tests for a civitai session module with fake runners and Popen mocks. | [[doc/index/promptforge-test]] |
| `test/test_clean.py` | It contains Python unit tests for an image metadata stripping function. | [[doc/index/promptforge-test]] |
| `test/test_conditions.py` | It is a Python unittest file that tests condition levels from a CharacterForge ladder. | [[doc/index/promptforge-test]] |
| `test/test_data_load_themes.py` | It contains four unittest test methods verifying the shallow-merge contract of data.load_themes(). | [[doc/index/promptforge-test]] |
| `test/test_gallery_chars.py` | A Python unittest file testing gallery character resolution, filtering, and paging logic. | [[doc/index/promptforge-test]] |
| `test/test_gallery_delete_count.py` | A Python unittest file verifying that web/app.js uses dropTiles to lower gallery counters exactly once. | [[doc/index/promptforge-test]] |
| `test/test_gallery_events.py` | It contains Python unit tests for an events module and API routes. | [[doc/index/promptforge-test]] |
| `test/test_gallery_preview_shape.py` | A Python unittest file verifying CSS rules for gallery tile aspect ratios, cropping prevention, and responsive layout. | [[doc/index/promptforge-test]] |
| `test/test_gallery_sweep.py` | A Python test file containing unittest cases for gallery reference scanning and sweep functionality. | [[doc/index/promptforge-test]] |
| `test/test_gpu_acquire_wait.py` | Tests GPU acquire wait behavior including timeout budget, slow success, and error reason propagation. | [[doc/index/promptforge-test]] |
| `test/test_handoff.py` | It is a Python unittest file testing handoff creation, retrieval, expiration, slot spec building, and input validation. | [[doc/index/promptforge-test]] |
| `test/test_imgmeta.py` | It tests image metadata extraction from PNG, WebP, and A1111 text formats. | [[doc/index/promptforge-test]] |
| `test/test_importer_connect.py` | Tests for IPv4-first socket connection and metadata deadline enforcement in the model importer. | [[doc/index/promptforge-test]] |
| `test/test_job_destinations.py` | Tests for copy-dir and CharacterForge destination delivery with mocked posts and temp folders. | [[doc/index/promptforge-test]] |
| `test/test_job_plan.py` | Tests for job ordering and time estimation functions in the render job runner. | [[doc/index/promptforge-test]] |
| `test/test_job_run_routes.py` | A Python unit test file for Flask job run API routes with mocked spawner and signal sender. | [[doc/index/promptforge-test]] |
| `test/test_job_runner.py` | The file contains Python unit tests for a render job runner with fake clock, fake PromptForge, and temporary directories. | [[doc/index/promptforge-test]] |
| `test/test_job_window_run.py` | It contains Python unit tests for a window run supervisor using fake dashboard, runner, clock, and temp folders. | [[doc/index/promptforge-test]] |
| `test/test_jobs.py` | It contains Python unittest test cases for job normalization, licence checking, and an atomic file store. | [[doc/index/promptforge-test]] |
| `test/test_jobs_cli.py` | It contains Python unit tests for a jobs CLI covering add, status, show, hold, release, remove, run, and estimate commands. | [[doc/index/promptforge-test]] |
| `test/test_jobs_routes.py` | Tests for Flask HTTP routes handling job creation, validation, loopback checks, listing, retrieval, and summary counts. | [[doc/index/promptforge-test]] |
| `test/test_krea2.py` | It contains Python unit tests for a Krea 2 Turbo image generation engine. | [[doc/index/promptforge-test]] |
| `test/test_krea2_img2img.py` | It is a Python unittest file testing Krea 2 image-to-image and inpaint graph building and image preparation. | [[doc/index/promptforge-test]] |
| `test/test_library.py` | A Python test file for a library module that saves, lists, updates, and removes items with trash functionality. | [[doc/index/promptforge-test]] |
| `test/test_licenses.py` | The file contains Python unit tests for a model license registry, lookup rules, sidecar snapshots, API presets, and gallery filters. | [[doc/index/promptforge-test]] |
| `test/test_link_assign.py` | A Python test file defining a stub HTTP server and unittest cases for a gallery image assignment feature. | [[doc/index/promptforge-test]] |
| `test/test_lora_stack.py` | It contains Python unit tests for the LoRA registry, validation, and trigger logic. | [[doc/index/promptforge-test]] |
| `test/test_mobile_layout.py` | It contains Python unittest cases verifying CSS and HTML for a mobile layout. | [[doc/index/promptforge-test]] |
| `test/test_model_defaults.py` | Tests that model-defaults.js returns Krea and SDXL defaults matching the server. | [[doc/index/promptforge-test]] |
| `test/test_model_importer.py` | The file contains Python unit tests for a model importer module that parses links, builds plans, and downloads files. | [[doc/index/promptforge-test]] |
| `test/test_models_routes.py` | It contains Python unit tests for model import API routes using fakes and temp folders. | [[doc/index/promptforge-test]] |
| `test/test_models_session_routes.py` | Tests for session-based model import and session status API routes. | [[doc/index/promptforge-test]] |
| `test/test_queue_ui.py` | It contains Python unit tests for JavaScript queue formatting, grouping, and wiring helpers. | [[doc/index/promptforge-test]] |
| `test/test_regenerate_from_gallery.py` | Unit tests for the /api/regenerate endpoint's from_gallery parameter, covering path validation, upload precedence, and defaults. | [[doc/index/promptforge-test]] |
| `test/test_slot_fill_banks.py` | It contains Python unit tests for slot-fill variation banks, including role validation, rotation logic, and target configuration. | [[doc/index/promptforge-test]] |
| `test/test_slot_fill_cf_adapter.py` | It defines a fake HTTP server and unit tests for the CharacterForge slot-fill adapter. | [[doc/index/promptforge-test]] |
| `test/test_slot_fill_cli.py` | It contains Python unit tests for slot-fill CLI argument parsing, run sequences, GPU handling, and forge mode. | [[doc/index/promptforge-test]] |
| `test/test_slot_fill_engine.py` | A Python test file defining fake adapters and clients to unit test a slot-fill engine's run loop. | [[doc/index/promptforge-test]] |
| `test/test_slot_fill_report.py` | A Python unittest file testing the slot-fill report generation with assertions on summary text and file outputs. | [[doc/index/promptforge-test]] |
| `test/test_tile_dedupe.py` | Tests for a tile deduplication helper and its wiring in app.js and index.html. | [[doc/index/promptforge-test]] |
| `test/test_tones.py` | Unit tests for tone loading, assembly, and UI integration in a prompt generation system. | [[doc/index/promptforge-test]] |
| `test/test_verbatim_prompt.py` | It defines unit tests for verbatim prompt mode in a Python test file. | [[doc/index/promptforge-test]] |
| `test/__init__.py` | an empty file | [[doc/index/promptforge-test]] |
| `test/handoff.test.js` | Tests for handoff.js helpers and app.js hand-off behavior including boot ordering. | [[doc/index/promptforge-test]] |
| `test/library.test.js` | Tests for library.js helpers and verifies index.html, app.js, and style.css contain expected Library view code. | [[doc/index/promptforge-test]] |
| `test/lightbox.test.js` | A Node.js test file verifying lightbox HTML structure, close behavior, keyboard handling, and CSS styling. | [[doc/index/promptforge-test]] |
| `test/models.test.js` | It contains Node.js tests for pure functions in web/models.js including LoRA filtering, sizing, and progress text formatting. | [[doc/index/promptforge-test]] |
| `test/promptforge_layout.test.js` | A Node test file that reads app.js and style.css to assert static CSS and JS content for a PromptForge layout fix. | [[doc/index/promptforge-test]] |
| `test/recipe.test.js` | It tests summary, spec, and loraLine functions with various recipe inputs and assertions. | [[doc/index/promptforge-test]] |
| `test/sweep-box.test.js` | Four Node tests verifying the sweep box HTML structure, JavaScript event handling, button logic, and API route usage. | [[doc/index/promptforge-test]] |

## Section 18 — `test/fixtures/`

| File | What it is for | Context |
|---|---|---|
| `test/fixtures/sdxl_graphs_before_loras.json` | It contains three JSON graph definitions named single, skeleton, and two. | [[doc/index/promptforge-test-fixtures]] |

## Section 19 — `tests/`

| File | What it is for | Context |
|---|---|---|
| `tests/test_app_js_comfy_start.py` | A Python unittest file verifying that web/app.js contains references to a start failure reason, log tail, and pipeline GPU guard. | [[doc/index/promptforge-tests]] |
| `tests/test_batch_comfy_down.py` | Tests POST /api/jobs/run behavior when ComfyUI is down, patched, and already up. | [[doc/index/promptforge-tests]] |
| `tests/test_cf_cache.py` | A Python test file containing unit tests for the mtime-based index cache in cf_characters.py. | [[doc/index/promptforge-tests]] |
| `tests/test_comfy_proc_start.py` | Tests for ComfyUI start bookkeeping including started-at tracking, failure details, and backward compatibility. | [[doc/index/promptforge-tests]] |
| `tests/test_evict_ollama.py` | A Python test file that verifies the evict_ollama_models function sends concurrent unload requests to Ollama. | [[doc/index/promptforge-tests]] |
| `tests/test_foreign_lease.py` | Tests that PromptForge refuses fresh foreign GPU leases, takes over stale ones, and parses ISO timestamps. | [[doc/index/promptforge-tests]] |
| `tests/test_gpu_claim.py` | Tests for GPU claim logic including eviction, lease management, host RAM checks, and ComfyUI readiness. | [[doc/index/promptforge-tests]] |
| `tests/test_gpu_client.py` | A Python test file defining a fake HTTP broker and unit tests for a GPU client module. | [[doc/index/promptforge-tests]] |
| `tests/test_gpu_session.py` | The file contains Python unit tests for a GPU session module with mocked dependencies and test classes for begin operations. | [[doc/index/promptforge-tests]] |
| `tests/test_gpu_wiring.py` | The file contains Python unit tests for GPU session selection logic in comfy.py and GPU API routes. | [[doc/index/promptforge-tests]] |
| `tests/test_krea2_defaults.py` | Tests verify Krea 2 sampler defaults and SDXL unaffected behavior in resolve_job. | [[doc/index/promptforge-tests]] |
| `tests/test_krea2_loras.py` | A Python unittest file testing Krea 2 LoRA validation, trigger prefixing, and prompt building functions. | [[doc/index/promptforge-tests]] |
| `tests/test_lease_endpoints.py` | A Python unittest file testing Forge lease endpoint scoping behavior with Ollama URLs. | [[doc/index/promptforge-tests]] |
| `tests/test_link_targets_api.py` | Stub-server tests for link_targets.assign failure paths using stdlib only. | [[doc/index/promptforge-tests]] |
| `tests/test_protocol_pointer.py` | A Python unittest file verifying that a markdown document points to a broker repository and names specific client variables. | [[doc/index/promptforge-tests]] |
| `tests/test_repair.py` | It defines six unittest test methods for the repair module's work_size, prepare, finish, and build_repair_graph functions. | [[doc/index/promptforge-tests]] |
| `tests/test_runner_models_failure.py` | Tests verifying that runner logs pf.models() failures, returns 1, and continues normally on success. | [[doc/index/promptforge-tests]] |
| `tests/test_steps_bound.py` | Tests check_steps, resolve_job, and routes for the steps parameter bounded to 1..60. | [[doc/index/promptforge-tests]] |
| `tests/test_styles.py` | A Python unittest file that loads data/styles.yaml and asserts the flat vector sticker entry contains no negation words. | [[doc/index/promptforge-tests]] |

## Section 20 — `ui/`

| File | What it is for | Context |
|---|---|---|
| `ui/promptforge-tab.js` | It registers a plugin tab renderer that ensures PromptForge is started and embeds its URL in an iframe. | [[doc/index/promptforge-ui]] |

## Section 21 — `web/`

| File | What it is for | Context |
|---|---|---|
| `web/app-init.js` | It defines UI initialization functions for queue summaries, run buttons, and preset selects with error handling. | [[doc/index/promptforge-web]] |
| `web/app-init.test.js` | A Node test file verifying that initApp handles never-resolving, later-resolving, and rejecting presets with retry. | [[doc/index/promptforge-web]] |
| `web/app.js` | The file defines a JavaScript SPA with DOM helpers, sampler logic, boot function, and utility functions. | [[doc/index/promptforge-web]] |
| `web/assign-model.js` | Pure helpers for a lightbox assign panel: grouping entries, role options, result descriptions, and API exports. | [[doc/index/promptforge-web]] |
| `web/assign.js` | A JavaScript module defining lightbox assign panel helpers including preselection, badge labels, DOM builders, and API posting functions. | [[doc/index/promptforge-web]] |
| `web/queue.js` | It defines pure functions for queue estimates, run outcomes, requester grouping, and header text formatting. | [[doc/index/promptforge-web]] |
| `web/queue.test.js` | Tests for refused reasons, stale reasons, and started-toast gating in queue.js. | [[doc/index/promptforge-web]] |
| `web/editor.js` | A JavaScript skeleton editor defining a 15-joint 3D rig with FABRIK IK and COCO-18 mapping. | [[doc/index/promptforge-web]] |
| `web/handoff.js` | A self-contained module exposing validation, spec construction, description, and handoff ID extraction helpers. | [[doc/index/promptforge-web]] |
| `web/index.html` | An HTML page with UI controls for characters, themes, settings, styles, poses, models, LoRAs, and advanced generation parameters. | [[doc/index/promptforge-web]] |
| `web/library.js` | It exports parseTags, filterItems, sortNewest, savedSet, and tagCounts helpers for a library view. | [[doc/index/promptforge-web]] |
| `web/licences.js` | Defines model licence badge functions and constants for commercial use verdicts. | [[doc/index/promptforge-web]] |
| `web/model-defaults.js` | It defines sampler defaults for SDXL and Krea 2 models and provides functions to swap between them. | [[doc/index/promptforge-web]] |
| `web/models.js` | Pure functions for LoRA selection, model import planning, progress text, Civitai session status, and API key warnings. | [[doc/index/promptforge-web]] |
| `web/recipe.js` | Pure functions that extract image metadata into summary rows and a spec object for the lightbox recipe section. | [[doc/index/promptforge-web]] |
| `web/style.css` | CSS defining dark theme variables, layout, form controls, cards, grids, tag editor, preview, and canvas editor styles. | [[doc/index/promptforge-web]] |
| `web/tile-dedupe.js` | It exports a freshFiles function that filters files not in a shown set. | [[doc/index/promptforge-web]] |
