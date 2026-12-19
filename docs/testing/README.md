# OpenRef Testing

This directory contains verification strategy, test plans, test case templates,
and early Prototype 0 evidence.

## Key Documents

| Document | Purpose |
|---|---|
| [verification-strategy.md](verification-strategy.md) | Overall verification approach. |
| [architecture-verification-matrix.md](architecture-verification-matrix.md) | Links architecture subjects to requirements and methods. |
| [architecture-verification-evidence.md](architecture-verification-evidence.md) | Defines hash-bound evidence accepted by the MVP readiness audit. |
| [prototype-0-test-plan.md](prototype-0-test-plan.md) | Six-node network feasibility test plan. |
| [prototype-0-entry-tests.md](prototype-0-entry-tests.md) | Board-level tests before full protocol implementation. |
| [prototype-0-simulator-screening.md](prototype-0-simulator-screening.md) | Simulator sweep method and initial screening result. |
| [prototype1-evt-plan.md](prototype1-evt-plan.md) | Rev A build, bring-up, integrated verification, and controlled-field-test entry gates. |
| [test-case-template.md](test-case-template.md) | Template for controlled test procedures. |
| [prototype1-unit-record-template.json](prototype1-unit-record-template.json) | Per-assembly provenance, bring-up, disposition, and test-allocation record. |
| [prototype1-design-release-template.json](prototype1-design-release-template.json) | Fail-closed Rev A fabrication-release checklist record. |

Prototype 1 records are controlled by `tools/prototype1_evt.py`. The tool
initializes serialized unit records, validates evidence, enforces sequential
promotion, quarantines suspect units, resets affected gates after rework, and
audits the design-release checklist. Planning assumptions, simulations, and an
edited status string cannot promote a physical unit.
