# Prototype 1 Rev-A Audio and Power Design Inputs

**Document ID:** OR-HW-017  
**Revision:** 0.1  
**Status:** Controlled rev-A evaluation baseline; not production qualification  
**Date:** 2026-09-15

## Release Intent

This document closes the unnamed-input gap for rev-A audio and power schematic
capture. Exact evaluation candidates are controlled in
`reva-audio-power-bom.json`, the H563 allocation in
`stm32h563-reva-pin-allocation.json`, and every remaining assumption or blocker
in `reva-design-input-register.json`.

Rev-A may be captured and reviewed against these inputs. Provisional mechanical
placement now permits PCB and enclosure layout; fabrication still requires the
listed physical clearances, purchased samples, and CAD/ERC review. None of the
selected parts is production-qualified by this document.

## Audio Signal Architecture

The baseline is one analog electret microphone and one differential monaural
earpiece connected through four dedicated conductors. `TAC5111IRGER` performs
ADC, DAC, bias, filtering, and headphone drive. STM32H563 is the SAI clock
controller at 16 kHz, 16-bit PCM; SAI1 block A transmits playback and synchronous
block B receives capture. I2C configures and diagnoses the codec.

The microphone path is:

`MIC+ -> connector ESD/RF network -> 2.21 kohm bias feed and protected ADC sense -> AC-coupled TAC5111 differential input`

Use 2.5 V codec bias. A direct short is therefore limited to approximately
1.13 mA by the series resistor before considering codec protection. Populate
input RC and coupling-component tuning footprints. The ADC sense is a
classification aid, not the only fault protection; any raw out-of-bounds sample
requests mute before persistence filtering reports open, short, or wet state.

The playback path is:

`TAC5111 differential output -> 47 ohm 1% in each leg -> TS5A22364 fail-safe mute -> connector ESD/RF network -> earpiece`

The two fixed resistors impose a physical electrical ceiling. For an ideal 2
Vrms differential source and 32-ohm load, 94 ohms of series resistance leaves
about 0.508 Vrms and 8.1 mW at the load. This is deliberately conservative and
must be recalculated for the approved earpiece tolerances. DNP parallel/tuning
footprints are allowed, but lowering the effective resistance invalidates the
acoustic and fault evidence.

The `TS5A22364DGSR` state reached when control power or permission is absent
must route both output conductors into the reviewed mute/shunt network, not
leave a floating path to the headset. Always-on safety logic dominates
`HW_MUTE_N`; H563 may request mute but may not override an always-on fault.
Codec digital volume, distortion limiting, and thermal foldback are additional
controls and never the sole ceiling.

## Accessory Detection

The M5 connector uses four signal contacts: microphone/bias, microphone return,
earpiece positive, and earpiece negative. The shell terminates to the eventual
chassis/shield strategy at the connector. Presence and microphone faults are
derived from the protected connector-side bias voltage so no fifth signal
contact is required. The exact ratio bands remain a named measurement input
because headset microphone current and wet contamination dominate them.

No human may wear or listen to the output until dummy-load tests, fail-safe
mute, insertion/removal transients, and calibrated acoustic stop limits pass.

## Corrected Power Architecture

The safe topology is:

```text
protected 1S pack
  -> DMP2035U-7 reverse-polarity MOSFET
  -> LTC2955-1 controlled TPS22919 pack-side ship switch
  -> TPS259470 reverse-current/fault/inrush protection
     -> VSYS_BLOCKED
        +-> V_ALWAYS_ON: MAX17262, TPS3840, latch/mute/fault logic
        +-> TPS22919 system switch
             -> VSYS_SWITCHED
                +-> TPS63900 -> V_RADIO 3.3 V
                +-> TPS63070 -> V_AUDIO 3.3 V
                +-> TPS63900 -> V_CODEC 3.3 V
                +-> switched haptic branch -> V_HAPTIC
```

`V_ALWAYS_ON` is sourced directly from `VSYS_BLOCKED`; it is not sourced by
`SYSTEM_SWITCH`. This lets the supervisor and latch disable the subsystem they
control. Every switched rail has an enable, accessible voltage point, removable
current link, local bulk/high-frequency decoupling, and power-good where the
selected part provides it. Interface isolation and pull directions prevent any
powered domain from back-powering a disabled one.

The TPS259470 consumes approximately 426 uA typical while active, so the
`TPS22919DCKR` ship switch is placed ahead of it. `LTC2955ITS8-1#TRMPBF` is the
only active ship controller. Its `V_SHIP_ON` hardware hold keeps KILL valid
without MCU execution; downstream safety logic may pull KILL low and a forced
long press turns the unit off in hardware. A 0.68 uF TMR capacitor targets an
approximately 3.6 s forced-off interval. DI-011 now requires measured leakage
and sequencing evidence rather than another architecture decision.

