# Prototype 1 Rev-A Audio/Power Architecture Result

**Document ID:** OR-PGM-006
**Date:** 2026-09-15
**Status:** Rev-A build package complete; physical parts and validation open

## Outcome

The rev-A audio/power schematic now has a named, reversible evaluation
baseline. OR-HW-009 and OR-HW-014 through OR-HW-019 contain the provisional
mechanical envelope, exact evaluation BOM, conflict-checked
STM32H563 pin/DMA allocation, complete open-input register, design constraints,
and quantitative validation plan. The functional connectivity and electrical
contract implement an always-on branch upstream of its runtime switch and a
separate hardware ship controller/switch upstream of the high-IQ eFuse.

No firmware was changed for this milestone. Codec/power target adapters would
be speculative before the selected hardware exists. The completed physical
SPI/RF/LC3 gate was not rerun or weakened.

## Closed Rev-A Schematic Inputs

- STM32H563 orderable package, SAI/I2C/ADC/GPIO allocation, and GPDMA channel
  assignments;
- microphone bias/current limit, codec, differential earpiece path, physical
  output ceiling, fail-safe hardware mute, connector, ESD, and detection method;
- protected 1S evaluation pack, fuel gauge, input protection, system switch,
  supervisors, radio/audio/codec rails, and external per-bay charger;
- interprocessor partial-power-down isolation without changing the proven
  logical protocol;
- seven executable operating cases and explicit evidence classes;
- dummy-load-first audio, acoustic, power, runtime, thermal, fault, and charger
  fixtures with numeric stop/pass thresholds;
- named ownership, evidence, correction, and schedule impact for every known
  unresolved input.
- a 55 x 90 x 25 mm X/Y/Z vertical-worn placement baseline, isolated flat
  battery, top headset exit, blind PTT zone, and guarded secondary-control zone;
- an exact hardware ship path using DMP2035U-7, LTC2955ITS8-1#TRMPBF, and a
  pack-side TPS22919DCKR with firmware-independent forced off.

## Selected Evaluation Parts

| Function | Primary | Alternate/disposition |
|---|---|---|
| Audio MCU | STM32H563ZIT6 | no drop-in alternate; package/MCU change requires revalidation |
| Domain isolation | 2 x SN74AXC4T245PWR | SN74AXC4T774PWR after direction/OE/footprint review |
| Codec/mic/earpiece | TAC5111IRGER | TAC5112IRGER |
| Mic bias limit | ERJ-2RKF2201X | equivalent qualified 2.21 kohm 1% 0402 |
| Fail-safe mute | TS5A22364DGSR | TS5A22362DGSR |
| Output ceiling | 2 x ERJ-2RKF47R0X | equivalent qualified 47 ohm 1% 0402 |
| Headset ESD | TPD4E02B04DQAR | 2 x TPD2E2U06DCKR |
| Headset connector | M5-04PFFP-SF7001 | SJ-3541AS-SMT-TR-67 only after retention/contact study |
| Battery evaluation pack | PCLP923541PCMNTC | KBT-883545PL with protected three-wire NTC customization |
| Fuel gauge | MAX17262REWL+T | MAX17260SEWL+T after topology/firmware review |
| External charger/bay | BQ25185DLHR | BQ25170DSGR with charger-board revalidation |
| Reverse-polarity stage | DMP2035U-7 | DMP2035U-13 packaging alternate |
| Hardware ship controller | LTC2955ITS8-1#TRMPBF | LTC2955CDDB-1#TRMPBF after package review |
| Pack-side ship switch | TPS22919DCKR | no Rev-A drop-in alternate accepted |
| Input eFuse | TPS259470LRPWR | TPS25210DRCT only after protection-gap review |
| System switch | TPS22919DCKR | TPS22918DBVR after behavior/footprint review |
| UV supervisor | TPS3840DL30DBVR | TPS3840PL30DBVR with fail-safe logic review |
| Radio/codec regulator | TPS63900DSKR, one per domain | TPS63031DSKR |
| Audio regulator | TPS63070RNMR | TPS63060DSCR |

These are evaluation choices, not a production-qualified AVL.

## Power Result

The worst active provisional case is six simultaneous talkers at 271.441 mW,
14.077 h estimated endurance, and 4.077 h arithmetic margin over the 10-hour
objective. The hardware-isolated ship allocation is 0.0185 mW (5 uA at 3.7 V),
well below the six-month arithmetic limit before cell self-discharge. This is
an allocation, not evidence: PW-05 still requires <=25 uA pack-terminal current
immediately and after 24 hours plus stuck-MCU forced-off testing.

