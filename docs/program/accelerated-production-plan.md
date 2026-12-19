# Accelerated Production Plan

**Document ID:** OR-PGM-005
**Revision:** 1.1
**Status:** Active baseline
**Owner:** OpenRef product owner
**Effective date:** 2026-09-14

## Objective

Move OpenRef from development-board feasibility to a controlled field pilot as
quickly as credible physical evidence allows. The first delivery target is ten
production-intent wearable units for controlled referee trials. Commercial
release is a later gate and is not implied by completion of the pilot units.

## Operating Decision

Prototype 0 evidence closure and Prototype 1 design shall proceed in parallel.
An open Prototype 0 item does not automatically stop reversible schematic,
layout, fixture, enclosure, or firmware work when all of the following are true:

1. the open assumption is named and bounded;
2. the design preserves a practical correction path;
3. the resulting respin or rework risk is recorded;
4. the work is not represented as gate-closing evidence; and
5. the item is closed before the affected product is promoted beyond the
   applicable verification gate.

The program accepts a likely early PCB respin in exchange for learning from
integrated hardware sooner. Measurements remain authoritative over simulation,
host tests, estimates, and schedule pressure.

For Rev A scheduling, PW-05 is treated as successful by product-owner
assumption. That assumption authorizes implementation of the coupon topology
but does not count as verification evidence. Safety-critical ship-path tests
repeat on the integrated board before any wearable or field-test promotion.

## Frozen Prototype 1 Baseline

Unless a new reviewed decision supersedes this section, Prototype 1 uses:

- six simultaneous full-duplex users;
- the FG23 as radio and network processor;
- the STM32H563 as the provisional audio-processor baseline;
- the existing 8 MHz, mode-0, 98-byte FG23/audio-processor link contract;
- an analog headset boundary with enforced acoustic-output limiting;
- a user-replaceable protected single-cell battery and external charging;
- no dependency on phones, internet, cloud service, cellular service, or venue
  infrastructure; and
- the United States as the Version 1 market.

The STM32H563 baseline is authorized by the paced LC3/mixer/SAI/SPI bench result
and fault-injection evidence. It is not a production component qualification.
Power, lifecycle, sourcing, analog audio, thermal, EMC, and final-board evidence
can still force a reviewed processor change.

## Schedule Baseline

Dates are aggressive planning targets measured from 2026-09-14. Evidence gates,
not dates, authorize promotion.

| Phase | Target | Planned window | Exit condition |
|---|---|---|---|
| A — architecture freeze | Close or explicitly disposition design inputs | Through 2026-09-21 | Electrical and mechanical baselines are sufficient to release a rev-A design for review. |
| B — Prototype 1 design/build | Design and fabricate custom electronics while firmware, enclosure, fixtures, and test plans advance | 2026-09-22 through 2026-10-26 | Rev-A assemblies are available for bring-up; all known assumptions and rework provisions are recorded. |
| C — integrated wearable | Bring up, measure, correct, and start rev B | 2026-10-27 through 2026-12-07 | Six-node operation, real audio, power, thermal, RF, safety, update/recovery, and basic wearable evidence are captured. |
| D — controlled pilot | Build 10–30 rev-B units and run controlled referee trials | By 2027-03-14 | Pilot acceptance criteria pass and field issues have owned dispositions. |
| E — production qualification | Complete final verification, authorization, manufacturing validation, and release controls | By 2027-09-14 | The product release manifest and every required production record pass without waiver. |

The dated windows above are historical planning targets. As of 2026-12-19,
evidence maturity—not the missed calendar dates—controls execution. The active
work package is the [Prototype 1 EVT Plan](../testing/prototype1-evt-plan.md).

These targets assume parallel electrical/layout, embedded, mechanical, and
test/compliance capacity. Resource shortfalls shall change forecast dates, not
silently narrow verification.

## Parallel Workstreams

| Workstream | Immediate deliverable | Pilot deliverable |
|---|---|---|
| Electrical and PCB | Rev-A schematic, layout, design review, BOM risk review, and fabrication package | Stable rev-B electronics with measured margins and production-test access |
| Embedded firmware | Real FG23 scheduler integration, H563 audio path, target safety backends, reproducible builds, and CI | Signed/recoverable firmware, diagnostics, provisioning, and release provenance |
| Mechanical and interaction | Wearable envelope, mounting, connector/control placement, antenna/battery constraints, and rapid mockups | Representative enclosure, sealing approach, wet/glove controls, and comfort evidence |
| Audio and power | Selected COTS evaluation parts, load budget, safe-output plan, and measurement fixtures | Real microphone/headset quality, calibrated ceiling, thermal behavior, and eight-hour endurance |
| RF, verification, and compliance | Complete Prototype 0 timing/current/attenuation captures and book pre-compliance support | Body-worn range, EMC/RF pre-scan, authorization plan, and complete reviewed evidence |
| Manufacturing and service | Fixture architecture, identity/provisioning flow, and supplier review | Repeatable acceptance test, traceable unit records, packaging, service, and quarantine flow |

## Seven-Day Action Queue

1. Preserve the current H563/FG23 result, source, build provenance, and raw
   evidence in recoverable storage; merge reviewed source and conclusions.
2. Restore a green host baseline, including the three FG23 installer contract
   tests, and run it continuously in CI.
3. Assign an owner and disposition to every open Prototype 1 readiness input.
4. Select orderable evaluation parts for the battery, analog audio path,
   headset connector, protection, regulation, and external charger.
5. Freeze a provisional wearable envelope, mounting orientation, battery
   location, connector location, and control layout using physical mockups.
6. Start the rev-A schematic and PCB floorplan with explicit rework provisions.
7. Run the remaining Prototype 0 external timing, current, attenuation, and
   final-payload tests in parallel with design.
8. Establish a weekly gate review using this plan, the Prototype 1 readiness
   checklist, and the product release manifest as the authoritative rollups.

## Waiver Boundary

A documented prototype disposition may allow work to start before an input is
closed. It may not convert missing evidence into a pass. The following may not
be waived for commercial release:

- battery and charging safety;
- acoustic output limits and fault muting;
- authenticated boot, update recovery, and production debug policy;
- six-node RF performance in representative body-worn configurations;
- applicable U.S. radio and product authorization;
- environmental and foreseeable-use safety evidence;
- manufacturing acceptance, identity, traceability, and quarantine controls;
- complete independent review of release evidence; or
- a passing product release manifest bound to the released hardware and
  firmware revisions.

Controlled field trials require backup commercial communication, informed
participants, issue logging, defined stop conditions, and no unsupported
commercial or compliance claims.

## Governance

- This document is the active schedule and prioritization baseline.
- `program-status.md` records current facts; this document records the intended
  execution path.
- Architecture or product changes that alter the frozen baseline require a
  decision-log entry and, when technical architecture changes, an ADR update.
- Weekly review shall record gate state, evidence added, blockers, owner, next
  action, and forecast impact.
- Missing owners, missing evidence, and uncommitted milestone work are program
  risks and shall remain visible.

## Revision History

| Revision | Date | Change | Approved by |
|---|---|---|---|
| 1.0 | 2026-09-14 | Established accelerated parallel execution, Prototype 1 baseline, pilot target, schedule, and non-waivable release gates. | Product owner |
| 1.1 | 2026-12-19 | Activated Rev A EVT execution and recorded the PW-05 planning assumption while retaining integrated verification gates. | Product owner direction |
