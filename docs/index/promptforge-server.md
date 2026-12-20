# promptforge: server/

<!-- wiki-index:start -->
Back to the [[doc/index/promptforge|repo map]].

## presets

- `server/presets-cache.js` -- It exports a createPresetsCache function that caches values by file signature.
- `server/presets-cache.test.js` -- Tests for presets-cache.js covering cache hits, rebuilds on change, concurrent cold calls, and failure recovery.

## other

- `server/app.py` -- It is a Python Flask backend file containing server code, imports, and route definitions.
<!-- wiki-index:end -->
