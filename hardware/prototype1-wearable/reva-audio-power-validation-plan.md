# Prototype 1 Rev-A Audio and Power Validation Plan

**Document ID:** OR-HW-018  
**Revision:** 0.2  
**Status:** Required before rev-A audio/power promotion  
**Date:** 2026-09-15

## Fixtures

1. **AFE fixture:** rev-A codec/power section or breakout, programmable 0-3 V
   microphone-node source, open/short switches, 10 headset samples, saline
   contamination coupon, oscilloscope, audio analyzer, and isolated supply.
2. **Output fixture:** noninductive 16, 32, and 64 ohm loads rated at least 0.5
   W, differential probe, audio analyzer, insertion/removal switch, and
   hardware-fault injector. Human listening is prohibited on this fixture.
3. **Acoustic fixture:** calibrated IEC 60318-compatible ear simulator/coupler
   appropriate to the selected earpiece, sound calibrator, and the approved
   headset/cable. Record calibration identity and uncertainty.
4. **Power fixture:** battery simulator covering purchased-pack min/nom/max and
   sag, four rail current channels at at least 100 ksample/s, electronic loads,
   thermal camera/thermocouples, and conducted-noise probe.
5. **Charger fixture:** six independent battery simulators or instrumented
   packs, NTC substitution boxes, 5 V source/cable instrumentation, fault
   switches, and per-bay temperature/current logging.

## First assembled board

Use the bench supply in place of the removable pack. Keep the headset
disconnected and RF inhibited. Record the board commit, assembly population,
fixture IDs and scope files with each result.
Match the packing slip and PCB marking to the
[Bench 01 quote package](reva-bench-01-order.md) and record the vendor lot.
At incoming inspection, verify R308, the seven omitted links, U1/U2/U3
orientation, D501 and D601, and visible reflow joints. Review the
inspection images for hidden pads. With power removed, check J101 wiring,
the rail-to-ground resistances, and separation across the omitted links
before applying the current-limited supply. Start with J101 pin 1 positive
and pin 2 return. Leave pin 3 unconnected for a bench supply.

| Order | Exercise | Probe and expected response |
|---|---|---|
| 1 | Pack entry and ship switch | Scope TP101, TP105 and TP110. Confirm the hardware power button starts the ship rail and a long press turns it off. |
| 2 | Runtime undervoltage interlock | Scope TP201, TP112 and TP113. With a held request at TP202, verify a supply dip disables the runtime rail and recovery requires a new request edge. |
| 3 | Separate regulator bring-up | Omit R272, R283 and R292 and leave R274 and R284 unpopulated for independent testing. Command TP270, TP280 and TP290 independently. Check startup, default off and shutdown at C271, C284 and C291 before fitting each current link. |
| 4 | Processor fixture | Verify SWD with U4/U5 disabled. Monitor TP301 and TP309 while checking U205 reset release and assertion. Keep the radio held in reset with R308 during unrelated work. |
| 5 | Codec fixture | Observe SAI at TP516–519 and access codec control at TP520–522. Isolate the corresponding U12 output before driving a connected SAI pad from a fixture. Begin with hardware mute asserted at TP511 and a differential dummy load. Check bias at TP515 before linking it to TP505. Scope TP523, TP511 and both earpiece outputs through enable, mute and supply removal. Confirm rail-good drops and hardware mute asserts during a codec-only dip with the MCU still running. |

The first four stages use current-limited supplies and incrementally populated
loads. The codec stage uses an isolated digital fixture with compatible
levels. Capture shutdown transients at the dummy load before evaluating a
headset or attempting the acoustic gates.

## Quantitative Gates

