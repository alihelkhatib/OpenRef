# Host maintenance review — 2026-09-09

## Baseline and recovery

Recovered from GitHub main at `4b35140900eb6b62d9190f42b67bdb361117a10a`.
The clone contains 28 commits and passes `git fsck --full`. This recovers
pushed source and history, not ignored captures or unpushed local work.

## Improvements under verification

- CSV checkout line endings are controlled for byte-reproducible pin exports.
- Root pytest imports no longer depend on test collection order.
- Scenario validation rejects invalid timing, clock, probability, and node
  assumptions while allowing overloaded schedules for failure experiments.
- Radio simulations exercise absent/returning nodes and total interference
  followed by recovery, with repeatable event traces.
- The native runner registers all 73 C test files, rather than the original
  52, and reports every compile/execution failure with a nonzero exit code.
- Device lifecycle and persistent storage share record validation.
- Persisted volume restoration is restricted to muted startup and bounded by
  the active ceiling; restoring a preference cannot unmute playback.

## Verification

Environment: Windows, Python 3.13.1, Zig 0.16.0. Dependencies are isolated in
the ignored `.venv/` directory. Native compilation uses C17 with `-Wall
-Wextra -Werror`. Run commands are documented in `CONTRIBUTING.md`.

The expanded native run currently has 71 passes and two compile failures:
`radio_session_fg23` and `secure_startup_fg23`. Both expose missing
`openref_network_fg23_configure_security` and
`openref_network_fg23_clear_security` interfaces. These are integration work,
not evidence of failing physical hardware. No success stubs were substituted.

The Python suite still exposes three pre-existing installer contract failures:
persistent boot state, device records, and the hardware-watchdog interface.
The installer and application must be reconciled together; adding unused
switches would not implement these behaviors.

Local detailed output is in `artifacts/local/native-tests/run.log` and
`artifacts/local/python-tests.log`. These logs are disposable local evidence;
the committed tests and commands reproduce the checks.

## Remaining work

Complete the FG23 security and installer integration, strengthen executable
installer tests, and continue reviewing simulation fault semantics and board
interface coverage. Host substitutes do not qualify RF range, analog audio,
power consumption, physical flash interruption, or target timing. Those
hardware gates remain open. The broader maintenance goal is not complete.
