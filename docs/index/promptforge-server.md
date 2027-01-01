# promptforge: server/

<!-- wiki-index:start -->
Back to the [[doc/index/promptforge|repo map]].

## presets

- `server/presets-cache.js` -- It exports a createPresetsCache function that caches values by file signature.
- `server/presets-cache.test.js` -- Tests for presets-cache.js covering cache hits, rebuilds on change, concurrent cold calls, and failure recovery.

## other

- `server/app.py` -- A Flask backend that serves static files and proxies GPU requests to a ComfyUI instance.
- `server/test_resolve_job_secondbrain.py` -- It is a Python test file containing eight unit tests for the resolve_job function with mocked secondbrain and assemble modules.
<!-- wiki-index:end -->