All active runtime inputs still contain datasheet or assumed values, so
`release_ready` correctly remains false.

## Remaining External Blockers

1. Mechanical: measure the selected pack, connector, headset/overmold, clip,
   cable bend, and 1:1 stack-up; confirm mass, handedness, PTT force/travel, and
   battery-behind versus battery-alongside.
2. Product owner/safety: retain 82 dBA nominal and 100 dB SPL maximum capability
   strictly as fixture limits until formal output review; no human listening.
3. Electrical: capture/ERC-review the selected ship circuit, then execute PW-05.
4. Physical hardware: obtain evaluation parts, headset samples and
   battery lot data; then execute OR-HW-018.
5. Supply chain/CM: quotes, lot traceability, lifecycle/PCN monitoring, WLP/QFN
   process review, and production alternates.
6. Physical enclosure gates: antenna detuning/body placement, sealing, battery
   retention, and M5 compatibility/abuse remain open. Completed RF/SPI/LC3
   qualification is accepted and is not rerun absent an invalidating change.

## Objective Completion Audit

| Objective requirement | Status | Authoritative evidence |
|---|---|---|
| 1. Audit requirements, architecture, ADRs, ICDs, readiness, power, runtime, safety, and hardware | Complete | OR-HW-017 reconciles the controlled boundaries; this result and updated ICD/ADR/readiness documents record the reviewed baseline. |
| 2. Identify every schematic-blocking input | Complete as of this audit | OR-HW-016 contains DI-001 through DI-018; every item has owner, evidence, correction, and schedule impact. Pending connectivity blocks reference those DI IDs. |
| 3. Select evaluation candidates for every named audio/power category | Complete | OR-HW-014 contains exact primaries and alternates/dispositions for microphone, codec/output, limiter/mute, connector/detect, battery, power path, charger, gauge, ESD, and domain isolation. |
| 4. Record sourcing, limits, interface, load, thermal, safety, and alternates without claiming qualification | Complete | Every OR-HW-014 entry contains those fields; its controlled status explicitly denies production qualification. |
| 5. Executable internally consistent power budget | Complete for provisional design input | OR-PWR-003 contains seven named cases and evidence classes; the pack-side switch removes active eFuse IQ from ship mode. Physical measurement remains the release gate. |
| 6. Conflict-free H563 pins/peripherals/DMA/clocks/mute/fault/SPI | Complete for rev-A capture | OR-HW-015 fixes pins, AFs, safe owners, I2C1/I2C2 separation, and GPDMA1 channels 0-3; the validator rejects duplicate pins, duplicate I2C pin pairs, altered proven SPI, and DMA conflicts. |
| 7. Minimum quantitative bench fixtures | Complete | OR-HW-018 defines five fixtures and AP/PW/CH/IF pass thresholds, ordering dummy loads before acoustic or human evaluation. |
| 8. Update constraints, readiness, traceability, program, decision, ADR/ICDs | Complete | OR-HW-004/005/008, readiness checklist, OR-TST-002, OR-PGM-001/002, OR-ARC-020, and ICD-001/002/003 were updated. |
| 9. Implement only required portable firmware/adapters | Complete by justified deferral | No new adapter is required to release schematic inputs; implementing codec/power drivers without hardware would be speculative. IF-01 defines when the aligned H563 adapter becomes required. |
| 10. Run only directly affected tests | Complete | Only validators directly affected by the ship/mechanical/input changes are rerun; the prior 27-test qualification and SPI/RF/LC3 hardware gates are not repeated. |

The design-input objective is therefore complete up to the explicitly allowed
terminal condition: missing physical samples, schematic/passive completion, and
bench evidence. The provisional product decisions now permit layout work but
do not constitute production freeze or Rev-A validation.

## Verification Performed

The previous 27 passing targeted tests remain accepted. This update reruns only
the directly affected power-budget, BOM/input, mechanical-contract,
connectivity, interface-contract, traceability, document-control, and
whitespace checks: 26 focused tests passed. No completed
RF/SPI/LC3 hardware gate is repeated.

## Next Production-Critical Milestone

Order and build the OR-HW-019 ship-path coupon first, execute PW-05, and in
parallel measure the physical pack/headset/M5/clip stack. A passing coupon is
the minimum evidence needed before committing the full Rev-A PCB power entry.
