# Rev-A First Physical Prototype Build Package

**Document ID:** OR-HW-019  
**Revision:** 0.2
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

Use the [Bench 01 order package](reva-bench-01-order.md) for the exact
quote BOM, assembly population, and placement data. The functional list
below includes later wearable items outside the bench order.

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
| 1 | `TXU0304PWR` | U12 isolated SAI clock, frame and bidirectional data | verify powered-off behavior and timing |
| 1 each | `TCA9800DGKR`, `TXU0101DCKR` | U13 I²C, U14 codec IRQ isolation | start at 100 kHz I²C and check both power-off cases |
| 1 each | `TPS3840DL30DBVR`, `TXU0202DCUR`, `SN74LVC1G08DCKR` | U15–U17 codec rail monitor, feedback and hardware mute | scope release and sag under dummy load |
| 1 | `TS5A22364DGSR` | fail-safe differential audio mute | Rev-A evaluation selection |
| 1 | `TPD4E02B04DQAR` | headset-entry ESD | Rev-A evaluation selection |
| 2 | `ERJ-2RKF47R0X` | fixed earpiece series ceiling | fixture value; tuning down forbidden without retest |
| 1 | `ERJ-2RKF2211X` | 2.21 kohm microphone-bias current limit | fixture value |
| 1 | `M5-04PFFP-SF7001` | top-exit headset receptacle | provisional only |
| 1 | `M5-04BMMM-SL7F01` | mating pigtail for fixture/headset adapter | provisional only |
| 1 | `DMP2035U-7` | zero-static-current reverse-polarity stage | new required ship path |
| 1 | `LTC2955ITS8-1#TRMPBF` | firmware-independent ship/wake controller | new required ship path |
| 2 | `TPS22919DCKR` | pack-side ship switch plus runtime system switch | new/retained Rev-A path |
| 1 each | `TPS22919DCKR`, `TXU0101DCKR`, `PMEG2010ER` | haptic switch, isolated control, flyback path | fixture branch with actuator selection open |
| 1 | `GRM188R71A684KA61D` | 0.68 uF X7R LTC2955 TMR capacitor | approximately 3.6 s forced-off target |
| 1 | `2N7002K-7` | open-drain safety/MCU pull-down on SHIP_KILL_N | graceful shutdown; not needed for forced off |
| 1 | `TPS259470LRPWR` | on-state input/eFuse protection | isolated in ship state |
| 1 | `MAX17262REWL+T` | pack voltage/current/temperature gauge | Rev-A evaluation selection |
| 1 | `TPS3840DL30DBVR` | hardware undervoltage supervisor | provisional threshold |
| 1 | `SN74LVC1G08DCKR` | U202 gates runtime request with RUN_ARMED | bench request only |
| 1 | `SN74LVC1G74DCUR` | U203 captures request edge and clears on undervoltage | verify startup and recovery timing |
| 1 | `SN74LVC1G14DCKR` | U204 Schmitt inverter on ship interrupt | monitor only |
| 2 | `TPS63900DSKR` | independent radio and codec 3.3 V rails | Rev-A evaluation selection |
| 1 | `TPS63070RNMR` | audio-processor 3.3 V rail | Rev-A evaluation selection |
| 4 | `KSC222JLFS` | PTT, power, volume up, volume down switch candidates | enclosure mechanics provisional |
| 1 | `PCLP923541PCMNTC` | protected 1S 1500 mAh NTC evaluation pack | physical sample/lot data required |
| 1 | J101 three-wire pigtail and keyed inline disconnect | removable harness per ICD-002 | connector and strain relief provisional |
| 1 | EPOS/Sennheiser PC 2 CHAT | bench reference headset | sample verification per ICD-001 pending |
| 1 | J501 harness, 1x04 2.54 mm with two isolated 3.5 mm sockets | removable bench adapter | verify plug contacts and mechanical fit before assembly |
| 1 | Rev-A PCB plus 1:1 printed enclosure/clip/isolator set | electrical and worn stack-up | derived from OR-HW-009 |

For an actual build order, buy at least three of every low-cost IC/switch and
passive and two packs/connectors/headsets so rework or a destructive fault test
does not stop the first bring-up. That procurement margin is not an added
per-unit design requirement.

## Inputs Needed Before Wearable Fabrication Freeze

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

## Ship-Path Development Disposition

The product owner directed development to proceed as though the OR-HW-020
coupon completed PW-05 successfully. The Rev-A schematic may therefore carry
the `DMP2035U-7` -> `LTC2955ITS8-1#TRMPBF` -> `TPS22919DCKR` topology with
`GRM188R71A684KA61D`, power button, V_SHIP_ON test point, and `2N7002K-7` KILL
pull-down.

This direction is design authority, not measured evidence. The blank coupon
record remains blank unless real coupon results are archived. On the integrated
Rev-A board, repeat button wake, hardware hold without MCU activity, open-drain
KILL, held-button forced off with simulated hung firmware, reverse input,
brownout, and <=25 uA immediate/24-hour ship current at 3.0, 3.7, and 4.2 V.

The standalone OR-HW-020 coupon package is released at
`ship-path-coupon/`. It remains the reference fixture package; its existing
records are not rewritten by the planning assumption.

## Revision History

| Revision | Date | Change |
|---|---|---|
| 0.1 | 2026-09-15 | Established the first Rev-A physical build package and PW-05 coupon gate. |
| 0.2 | 2026-12-19 | Authorized carrying the assumed-successful ship topology into Rev-A while retaining integrated-board verification and evidence controls. |
