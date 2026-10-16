# Product Decision Log

**Document ID:** OR-PGM-002  
**Revision:** 0.3
**Status:** Active
**Owner:** OpenRef product owner

| ID | Date | Decision | Status |
|---|---|---|---|
| DEC-001 | 2026-07-29 | Version 1 market is the United States. | Accepted |
| DEC-002 | 2026-07-29 | Pennsylvania is the initial field-validation environment. | Accepted |
| DEC-003 | 2026-07-29 | Core communication shall not depend on a phone, internet, cloud service, cellular service, or subscription. | Accepted |
| DEC-004 | 2026-07-29 | Baseline crew size is six simultaneous full-duplex users. | Accepted |
| DEC-005 | 2026-07-29 | The primary battery is user-replaceable. | Accepted |
| DEC-006 | 2026-07-29 | Coordinated distributed topology is the current baseline for prototyping. | Proposed |
| DEC-007 | 2026-08-14 | The FG23 remains the radio processor; MIMXRT595-EVK is the separate audio validation platform. | Accepted for prototype |
| DEC-008 | 2026-09-14 | Adopt OR-PGM-005 as the active accelerated production baseline. Prototype 0 evidence closure and reversible Prototype 1 design work proceed in parallel; missing evidence cannot be converted into a pass. | Accepted |
| DEC-009 | 2026-09-14 | Use STM32H563 as the provisional Prototype 1 audio-processor baseline based on the paced physical FG23-link result. Production selection remains conditional on power, sourcing, lifecycle, analog-audio, thermal, EMC, and final-board qualification. This supersedes DEC-007 only for the active Prototype 1 implementation baseline. | Accepted for prototype |
| DEC-010 | 2026-09-15 | Use OR-HW-014 through OR-HW-018 as the reversible Prototype 1 rev-A audio/power evaluation baseline: STM32H563ZIT6, TAC5111 analog path with independent hardware mute and fixed output resistance, protected 1S/1500 mAh pack evaluation, external per-bay charging, and corrected always-on-before-system-switch topology. This authorizes schematic capture only; ship disconnect, mechanical inputs, acoustic safety approval, measured power/thermal behavior, sourcing, and final-board qualification remain gates. | Accepted for reversible rev-A capture |
| DEC-011 | 2026-09-15 | Accept OR-HW-009 revision 2 and OR-HW-019 as the provisional Rev-A physical-build baseline. Place DMP2035U-7, LTC2955ITS8-1#TRMPBF, and a pack-side TPS22919DCKR ahead of TPS259470 for firmware-independent ship isolation. Use 55 x 90 x 25 mm X/Y/Z, vertical wear, isolated flat LiPo, top-exit provisional M5, blind PTT, and guarded secondary controls for layout only. Preserve completed RF/SPI/LC3 qualification. | Accepted for schematic/layout and ship-coupon build; physical gates remain open |

## Revision History

| Revision | Date | Change |
|---|---|---|
| 0.1 | 2026-07-29 | Initial product decisions. |
| 0.2 | 2026-09-14 | Added accelerated execution and provisional STM32H563 Prototype 1 decisions. |
| 0.3 | 2026-09-15 | Recorded the rev-A audio/power evaluation architecture and retained explicit qualification gates. |