| ID | Test | Pass threshold |
|---|---|---|
| AP-01 | Bias voltage and short | `MICBIAS = 2.50 V +/-5%` unloaded; bolted MIC+ short is `<=1.25 mA`; no damage or latch-up after 100 cycles. |
| AP-02 | Accessory classification | Across 10 approved headsets and -10/25/45 C, normal distributions have at least 20% ADC-code guard band to both open and short/wet trip bands; unsafe raw input requests mute within 1 ms; reported state settles within 100 ms without chatter. |
| AP-03 | Capture quality | With a calibrated 1 kHz microphone-equivalent input at the nominal operating level: channel gain within +/-1 dB, 100 Hz-7 kHz response within +/-2 dB of the approved curve, THD+N <=1%, and idle A-weighted SNR >=55 dB. |
| AP-04 | Output electrical quality | At each 16/32/64 ohm load and every allowed user setting: no clipping; 100 Hz-7 kHz response within +/-2 dB of the approved curve; THD+N <=3% at the maximum allowed load voltage. |
| AP-05 | Fixed electrical ceiling | With full-scale digital input, maximum cell voltage, component tolerances, and any single firmware configuration error, earpiece power remains <= the value that produced the approved acoustic ceiling. Any resistor reduction invalidates this result. |
| AP-06 | Hardware mute | From any playback state, asserted always-on mute reduces differential load voltage to <=10 mVrms within 10 ms. It remains muted with H563 held in reset, firmware requesting unmute, codec bus stuck, or V_AUDIO absent. |
| AP-07 | Transients | Pack/rail start, stop, codec reset, mute/unmute, connector insertion/removal, and open/short events remain below 100 dB SPL peak on the calibrated coupler and cause no sustained oscillation or component absolute-limit violation. |
| AP-08 | Acoustic fixture limits | Provisional engineering fixture stop: 82 dBA nominal and 100 dB SPL maximum capability at every user setting and fault sequence. These are not final product output specifications. Final limits require product-owner and safety-review approval before human listening. |
| PW-01 | Rail regulation | V_RADIO, V_AUDIO, and V_CODEC stay within +/-3% steady state and vendor minimum/maximum transient limits for 0-100% load steps at min/nom/max cell; no reset, mute release, or back-power occurs. |
| PW-02 | Ripple/interference | Rail ripple is <=20 mVpp over 20 MHz and produces no audio spur above -70 dBFS in 100 Hz-7 kHz; use both time-domain and audio-spectrum captures. |
| PW-03 | Efficiency and case power | Measure every OR-PWR-003 named case. Each rail is <=110% of its allocated input power and total worst-active power is <=382.1 mW, the 10-hour limit under current capacity/reserve assumptions. Update the model with measured values. |
| PW-04 | Runtime | At 25 C, the purchased evaluation pack runs the six-talker scripted load for >=10.0 h before controlled cutoff, with no protection trip. Repeat at the approved cold limit and aged-equivalent capacity before production qualification. |
| PW-05 | Hardware ship current and independence | Execute `ship-path-coupon/PW-05-ship-path-qualification.md` on coupons A/B/C at 3.0/3.7/4.2 V. With DMP2035U-7, LTC2955-1, and the pack-side TPS22919 populated ahead of TPS259470, pack-terminal electronics current is <=25 uA after 60 s settling and after 24 h. Verify normal wake, graceful KILL, approximately 3.6 s forced long-press off, forced off with KILL held in the hung-firmware state, startup, cycling, and brownout. Application firmware is not required for storage isolation. Theoretical storage life must also include measured cell self-discharge. |
| PW-06 | Thermal | At 25 C ambient, 2 h worst-active wearable operation produces <=15 C rise and no accessible surface or cell point above 40 C. Charger at six simultaneous 500 mA bays produces no pack above 40 C, no accessible surface above 45 C, and no IC thermal-regulation cycling in the nominal fixture. Lower pack/vendor limits govern. |
| PW-07 | UV/sag safe state | At threshold tolerance and worst load step, warning precedes hard cutoff by the configured grace interval; cutoff asserts mute before rail collapse; no restart oscillation; recovery requires the controlled wake condition. |
| PW-08 | Fault containment | Reverse pack, output short, each rail short, NTC open/short, gauge loss, codec fault, and one charger-bay fault cause the specified latched safe state without smoke, unsafe temperature, back-power, or corruption of another bay/domain. Perform 10 cycles per fault. |
| CH-01 | Charge regulation | Each bay regulates `500 mA +/-10%` in fast charge, uses the purchased pack's approved charge voltage, terminates per the reviewed charger configuration, and never exceeds pack voltage/current/temperature limits. |
| CH-02 | Temperature inhibit | Charge remains disabled outside the purchased pack's allowed NTC window; until that window is documented, use 0-45 C as the conservative evaluation window. A sensor open or short latches the bay off until pack removal. |
| IF-01 | SAI/DMA timing | Simultaneous SAI TX/RX at 16 kHz and SPI1 RX/TX complete each 10 ms audio interval with zero DMA collision, overrun, underrun, or missed deadline for 30 min. This is run only after the target adapter exists. |
| ME-01 | Rev-A stack-up | Measured body, excluding clip and cable strain relief, fits within 55 mm X width, 90 mm Y worn height, and 25 mm Z depth; battery has no PCB/component contact under assembly tolerance and representative compression. |
| ME-02 | Worn controls | In the vertical worn orientation, representative users operate primary PTT without sight with wet hands and representative gloves; power/secondary controls have zero unintended activations during the defined run, bend, sit, clip, and cable-load script. Record actuation force and plunger travel rather than inventing a production limit. |
| ME-03 | Provisional M5 interface | Top-exit M5 sample passes pinout/continuity, headset compatibility, sweat/wet leakage, mating-cycle, axial pull, side-load/torque, and strain-transfer inspection. Test results select limits; passing this Rev-A gate does not automatically freeze M5 for production. |
| ME-04 | Battery and mount | The selected pack, isolation stack, closure, clip, and retention survive the defined drop/run/direction-change sequence without cell damage, intermittent power, projectile release, or sharp edge. |

The 82 dBA evaluation stop is intentionally below the NIOSH occupational
reference of 85 dBA over eight hours with a 3 dB exchange rate. NIOSH also
states that longer exposures require a lower level. This occupational reference
does not by itself qualify an in-ear communications product or replace the
required safety review. The 100 dB peak stop is an intentionally conservative
rev-A engineering bound, not a claim that a standard mandates that number.
Source: <https://www.cdc.gov/niosh/noise/prevent/understand.html>.

## Procedure and Evidence Rules

For each test, record rev-A serial/assembly, exact BOM substitutions, firmware
commit, instrument identity/calibration, fixture schematic, ambient and device
temperatures, raw captures, calculated result, and pass/fail. Machine-readable
summaries must retain links or hashes to raw data. Estimated values are never
relabeled measured.

Run in this order: a small ship-mode power coupon (PW-05), 1:1 mechanical
stack-up (ME-01/02), continuity/short inspection, current-limited full-board
power entry, rail/fault tests, microphone bias/fault tests, output dummy loads,
hardware mute/transients, M5 abuse/compatibility (ME-03), calibrated acoustic
fixture, and only then approved human evaluation. Run IF-01 only for new
SAI/power adapter code. Do not rerun the 27 completed development-board
RF/SPI/LC3 tests unless a later hardware change directly invalidates one; the
ship-mode and mechanical changes do not.

The controlled PW-05 coupon schematic, PCB, BOM, fabrication outputs, assembly
notes, and three-unit results template are in `ship-path-coupon/`. CAD release
does not promote the ship path: the architecture remains provisional until
every PW-05 result cell passes.
