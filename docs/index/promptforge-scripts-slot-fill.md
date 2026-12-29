# promptforge: scripts/slot_fill/

<!-- wiki-index:start -->
Back to the [[doc/index/promptforge|repo map]].

## files

- `scripts/slot_fill/README.md` -- A breadth-first batch engine that fills image slots for library forges using PromptForge across ten rounds.
- `scripts/slot_fill/__init__.py` -- A docstring describing a slot-fill engine that fills image slots breadth first through PromptForge.
- `scripts/slot_fill/__main__.py` -- Defines a main entry point that calls the cli module's main function and exits with its return code.
- `scripts/slot_fill/adapter.py` -- Defines an Adapter base class with methods for entries, roles, counts, target, build_spec, and link.
- `scripts/slot_fill/banks.py` -- It defines a Banks class and load function to read JSON variation banks and validate them.
- `scripts/slot_fill/cli.py` -- Defines CLI subcommands run, status, and report for a slot-filling pipeline with breadth-first filling and disk usage reporting.
- `scripts/slot_fill/engine.py` -- It defines a breadth-first run loop that generates images for entries and roles, with state tracking and failure handling.
- `scripts/slot_fill/errors.py` -- Defines SlotFillError, a RuntimeError subclass for slot-fill engine failures.
- `scripts/slot_fill/headroom.py` -- It defines headroom profiles with thresholds and functions to check system load against them.
- `scripts/slot_fill/pf_client.py` -- A PromptForge client that generates one picture and manages GPU sessions using only the standard library.
- `scripts/slot_fill/report.py` -- It is a Python script that reads a JSONL manifest and gallery images to write a Markdown summary and JPEG contact sheets.
<!-- wiki-index:end -->
