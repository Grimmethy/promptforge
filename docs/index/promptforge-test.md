# promptforge: test/

<!-- wiki-index:start -->
Back to the [[doc/index/promptforge|repo map]].

## test

- `test/test_assign_model.py` -- Python unittest file that runs node to test pure helpers in web/assign-model.js.
- `test/test_cf_characters.py` -- A Python unittest module testing the cf_characters module's character listing, retrieval, shadowing, and legacy name resolution.
- `test/test_civitai_fetch.py` -- Tests civitai_fetch fetch and status functions using fake sessions, contexts, pages, and download objects.
- `test/test_civitai_session.py` -- The file contains Python unit tests for a civitai session module with fake runners and Popen mocks.
- `test/test_clean.py` -- It contains Python unit tests for an image metadata stripping function.
- `test/test_conditions.py` -- It is a Python unittest file that tests condition levels from a CharacterForge ladder.
- `test/test_data_load_themes.py` -- It contains four unittest test methods verifying the shallow-merge contract of data.load_themes().
- `test/test_gallery_chars.py` -- The file contains Python unit tests for gallery character resolution and gallery route filters using a temporary gallery directory.
- `test/test_gallery_delete_count.py` -- A Python unittest file verifying that web/app.js uses dropTiles to lower gallery counters exactly once.
- `test/test_gallery_events.py` -- It contains Python unit tests for an events module and API routes.
- `test/test_gallery_preview_shape.py` -- A Python unittest file verifying CSS rules for gallery tile aspect ratios, cropping prevention, and responsive layout.
- `test/test_gallery_sweep.py` -- A Python test file containing unittest cases for gallery reference scanning and sweep functionality.
- `test/test_gpu_acquire_wait.py` -- Tests GPU acquire wait behavior including timeout budget, slow success, and error reason propagation.
- `test/test_handoff.py` -- It is a Python unittest file testing handoff creation, retrieval, expiration, slot spec building, and input validation.
- `test/test_imgmeta.py` -- It tests image metadata extraction from PNG, WebP, and A1111 text formats.
- `test/test_importer_connect.py` -- Tests for IPv4-first socket connection and metadata deadline enforcement in the model importer.
- `test/test_job_destinations.py` -- Tests for copy-dir and CharacterForge destination delivery with mocked posts and temp folders.
- `test/test_job_plan.py` -- Tests for job ordering and time estimation functions in the render job runner.
- `test/test_job_run_routes.py` -- A Python unit test file for Flask job run API routes with mocked spawner and signal sender.
- `test/test_job_runner.py` -- The file contains Python unit tests for a render job runner with fake clock, fake PromptForge, and temporary directories.
- `test/test_job_window_run.py` -- It contains Python unit tests for a window run supervisor using fake dashboard, runner, clock, and temp folders.
- `test/test_jobs.py` -- It contains Python unittest test cases for job normalization, licence checking, and an atomic file store.
- `test/test_jobs_cli.py` -- It contains Python unit tests for a jobs CLI covering add, status, show, hold, release, remove, run, and estimate commands.
- `test/test_jobs_routes.py` -- Tests for Flask HTTP routes handling job creation, validation, loopback checks, listing, retrieval, and summary counts.
- `test/test_krea2.py` -- It contains Python unit tests for a Krea 2 Turbo image generation engine.
- `test/test_krea2_img2img.py` -- It is a Python unittest file testing Krea 2 image-to-image and inpaint graph building and image preparation.
- `test/test_library.py` -- A Python test file for a library module that saves, lists, updates, and removes items with trash functionality.
- `test/test_licenses.py` -- The file contains Python unit tests for a model license registry, lookup rules, sidecar snapshots, API presets, and gallery filters.
- `test/test_link_assign.py` -- A Python test file defining a stub HTTP server and unittest cases for gallery image assignment to link target entries.
- `test/test_lora_stack.py` -- It contains Python unit tests for the LoRA registry, validation, and trigger logic.
- `test/test_mobile_layout.py` -- It contains Python unittest cases verifying CSS and HTML for a mobile layout.
- `test/test_model_defaults.py` -- Tests that model-defaults.js returns Krea and SDXL defaults matching the server.
- `test/test_model_importer.py` -- The file contains Python unit tests for a model importer module that parses links, builds plans, and downloads files.
- `test/test_models_routes.py` -- It contains Python unit tests for model import API routes using fakes and temp folders.
- `test/test_models_session_routes.py` -- Tests for session-based model import and session status API routes.
- `test/test_nsfw_per_character.py` -- Tests that per-character NSFW flags do not propagate between characters and that clean characters remain unflagged.
- `test/test_queue_ui.py` -- It contains Python unit tests for JavaScript queue formatting, grouping, and wiring helpers.
- `test/test_regenerate_from_gallery.py` -- Unit tests for the /api/regenerate endpoint's from_gallery parameter, covering path validation, upload precedence, and defaults.
- `test/test_secondbrain_body_to_base.py` -- Tests that _body_to_base extracts keyword sections from markdown text correctly.
- `test/test_slot_fill_banks.py` -- It contains Python unit tests for slot-fill variation banks, including role validation, rotation logic, and target configuration.
- `test/test_slot_fill_cf_adapter.py` -- It defines a fake HTTP server and unit tests for the CharacterForge slot-fill adapter.
- `test/test_slot_fill_cli.py` -- It contains Python unit tests for slot-fill CLI argument parsing, run sequences, GPU handling, and forge mode.
- `test/test_slot_fill_engine.py` -- A Python test file defining fake adapters and clients to unit test a slot-fill engine's run loop.
- `test/test_slot_fill_report.py` -- A Python unittest file testing the slot-fill report generation with assertions on summary text and file outputs.
- `test/test_tile_dedupe.py` -- Tests for a tile deduplication helper and its wiring in app.js and index.html.
- `test/test_tones.py` -- Unit tests for tone loading, assembly, and UI integration in a prompt generation system.
- `test/test_verbatim_prompt.py` -- It defines unit tests for verbatim prompt mode in a Python test file.

## other

- `test/__init__.py` -- an empty file
- `test/handoff.test.js` -- Tests for handoff.js helpers and app.js hand-off behavior including boot ordering.
- `test/library.test.js` -- Tests for library.js helpers and verifies index.html, app.js, and style.css contain expected Library view code.
- `test/lightbox.test.js` -- A Node.js test file verifying lightbox HTML structure, close behavior, keyboard handling, and CSS styling.
- `test/models.test.js` -- It contains Node.js tests for pure functions in web/models.js including LoRA filtering, sizing, and progress text formatting.
- `test/promptforge_layout.test.js` -- A Node test file that reads app.js and style.css to assert static CSS and JS content for a PromptForge layout fix.
- `test/recipe.test.js` -- It tests summary, spec, and loraLine functions with various recipe inputs and assertions.
- `test/sweep-box.test.js` -- Four Node tests verifying the sweep box HTML structure, JavaScript event handling, button logic, and API route usage.
<!-- wiki-index:end -->
