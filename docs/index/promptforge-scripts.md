# promptforge: scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/promptforge|repo map]].

## files

- `scripts/civitai_fetch.py` -- A Python script that uses Playwright and site_sessions to check Civitai login status or download a file via a signed-in browser session.
- `scripts/clean_images.py` -- A Python script that removes embedded metadata from images and videos, logging removals to a JSONL file.
- `scripts/shard_gallery.py` -- Moves PNG and JSON files from a gallery folder into YYYY-MM subfolders by mtime and warms thumbnails.
- `scripts/split_nsfw.py` -- A Python script that moves explicit content from tracked YAML files into a gitignored NSFW overlay directory.
<!-- wiki-index:end -->
