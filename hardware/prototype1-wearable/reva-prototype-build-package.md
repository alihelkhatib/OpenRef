# Rev-A First Physical Prototype Build Package

**Document ID:** OR-HW-019  
**Revision:** 0.1  
**Status:** Buildable engineering baseline; not a production BOM or validated hardware  
**Date:** 2026-09-15

## Scope and Change Boundary

This package advances the validated RF/SPI/LC3 architecture into one physical
Rev-A wearable. It does not change the transport, protocol, codec payload, or
radio architecture and therefore does not trigger the 27 completed targeted
tests. Only the new pack-side ship path, final-board electrical interfaces,
physical audio path, battery, connector, controls, and mechanical stack-up need
new evidence.

Frozen for the Rev-A build are the FGM230/STM32H563 partition, validated
interprocessor protocol, fixed analog-conductor names, hardware-safe mute,
blind-operable PTT requirement, accidental-control protection requirement, and
hardware ship isolation ahead of active loads.

Provisional are the 55 x 90 x 25 mm X/Y/Z body envelope, 100 g planning cap,
battery-behind-PCB arrangement, lower antenna zone, exact control geometry,
top-exit M5 connector, headset population, and 82 dBA nominal/100 dB SPL
maximum-capability engineering fixture limits.

## Minimum Per-Unit Functional BOM

This is the minimum functional procurement set for the first populated Rev-A
unit. Regulator magnetics, decoupling, bias/filter networks, crystals, RF
matching, programming pads, and ordinary passives are populated from the
vendor reference circuits during schematic capture; their values are not
product-frozen by this list.

| Qty | Exact part | Function | Status |
|---:|---|---|---|
| 1 | `FGM230SB27HGN3` | validated radio/network module | selected architecture |
| 1 | `STM32H563ZIT6` | audio/LC3 processor | Rev-A evaluation selection |
| 2 | `SN74AXC4T245PWR` | interprocessor domain isolation | Rev-A evaluation selection |
| 1 | `TAC5111IRGER` | mono microphone/earpiece codec | Rev-A evaluation selection |
| 1 | `TS5A22364DGSR` | fail-safe differential audio mute | Rev-A evaluation selection |
| 1 | `TPD4E02B04DQAR` | headset-entry ESD | Rev-A evaluation selection |
| 2 | `ERJ-2RKF47R0X` | fixed earpiece series ceiling | fixture value; tuning down forbidden without retest |
| 1 | `ERJ-2RKF2201X` | 2.21 kohm microphone-bias current limit | fixture value |
| 1 | `M5-04PFFP-SF7001` | top-exit headset receptacle | provisional only |
| 1 | `M5-04BMMM-SL7F01` | mating pigtail for fixture/headset adapter | provisional only |
| 1 | `DMP2035U-7` | zero-static-current reverse-polarity stage | new required ship path |
| 1 | `LTC2955ITS8-1#TRMPBF` | firmware-independent ship/wake controller | new required ship path |
| 2 | `TPS22919DCKR` | pack-side ship switch plus runtime system switch | new/retained Rev-A path |
| 1 | `GRM188R71A684KA61D` | 0.68 uF X7R LTC2955 TMR capacitor | approximately 3.6 s forced-off target |
| 1 | `2N7002K-7` | open-drain safety/MCU pull-down on SHIP_KILL_N | graceful shutdown; not needed for forced off |
| 1 | `TPS259470LRPWR` | on-state input/eFuse protection | isolated in ship state |
| 1 | `MAX17262REWL+T` | pack voltage/current/temperature gauge | Rev-A evaluation selection |
| 1 | `TPS3840DL30DBVR` | hardware undervoltage supervisor | provisional threshold |
| 2 | `TPS63900DSKR` | independent radio and codec 3.3 V rails | Rev-A evaluation selection |
| 1 | `TPS63070RNMR` | audio-processor 3.3 V rail | Rev-A evaluation selection |
| 4 | `KSC222JLFS` | PTT, power, volume up, volume down switch candidates | enclosure mechanics provisional |
| 1 | `PCLP923541PCMNTC` | protected 1S 1500 mAh NTC evaluation pack | physical sample/lot data required |
| 1 | approved-candidate analog headset | microphone and earpiece load | user-supplied model/sample required |
| 1 | Rev-A PCB plus 1:1 printed enclosure/clip/isolator set | electrical and worn stack-up | derived from OR-HW-009 |

For an actual build order, buy at least three of every low-cost IC/switch and
passive and two packs/connectors/headsets so rework or a destructive fault test
does not stop the first bring-up. That procurement margin is not an added
per-unit design requirement.

## Exact Inputs Still Needed Before Fabrication Freeze

1. Two physical `PCLP923541PCMNTC` packs from the intended supplier lot, the
   lot drawing/datasheet, measured maximum L/W/T including leads and protection
   board, lead exit/bend radius, NTC curve, protection thresholds, and mass.
2. At least three samples of the intended analog headset for initial work and
   ten for AP-02 qualification, with model, pinout, microphone operating
   current/impedance range, earpiece nominal/minimum impedance, sensitivity,
   rated power, cable diameter, and connector overmold dimensions.
3. Two each of `M5-04PFFP-SF7001` and `M5-04BMMM-SL7F01`, plus measured mated
   length, panel stack/seal geometry, required cable bend/strain envelope, and
   the chosen headset-to-M5 adapter pinout.
4. A decision after handling a 55 x 90 x 25 mm 1:1 dummy: acceptable mass,
   clip side/handedness, PTT side, measured comfortable PTT force/travel, and
   whether the flat pack remains behind the PCB or moves alongside it.
5. Measured clip thickness/body standoff, clothing/belt thickness range, and
   required cable free length. These values close the antenna/body spacing and
   strain-relief geometry; they do not reopen the validated RF protocol.

## First Executable Bench Test

Build the ship-path coupon only: current-limited 3.0/3.7/4.2 V source (then the
sample pack) -> `DMP2035U-7` -> `LTC2955ITS8-1#TRMPBF` controlling
`TPS22919DCKR`, with `GRM188R71A684KA61D`, power button, V_SHIP_ON test point,
and `2N7002K-7` KILL pull-down. Use an electronic load to represent the
downstream board.

Pass sequence: button wake produces controlled V_SHIP_ON; hardware hold remains
on without MCU activity; open-drain KILL turns it off; a held button forces off
in approximately 3.6 s while KILL is held high to simulate hung firmware; ship
current is <=25 uA immediately and after 24 hours at each source voltage. This
is PW-05 and is the next bench gate because it validates the only new power
architecture before the full PCB is committed.

The standalone OR-HW-020 coupon package is released at
`ship-path-coupon/`. It is ready for a three-board fabrication order, but the
Rev-A ship circuit remains explicitly provisional and must not be copied into
the full PCB until PW-05 passes on coupons A/B/C at all three voltages.
