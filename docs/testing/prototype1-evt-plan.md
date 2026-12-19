# Prototype 1 Rev A Engineering Validation Build and Test Plan

**Document ID:** OR-TST-011  
**Revision:** 0.1  
**Status:** Active plan  
**Owner:** OpenRef engineering  
**Applies to:** Prototype 1 Rev A production-intent wearable electronics and
representative mechanical assembly

## Purpose

This plan moves OpenRef from qualified development-board subsystems to the
first integrated wearable version that can be tested as a product. It controls
design release, assembly, bring-up, six-unit integration, representative
wearable testing, and entry to a controlled referee trial.

Passing this plan establishes an engineering prototype; it does not authorize
sale, make a regulatory claim, or satisfy the product release manifest.

## Controlled Planning Assumption

At product-owner direction, PW-05 is assumed completely successful for Rev A
planning. The pack-side hardware ship-path topology may therefore be released
into the integrated design without waiting for coupon results.

The assumption is not evidence. Do not populate the coupon result sheet from
this direction or cite it as a measured pass. Repeat the safety-relevant PW-05
cases on the integrated Rev A board in Phase 2. Actual archived coupon evidence,
when available, supersedes the assumption.

## Build Quantity and Allocation

Build at least ten serialized assemblies from one controlled fabrication and
assembly baseline. Assign final roles only after bring-up:

| Allocation | Quantity | Purpose |
|---|---:|---|
| Integrated network set | 6 | Simultaneous secured voice, recovery, range, and body-worn trials |
| Power and fault article | 1 | Brownout, reverse-input, ship-current, forced-off, and power-cut injection |
| Audio and acoustic article | 1 | Analog margin, fault injection, calibrated output, and headset variation |
| Mechanical/environmental article | 1 | Drop, retention, rain/sweat, cable strain, and controls |
| Rework/reference spare | 1 | Golden comparison, rework validation, or replacement for a documented assembly defect |

An article may change roles only through a recorded disposition. Destructive or
overstress testing shall not be performed on the golden reference or silently
returned to the six-unit set.

## Configuration Control

Before fabrication release, record and review:

- hardware revision, schematic and PCB source commit, ERC/DRC reports, stackup,
  fabrication outputs, assembly drawing, centroid, and BOM revision;
- every approved substitution and the design authority accepting it;
- radio, audio/system, and bootloader source commits, toolchain versions,
  build commands, configuration, and SHA-256 image digests;
- enclosure/mockup revision, battery/pack model, headset models, antenna
  configuration, and fixture revisions; and
- open assumptions, rework provisions, known deviations, and stop conditions.

Each assembly gets a durable unit record based on
`prototype1-unit-record-template.json`. Raw logs, photographs, captures, and
instrument exports follow the
[repository evidence workflow](../program/repository-workflow.md).

Initialize a received unit with the controlled CLI rather than copying and
editing the template:

```powershell
python tools/prototype1_evt.py init-unit `
  --serial OR-P1A-EVT-001 --pcb-lot PCB-LOT --assembly-lot ASM-LOT `
  --source-commit COMMIT --fabrication-sha256 SHA256 --bom-revision REV `
  --output artifacts/local/prototype1/units/OR-P1A-EVT-001.json
python tools/prototype1_evt.py validate-unit `
  artifacts/local/prototype1/units/OR-P1A-EVT-001.json `
  --artifact-root artifacts/local/prototype1/evidence
