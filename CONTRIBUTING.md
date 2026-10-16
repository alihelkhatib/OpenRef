# Working on OpenRef

Start with `README.MD`, `docs/program/program-status.md`, and the relevant
subsystem README. Product requirements live in `docs/requirements/`; interfaces
live in `docs/interfaces/`. Preserve measured results and distinguish them from
assumptions or simulated results when changing a design.

## Python setup

From the repository root, using Python 3.11 or newer:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e "simulator[dev]"
.\.venv\Scripts\python.exe -m pytest -q
```

On Linux/macOS use `.venv/bin/python` instead. The root pytest configuration
includes simulator and engineering-tool tests. Individual test files can also
be run directly; they should never depend on another test modifying imports.

If Windows denies access to an old pytest temporary directory, set `TEMP` and
`TMP` to a new directory under `artifacts/local/` for that shell session. Do not
change machine-wide permissions to run the tests.

## Testing without boards

The Python simulator substitutes scheduled radio nodes and a shared channel.
It supports absent/returning nodes, coordinator failure, interference bursts,
clock drift, collisions, and bounded queues. Run its regression suite with:

```powershell
.\.venv\Scripts\python.exe -m pytest simulator/tests -q
```

Run a scenario with durable trace output:

```powershell
.\.venv\Scripts\python.exe -m openref_sim.cli simulator/scenarios/coordinator_failure.yaml --trace artifacts/local/coordinator/trace.csv --summary artifacts/local/coordinator/summary.json
```

Portable C tests execute the actual firmware logic with host substitutes for
hardware callbacks. Install a Zig toolchain, then run:

```powershell
.\.venv\Scripts\python.exe tools/run_firmware_native_tests.py --zig C:/path/to/zig.exe --output-dir artifacts/local/native-tests
```

These tests do not measure RF range, board power, analog audio quality, flash
brownout behavior, or target interrupt/DMA timing. Keep those gates open until
physical measurements exist. Do not turn simulated output into bench evidence.

## Changes and evidence

Keep responsibilities small, name units explicitly, and document state-machine
invariants. Add regression tests for behavior changes. Avoid refactoring
unrelated board integrations in the same change. Run affected tests first,
then the complete host suite. Keep failures visible until their underlying
behavior is addressed.

Raw captures and generated binaries belong in ignored `artifacts/local/`.
See `docs/program/repository-workflow.md` for archival and reviewed conclusions.
GitHub retains pushed commits, but ignored captures and unpushed local work
need a separate backup. A fresh clone cannot recover those files.
