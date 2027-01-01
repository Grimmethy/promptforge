# promptforge: scripts/jobs/

<!-- wiki-index:start -->
Back to the [[doc/index/promptforge|repo map]].

## test

- `scripts/jobs/test_run_log.py` -- Tests for swap_kind, window_run supervision, and unwritable run log event reporting.
- `scripts/jobs/test_runner_models.py` -- Unit tests for a job runner's model listing and failure handling via mocked pf and queue store.
- `scripts/jobs/test_runner_timing_log.py` -- Tests that timing write failures are logged without aborting the job and that successful writes produce no error messages.

## other

- `scripts/jobs/__init__.py` -- It describes a command line for the render job queue supporting add, status, show, hold, release, and remove operations.
- `scripts/jobs/__main__.py` -- It imports main from cli and exits with its return value when run as a script.
- `scripts/jobs/cli.py` -- A Python CLI for managing render jobs with commands for adding, listing, running, estimating, and controlling windows.
- `scripts/jobs/destinations.py` -- It defines a function that delivers images to none, a copy directory, or CharacterForge.
- `scripts/jobs/runner.py` -- The file contains Python code for a render job runner that processes queued jobs through PromptForge with retry logic and exit codes.
- `scripts/jobs/window_run.py` -- A Python script that runs a single render window by taking Forge mode, executing a job, and leaving Forge mode.
<!-- wiki-index:end -->
