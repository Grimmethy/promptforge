# promptforge: tests/

<!-- wiki-index:start -->
Back to the [[doc/index/promptforge|repo map]].

## test

- `tests/test_app_js_comfy_start.py` -- A Python unittest file verifying that web/app.js contains references to a start failure reason, log tail, and pipeline GPU guard.
- `tests/test_batch_comfy_down.py` -- Tests POST /api/jobs/run behavior when ComfyUI is down, patched, and already up.
- `tests/test_cf_cache.py` -- Tests for the mtime-based index cache in server/core/cf_characters.py.
- `tests/test_cf_characters_parse_error.py` -- Unit tests verifying that cf_characters logs warnings for malformed frontmatter while preserving base keywords.
- `tests/test_comfy_proc_start.py` -- It contains Python unit tests for ComfyUI start bookkeeping including started-at tracking and failure handling.
- `tests/test_evict_ollama.py` -- A Python test file that verifies the evict_ollama_models function sends concurrent unload requests to Ollama.
- `tests/test_foreign_lease.py` -- Tests that PromptForge refuses fresh foreign GPU leases, takes over stale ones, and parses ISO timestamps.
- `tests/test_gpu_claim.py` -- Tests for GPU claim logic including eviction, lease management, host RAM checks, and ComfyUI readiness.
- `tests/test_gpu_client.py` -- A Python test file that tests a GPU client against a fake HTTP broker.
- `tests/test_gpu_session.py` -- It contains Python unit tests for the Forge GPU session module.
- `tests/test_gpu_wiring.py` -- The file contains Python unit tests for GPU session selection logic in comfy.py and GPU API routes.
- `tests/test_krea2_defaults.py` -- Tests verify Krea 2 sampler defaults and SDXL unaffected behavior in resolve_job.
- `tests/test_krea2_loras.py` -- A Python unittest file testing Krea 2 LoRA validation, trigger prefixing, and prompt building functions.
- `tests/test_lease_endpoints.py` -- A Python unittest file testing Forge lease endpoint scoping behavior with Ollama URLs.
- `tests/test_link_targets_api.py` -- Stub-server tests for link_targets.assign failure paths using stdlib only.
- `tests/test_protocol_pointer.py` -- A Python unittest file verifying that a markdown document points to a broker repository and names specific client variables.
- `tests/test_repair.py` -- It defines six unittest test methods for the repair module's work_size, prepare, finish, and build_repair_graph functions.
- `tests/test_runner_models_failure.py` -- The file contains Python tests verifying that runner.py logs pf.models() failures, returns 1, and handles gpu_release() errors.
- `tests/test_steps_bound.py` -- Tests check_steps, resolve_job, and routes for the steps parameter bounded to 1..60.
- `tests/test_styles.py` -- A Python unittest file that loads data/styles.yaml and asserts the flat vector sticker entry contains no negation words.
<!-- wiki-index:end -->
