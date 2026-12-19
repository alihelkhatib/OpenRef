# Prototype Roadmap

**Document ID:** OR-PGM-004  
**Revision:** 0.3
**Status:** Active
**Owner:** OpenRef product owner

## Accelerated Execution Overlay

The phases below remain evidence maturity levels, but they are no longer
required to execute strictly serially. Under
[OR-PGM-005](accelerated-production-plan.md), reversible Prototype 1 design,
wearable mockups, firmware integration, manufacturing-fixture work, and
compliance planning may begin while residual Prototype 0 evidence is collected.
Promotion claims still require the exit evidence for the claimed phase.

The active delivery target is ten production-intent wearable units for a
controlled field pilot. Commercial release additionally requires engineering
validation, production validation, applicable authorization, and a passing
release manifest.

The current execution point is Prototype 1 Rev A EVT. Build and promotion gates
are controlled by the [Prototype 1 EVT Plan](../testing/prototype1-evt-plan.md),
not by calendar dates alone.

## Prototype 0 — Network Feasibility

Purpose:

- retire radio, topology, codec, latency, and power uncertainty.

Hardware:

- development boards;
- laboratory audio interfaces;
- external measurement equipment.

Exit:

- six-node proof;
- coordinator recovery;
- measured airtime;
- measured current;
- candidate band down-selection.

## Prototype 1 — Electrical Architecture

Purpose:

- validate custom electronics and subsystem integration.

Includes:

- processor;
- radio;
- audio front end;
- power regulation;
- battery interface;
- controls;
- debug and production-test access.

Exit:

- stable custom board;
- audio quality;
- power profile;
- update and recovery;
- basic EMC pre-scan readiness.

Rev A implementation sequence:

1. release the reviewed fabrication, assembly, firmware, and fixture baseline;
2. assemble and serialize at least ten units;
3. promote units individually through current-limited power, debug, audio, RF,
   safety, and recovery bring-up;
4. run the six-unit integrated campaign;
5. package passing electronics in representative wearable assemblies; and
6. disposition every failure before controlled field use.

## Prototype 2 — Wearable Integration

Purpose:

- validate body-worn operation.

Includes:

- representative enclosure;
- antenna placement;
- battery latch;
- headset connector;
- sealing strategy;
- mounting system.

Exit:

- field range;
- motion stability;
- wet-hand controls;
- preliminary drop and rain performance;
- eight-hour endurance demonstration.

## Prototype 3 — Referee Field Trial

Purpose:

- collect officiating usability and reliability evidence.

Trial controls:

- noncritical matches or controlled scrimmages;
- backup commercial communication available;
- documented consent and issue logging;
- no unsupported release claims.

Exit:

- crew setup usability;
- speech intelligibility;
- comfort;
- fault frequency;
- prioritized corrective actions.

## Engineering Validation Build

Purpose:

- validate design intent against controlled requirements.

Includes:

- near-production materials;
- production-representative assembly;
- formal verification procedures;
- regulatory pre-compliance.

## Production Validation Build

Purpose:

- validate manufacturing, provisioning, acceptance testing, packaging, and service workflow.

## Revision History

| Revision | Date | Change |
|---|---|---|
| 0.1 | 2026-07-29 | Established the sequential prototype maturity model. |
| 0.2 | 2026-09-14 | Added the accelerated parallel-execution overlay and controlled-pilot target. |
| 0.3 | 2026-12-19 | Marked Prototype 1 Rev A EVT as the active execution point and linked its gated build/test sequence. |