## Battery, Gauge, and External Charging

The rev-A evaluation pack is `PCLP923541PCMNTC`: protected 1S, nominal 3.7 V,
1500 mAh, with an NTC lead. Its wired form is for electrical evaluation only.
The final removable latch, polarized contacts, insertion sequence, and drop
behavior are separate mechanical and safety inputs.

`MAX17262REWL+T` provides pack voltage, internal current measurement, state of
charge, temperature input, and alert. Retain direct divider/test access for
independent voltage correlation. The pack NTC remains available to hardware
safety logic even if the application processors fail.

Charging remains outside the wearable. Each bay uses its own `BQ25185DLHR`,
status indication, thermistor network, fault containment, and removable-current
measurement point. Initial charge current is 500 mA, below the evaluation
pack's published 750 mA maximum. Six bays at once require a 5 V, 3 A-class
source plus conversion, connector, and thermal margin. No fault in one bay may
enable, heat, or misreport another bay.

## Provisional Power Result

`docs/power/prototype1-assumed-budget.json` is executable through
`tools/openref_power_budget.py`. The current result is:

| Case | Average input power | Estimated endurance |
|---|---:|---:|
| Idle listener | 152.805 mW | 25.007 h |
| Typical member | 202.552 mW | 18.865 h |
| Typical coordinator | 206.941 mW | 18.465 h |
| Continuous dominant talker | 235.885 mW | 16.199 h |
| Six simultaneous talkers | 271.441 mW | 14.077 h |
| Poor-link retry member | 254.979 mW | 14.986 h |
| Ship, pack-side hardware isolation | 0.0185 mW allocation | 206550 h arithmetic only; exceeds six-month target but excludes cell self-discharge and requires PW-05 measurement |

The worst active case has 4.077 h provisional margin over the 10-hour target
and needs about 1065.5 mAh of nominal capacity under the present reserve
factors. These are calculations, not runtime evidence. Battery capacity is a
datasheet input; all converter efficiencies, reserve factors, processor/radio
loads, headset load, controls, and ship leakage require measurement. The model
must stay `release_ready: false` until those inputs are measured.

## Schematic Capture Constraints

- Copy exact orderable MPNs, packages, status, limits, sources, and alternates
  from OR-HW-014 into the BOM; never shorten a family name into an ambiguous
  purchasable part.
- Use STM32H563ZIT6/LQFP144 and the validated OR-HW-010 port allocation. A
  package reduction is a separate design change requiring complete pin/AF,
  boot, power, timing, and firmware review.
- Put series-source footprints at FG23 `AUD_SCLK` and `AUD_COPI`. Preserve the
  already proven SPI mode, 98-byte transaction, 8 MHz minimum, active-low
  request/reset, and direction contract.
- Use two `SN74AXC4T245PWR` devices for partial-power-down isolation: one fixed
  radio-to-audio group and one fixed audio-to-radio group. OE pull states keep
  outputs disabled until both rails and safe biases are valid. Verify the
  translator's powered-down low behavior does not release reset or assert a
  request incorrectly.
- Preserve the proven DMA allocation: GPDMA1 channels 0/1 for SAI1 A TX/B RX
  and channels 2/3 for SPI1 TX/RX. The generated Cube configuration must match
  OR-HW-015 and the existing H563 target adapter before schematic signoff.
- Keep switching, haptic, crystal, SWD, and fast SPI loops away from microphone
  input, codec reference, and headset conductors. Use a continuous ground plane.
- Place headset ESD at the connector with a short discharge return; put analog
  tuning elements behind it. Provide injection and dummy-load fixture pads.
- Provide test points for all domain voltages, enables, power-good/faults,
  `HW_MUTE_N`, codec reset/IRQ, microphone sense, SAI clocks/data, SPI link, and
  the three existing timing markers.
- Default to pack-safe, radios off, processors reset, codec reset, output muted,
  and no microphone transmission. Software cannot override hardware
  undervoltage, overtemperature, pack removal, or mute faults.

## Evidence and Change Control

The authoritative selected-part record is OR-HW-014. Availability observations
are dated 2026-09-15 and must be refreshed before purchasing release. The
manufacturer sources include the ST STM32H563ZI page, TI TAC5111, BQ25185,
TPS25947, TPS22919, TPS3840, TPS63900, TPS63070, TS5A22364 and TPD4E02B04 pages,
and the Analog Devices MAX17262 page. Distributor stock counts are deliberately
not treated as durable evidence.

Any change to codec, fixed output resistance, mute topology, battery chemistry
or capacity, cutoff, charger current, regulator, MCU package, or proven FG23
interface must update OR-HW-014 through OR-HW-019, rerun only the affected
validators/model, and invalidate the affected bench evidence explicitly.
