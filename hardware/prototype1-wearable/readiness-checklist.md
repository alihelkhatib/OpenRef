# Prototype 1 Custom PCB Readiness Checklist

## Required Prototype 0 Evidence

- [x] E0-01 toolchain reproduction passed.
- [x] E0-02 one-hour packet pair passed.
- [ ] E0-03 scheduled TX timing measured.
- [ ] Measured packet airtime is compatible with six-node schedule.
- [ ] Current measured for TX, RX, idle, and continuous packet modes.
- [ ] Coordinator/member current estimate exists.
- [x] Radio metadata access confirmed or limitation accepted.
- [x] Initial body/antenna placement risk is bounded for pre-schematic work.
- [x] Audio loopback measurement method exists.

## Architecture Decisions Required

- [x] Wireless path: separate FG23 radio/network processor SoC for Prototype 1.
- [x] Sub-GHz only, 2.4 GHz only, or dual-radio path.
- [x] Audio codec/interface direction.
- [x] Microphone bias/front-end direction.
- [x] Earpiece output architecture and safe-output strategy.
- [x] Battery pack voltage and protection concept.
- [x] Charging inside unit versus external charger.
- [x] Debug/programming connector direction.
- [x] Production-test access-point allocation.

## Mechanical Inputs Required

- [x] Approximate wearable volume target (provisional for Rev-A layout).
- [x] Mounting orientation (provisional for Rev-A layout).
- [x] Antenna keepout and placement concept.
- [x] Battery placement concept (provisional for Rev-A layout).
- [x] Headset connector placement concept (provisional; M5 not frozen).
- [x] Control placement concept (provisional for Rev-A layout).
- [x] Minimum sealing objective: normal-use rain and sweat resistance.

## Evidence Basis for Closed Items

| Closed item | Authoritative repository evidence | Scope limit |
|---|---|---|
| E0-01 | `firmware/prototype0/fg23/20260807-e0-01-link-smoke-result.md` | Reproduces the FG23 toolchain; it is not RF-performance evidence. |
| E0-02 | `firmware/prototype0/fg23/20260807-openref-autorole-result.md` | One-hour packet-pair evidence; later payload and security promotion gates remain separate. |
| Radio metadata | `docs/adr/ADR-0004-prototype-0-radio-platform.md` and the FG23 result set | Confirms the development interface, not final production-radio selection. |
| Initial body/antenna risk | `docs/architecture/link-budget-method.md` | Explicitly budgets body shadowing, orientation, enclosure/battery interaction, and required measurement geometries. The 10 dB body term remains a placeholder, so antenna performance is not closed. |
| Audio loopback method | `firmware/prototype0/fg23/20260807-openref-audio-loopback-analysis-plan.md` | Method exists; the physical E0-07 fixture result remains open. |
| Prototype 1 wireless path and sub-GHz band | `docs/program/decision-log.md` DEC-007, `docs/adr/ADR-0004-prototype-0-radio-platform.md`, and `hardware/prototype1-wearable/README.md` | Establishes a separate FG23 radio/network processor for this prototype. It does not select production packaging, module status, matching, or antenna. |
| Audio, microphone, and safe earpiece direction | `docs/interfaces/ICD-001-headset.md`, `docs/adr/ADR-0006-prototype-audio-processor-platform.md`, and OR-HW-014 | Establishes analog-headset and separate-processor boundaries and exact rev-A evaluation parts; headset population, tuning, acoustic ceiling, and production qualification await measurement. |
| Battery and external charging direction | `docs/power/prototype1-power-tree.md`, `docs/interfaces/ICD-003-charging.md`, DEC-005, and OR-HW-014 | Establishes a removable protected 1S pack, exact electrical evaluation candidates, pack-side hardware ship isolation, and independent external charger bays; removable mechanics, measured ship leakage, and production qualification remain open. |
| Debug and production-test allocation | `hardware/prototype1-wearable/electrical-interface-allocation.md` | Defines SWD, UART, timing, current-link, rail, and fixture pads; exact connector/fixture geometry remains open. |
| Antenna keepout concept | `hardware/prototype1-wearable/pre-schematic-architecture.md` | Reserves an enclosure-edge RF region free of battery, cable, and disallowed copper. Dimensions require the final radio/antenna and enclosure. |
| Minimum sealing objective | `docs/requirements/srs.md` AUD-017 through AUD-019 and DUR-003 through DUR-005; `docs/interfaces/ICD-001-headset.md` | Normal-use rain, sweat, dirt, and recovery are functional objectives. No IP rating or sealing construction is claimed. |
| Rev-A mechanical inputs | OR-HW-009 revision 2 and OR-HW-016 revision 2 | Uses 55 x 90 x 25 mm X/Y/Z, vertical worn orientation, isolated flat LiPo, top headset exit, outboard blind PTT, and guarded secondary controls to start layout. Every value remains provisional until the named mockup/physical test. |