```

Populate reviewed evidence and its gate reference, then use `promote-unit`
with `--artifact-root` to hash-check the files and advance exactly one state.
Use `quarantine-unit` immediately for unexplained
outliers; `release-quarantine` records the disposition and resets every gate
after the selected regression point. Fabrication release uses
`prototype1-design-release-template.json` and `audit-design-release`.

A gate-closing evidence entry has this controlled shape:

```json
{
  "id": "EVT001-PWR-001",
  "evidence_class": "physical_measurement",
  "artifact_file": "OR-P1A-EVT-001/power-summary.json",
  "sha256": "<lowercase SHA-256>",
  "executed_utc": "2026-12-19T12:00:00Z",
  "result": "PASS",
  "reviewed_by": "<reviewer>"
}
```

Allowed unit evidence classes are `inspection`, `physical_measurement`, and
`target_hardware_test`. `planning_assumption`, simulated, and host-only results
are intentionally rejected. Add the entry ID to the applicable
`gate_evidence` list and mark that gate `PASS`; the CLI still refuses promotion
if prerequisites, file hashes, or sequence are invalid.

## Promotion Rules

1. A unit advances only when every mandatory check for its current phase passes
   or has a signed, test-bounded prototype deviation.
2. Battery/charging safety, acoustic limiting, uncontrolled RF emission,
   exposed conductors, overheating, and failure to mute are not waivable for
   body-worn or field use.
3. Rework resets every affected check. Record the original failure, rework,
   inspection, and retest; never replace the failed record.
4. Host tests, simulations, and planning assumptions cannot close physical
   checks.
5. Any test that may expose a person begins on instruments, dummy loads, or an
   acoustic coupler and advances to wear only after the applicable limit passes.

## Phase 0 — Release to Fabrication

### Entry

- Rev A architecture and interfaces are reviewed;
- all high-risk inputs have an owner and disposition;
- PW-05 is recorded as the planning assumption above; and
- candidate BOM items have orderability and lifecycle review.

### Required checks

- schematic ERC and PCB DRC have no unexplained errors;
- connectivity and pin-allocation validators pass;
- antenna keepout, RF feed, switch-mode loops, analog partitioning, return
  paths, creepage/clearance, test access, and programming access are reviewed;
- assembly outputs are internally consistent and fabrication hashes are kept;
- power-up can be current-limited by domain and unsafe outputs default off;
- rework access exists for clock, reset, boot, radio link, audio clocks/data,
  ship control, regulators, and safety gates; and
- firmware builds and host regression tests pass from a clean checkout.

### Exit record

A signed design-release checklist identifies the exact source commit, generated
package hashes, known deviations, approved substitutions, and reviewers.

## Phase 1 — Receipt, Inspection, and Unpowered Tests

For every unit:

1. assign the permanent engineering serial before power is applied;
2. photograph both sides and record PCB/assembly lot identifiers;
3. inspect orientation, polarity, solder joints, missing parts, contamination,
   antenna region, connector retention, and rework;
4. measure resistance from each rail to ground and between battery terminals;
5. verify no short across the hardware ship switch, protected output, or audio
   output; and
6. compare measurements with the golden unit and quarantine outliers.

Exit requires a complete unit record and no unexplained short, polarity issue,
assembly defect, or BOM deviation.

## Phase 2 — Current-Limited Power and Ship Path

Use a battery simulator or protected bench supply first. Start at the lowest
safe current limit, with processors held in reset or domains isolated where the
design permits. Record rail voltage, current, sequencing, ripple, startup time,
temperature, and shutdown behavior at 3.0 V, 3.7 V, and 4.2 V pack input.

Mandatory integrated-board checks:

- initial ship state and absence of spontaneous wake;
- pushbutton wake and monotonic rail startup;
- hardware hold without application firmware;
- MCU/open-drain shutdown and hung-firmware forced shutdown;
- repeated wake/shutdown cycles;
- brownout, recovery, and no-chatter behavior;
- reverse-input containment;
- immediate and 24-hour pack-terminal ship current;
- regulator idle, radio receive/transmit, audio, simultaneous worst-case, and
  fault-mode current; and
- low/critical warning, controlled shutdown, sensor fault, overtemperature,
  and pack-removal behavior.

Use the PW-05 limits for the carried topology unless the released design adopts
a stricter reviewed limit. This phase contributes to AV-009, AV-010, AV-011,
AV-023, AV-034, AV-037, and AV-039; it does not close endurance or charger
verification by itself.

Stop immediately for unexpected heating, current-limit cycling, reversed rail,
oscillation, smoke/odor, damaged cell, or a safety gate that cannot force the
system off.

## Phase 3 — Programming, Debug, and Recovery

For every candidate unit:

- identify both processors and record silicon/device identifiers without
  committing private keys or secrets;
- program production-intent bootloader and signed application images;
- verify reset causes, clocks, watchdogs, monotonic boot counter, configuration
  generations, diagnostic export, and debug-lock sequence in a reversible
  engineering state;
- exercise invalid image, interrupted update, torn configuration write,
  application hang, peer hang, and repeated-reset recovery;
- verify startup remains muted and RF inhibited until all interlocks pass; and
- reproduce the release build and bind image hashes into the unit record.

This phase addresses AV-012 through AV-014, AV-021, AV-022, AV-025, AV-028,
AV-033, AV-037, and the firmware portions of AV-039. Irreversible production
debug lock is reserved for the controlled provisioning process after recovery
access and acceptance fixtures are proven.

## Phase 4 — Audio, Accessory, and Acoustic Safety

Begin with electrical sources and dummy loads, then an acoustic coupler, and
only then an approved headset worn by a participant.

- verify microphone bias, capture gain, noise floor, overload recovery, sample
  clocks, DMA continuity, codec timing, and five-source mixer headroom;
- verify receive output, monotonic volume steps, startup mute, loss-of-link mute,
  accessory-disconnect mute, and no rebound after derating;
- inject microphone open, short, wet leakage, connector bounce, sensor fault,
  stale audio, processor fault, and invalid state;
- calibrate the normal ceiling and maximum-capability limit using traceable
  equipment and every approved headset variant; and
- record end-to-end latency distribution with the production-intent path.

Do not place a headset on a person until electrical limiting, fault mute, and
calibrated output pass. This phase addresses AV-002, AV-008, AV-018, AV-019,
AV-031, AV-037, and AV-039.

## Phase 5 — Radio and Six-Unit Integration

Use six Phase-4-passing units with release-candidate firmware:

- form an authenticated six-member crew without external infrastructure;
- sustain simultaneous worst-case audio and bounded control/diagnostic load;
- measure packet/frame loss, latency, queue depth, deadline margin, airtime,
  current, temperature, and link quality;
- inject coordinator loss, individual loss/rejoin, interference, malformed and
  replayed traffic, peer reset, audio-processor reset, and low battery;
- operate a nearby independent crew and confirm isolation;
- repeat with representative body placement, orientation, headset cabling, and
  enclosure/antenna configuration; and
- archive exact firmware hashes and synchronized captures for all six units.

This phase addresses AV-001 through AV-008, AV-021, AV-024, AV-026 through
AV-028, AV-032, AV-037 through AV-040. A development-board pass cannot replace
the integrated-board result.

## Phase 6 — Wearable and Endurance Validation

Install passing electronics in representative enclosures with the selected
pack, connector, controls, antenna, clip, strain relief, seals, and labeling.
Run:

- at least eight hours under the defined representative audio/RF duty cycle,
  logging energy, rail minima, temperature, warnings, and shutdown margin;
- range and motion trials with six body-worn units;
- running, directional changes, cable snag/strain, battery retention, and drop;
- rain/sweat and incidental contamination checks followed by electrical safety
  and functional inspection;
- blind PTT, accidental activation, glove/wet-hand control, status visibility,
  formation, recovery, comfort, and first-time setup exercises; and
- basic EMC/RF pre-scan in the final antenna/enclosure configuration.

This phase addresses AV-003, AV-009 through AV-011, AV-015 through AV-020,
AV-023, AV-030, AV-034 through AV-036, and AV-038 through AV-040.

## Phase 7 — Controlled Field-Test Entry

Field-test entry requires all of the following:

- six traceable units have passed Phases 1–6 without unresolved safety defects;
- exact hardware, firmware, pack, headset, antenna, and enclosure configurations
  are frozen for the trial;
- acoustic ceiling, battery/charging safety, thermal margin, secure crew
  formation, update/recovery, endurance, range, retention, and environmental
  checks pass;
- known non-safety defects have owners, bounded exposure, and participant-facing
  instructions;
- participants provide informed consent and an experienced observer owns the
  stop decision;
- a proven commercial communication system remains active as backup;
- the trial begins with a controlled scrimmage or noncritical exercise; and
- the issue log, incident process, unit check-in/out, charging, battery handling,
  and post-run inspection are ready.

Stop the trial for loss of backup communication, unexpected heat, battery
damage, uncontrolled or painfully loud audio, repeated crew loss, water ingress,
loose battery/mount, exposed conductor, smoke/odor, or any participant safety
concern. Quarantine affected units and preserve logs before rework.

## Evidence Package

Each gate-closing run shall contain:

- approved procedure and pass criteria;
- unit serials and complete configuration identifiers;
- test-equipment identity and calibration state;
- raw, unchanged logs/captures/photographs;
- analyzer version and machine-readable output;
- deviations, failures, rework, and retest lineage;
- reviewed conclusion with requirement and AV-test references; and
- archive location and SHA-256 digest.

The weekly rollup reports unit state as `UNBUILT`, `RECEIVED`, `QUARANTINED`,
`POWER_PASS`, `FIRMWARE_PASS`, `AUDIO_PASS`, `INTEGRATION_PASS`,
`WEARABLE_PASS`, or `FIELD_ELIGIBLE`. No aggregate percentage can hide a
failed safety check.

## EVT Exit Criteria

Rev A EVT is complete when:

1. at least six representative units are field-eligible;
2. all ten build articles have final dispositions and traceable records;
3. the six-unit integrated and eight-hour endurance campaigns pass;
4. no unresolved severity-1 safety or severity-2 mission defect remains;
5. every failure and rework has affected-test regression results;
6. the rev-B change list distinguishes design, assembly, firmware, fixture, and
   process corrections; and
7. the program-status and release manifest accurately show what remains open.

## Revision History

| Revision | Date | Change |
|---|---|---|
| 0.1 | 2026-12-19 | Established the first production-intent build, bring-up, integrated verification, and controlled-field-test entry plan. |