## Explicit Open Blockers

The remaining unchecked RF/power measurements continue to map to
`readiness-inputs-template.json`. The five mechanical inputs now have explicit
Rev-A dispositions in OR-HW-009/016; that permits layout work but is not the
same as final evidence. `tools/prototype1_readiness_inputs.py` validates
completeness, reviewer attribution, timestamps, and evidence hashes; it
deliberately cannot infer measurements.

- E0-03 still needs external timing capture; SDK timestamps do not replace it.
- The 98-byte plaintext payload run does not establish secured 114-byte airtime
  or a six-node slot margin.
- Radio and role-specific current values remain assumptions, not measurements.
- The body-loss framework does not select antenna type, matching, or keepout
  dimensions without representative enclosure measurements.
- Wearable dimensions, battery/connector/control placement, and orientation now
  permit layout, but still require 1:1 stack-up and worn mockup verification.
- A rain/sweat objective is not an enclosure rating; sealing strategy and
  ingress validation remain later physical gates.

## Review Gate

Start custom PCB schematic only when all required evidence exists or a decision
log entry records why a missing item is intentionally waived.

Under [OR-PGM-005](../../docs/program/accelerated-production-plan.md), a
prototype disposition may authorize reversible rev-A schematic, layout, and
mockup work while an item remains open. Each disposition must name the
assumption, owner, correction path, and respin/rework risk. It does not check
off the item or authorize promotion until the required evidence exists.

## Rev-A Audio/Power Disposition (2026-09-15)

OR-HW-009 and OR-HW-014 through OR-HW-019 name the mechanical baseline,
evaluation BOM, corrected power topology,
H563 pin allocation, validation thresholds, and every known open design input.
This closes the *unnamed input* problem and authorizes audio/power hierarchical
schematic and placement work. It does not claim physical validation.

DI-011 now has a buildable pack-side ship architecture; sheet review still
requires circuit/ERC review, and validation still requires PW-05 sequencing,
stuck-MCU, and 24-hour leakage evidence. Layout may use DI-001 through DI-005,
but board-edge/tooling freeze awaits the physical stack-up. Completed
RF/SPI/LC3 qualification is not rerun for these power/mechanical changes; only
evidence directly invalidated by a later hardware change is repeated. Before
human listening or Rev-A validation, the OR-HW-018 physical electrical,
headset, battery, mechanical, and acoustic gates must pass.

## V1 Continuation Disposition (2026-12-19)

The product owner directed the program to assume the OR-HW-020/PW-05 coupon was
completely successful and continue toward the first end-product build. This
authorizes carrying the selected ship-path circuit into full-board schematic
capture. It does not convert the coupon template or CSV into measured evidence.

OR-HW-021 replaces the empty top-level PCB with a generated mechanical and
placement scaffold. The scaffold remains explicitly non-fabricable until its
eight-sheet schematic, vendor reference networks, unresolved interfaces,
connectivity, routing, ERC/DRC, DFM, and release outputs are complete.

OR-HW-022 replaces the empty top-level schematic with the controlled
eight-sheet hierarchy. Its 50 explicit open boundaries are the capture work
list. They are not ERC waivers: fabrication requires replacing them with
reviewed circuitry and reaching a clean, independently reviewed ERC result.
