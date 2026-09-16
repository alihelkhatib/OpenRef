# PW-05 — Ship-Path Qualification Procedure

**Document ID:** OR-HW-020-PW05  
**Revision:** 0.1  
**Required articles:** Coupons A, B, C built from the same released files

## Instruments and setup

Use a calibrated four-wire programmable source/SMU capable of 3.0/3.7/4.2 V,
100 mA with <=1 uA current resolution; a second ammeter or SMU with <=0.5 uA
resolution and known burden; a four-channel oscilloscope with 10 Mohm probes;
and an electronic load. Record model, serial, calibration due date, ambient,
board temperature, fabrication lot, assembly substitutions, and raw-capture
filenames.

Connections for sequencing tests:

- source + to J1.1, source - to J1.2; J2 shunt fitted;
- scope CH1 `TP_V_SHIP_IN`, CH2 `TP_V_SHIP_ON_CTRL`, CH3 `TP_V_SHIP_OUT`,
  CH4 `TP_VSYS`; all probe grounds to `TP_GND`;
- electronic load + to J4.1 and - to J4.2, initially 10 mA constant current;
- J3 and J5-J7 open unless a step explicitly changes them.

Use 20 mA source current limit for no-load/light-load startup and 100 mA when
the 10 mA electronic load is enabled. Repeat steps 1-7 and 9-11 at 3.0 V,
3.7 V, and 4.2 V on each coupon. Run the ramped brownout and reverse-input
checks once per coupon at 3.7 V as stated below.

## Procedure

1. **Preflight and initial ship state.** Set voltage with output off, enable the
   source, and observe for 10 s without pressing SW1. Pass: `V_SHIP_IN` follows
   the source, while `V_SHIP_ON_CTRL`, `V_SHIP_OUT`, and `VSYS` remain below
   0.20 V and the current limit does not engage.
2. **Pushbutton wake and startup.** Capture a single SW1 press. Pass: EN rises,
   `V_SHIP_OUT` follows, U3 ramps `VSYS` monotonically, no oscillation/restart
   occurs, and the 10 mA load is supplied. Record EN-to-output and VSYS 10-90%
   timing; no calculated timing is substituted for measurement.
3. **Hardware hold without MCU.** Leave J3 open and do not operate SW1/SW2 for
   10 minutes. Pass: all switched rails remain on continuously. This proves the
   hold is hardware-derived rather than MCU-derived.
4. **Normal MCU-initiated shutdown.** Briefly press SW1 while on and confirm
   `INT_N` asserts low. Within 2 s press SW2 (or momentarily shunt J3.1-2).
   Pass: Q2 pulls KILL low, EN drops after the controller sequence, and both
   switched rails fall below 0.20 V without restart.
5. **Open-drain KILL shutdown.** Wake, then press SW2 without an SW1 request.
   Pass: KILL is visibly low and the coupon turns off. Record whether behavior
   differs from step 4; any unsafe latch or automatic restart fails.
6. **Hung-firmware forced shutdown.** Wake, fit J3 shunt 2-3 so Q2 is forced
   off and KILL remains in its pulled-high failure state. Hold SW1 continuously.
   Pass: EN is forcibly released without KILL/MCU help after 3.6 s nominal.
   Acceptance window is 3.0 to 4.5 s from debounced PB assertion unless the
   production review adopts a tighter measured window. Remove the shunt.
7. **Repeated cycling.** Run 10 wake/forced-off cycles at each voltage. Use at
   least 1 s off time. Pass: 30/30 successful,
   with no missed wake, spontaneous wake, incomplete discharge, or thermal
   fault. This cycling replaces no previously accepted unrelated test.
8. **Brownout/low battery (3.7 V once per coupon).** At 3.7 V and 10 mA load, ramp down at 10 mV/s to
   2.5 V and back to 3.7 V; then repeat with 100 mV/ms steps in 0.1 V increments
   around the observed dropout/restart points. Pass: no chatter or damaging
   oscillation and output turns off/restarts cleanly. If U1 remains biased,
   automatic U3 recovery is expected; if U1 resets, a new wake is expected.
   Record which occurred and the actual thresholds. The separate 3.0 V run
   must start and sustain the 10 mA case.
9. **Configurable load/startup.** At each voltage, repeat startup with J5 fitted,
   then J6 fitted, then J7 fitted (one at a time). Pass: monotonic startup and no
   unintended latch-off. J6 is a characterization load, not a ship-current load.
10. **Immediate ship current.** Power down; open J2 and insert the uA meter HI
    at J2.1/LO at J2.2. Leave J3/J5-J7 open and J4 disconnected. Wake once and
    command shutdown with SW2. Wait 60 s without touching the board and record
    pack-terminal current and `TP_VBAT`. Pass: <=25.0 uA, stable or decreasing,
    with `V_SHIP_OUT` and `VSYS` below 0.20 V. Negative or implausibly low data
    requires a continuity/burden check and is not a pass.
11. **24-hour ship current.** Without disturbing connections, log at 1 min,
    10 min, 1 h, and 24 h. Pass: the 24 h value is <=25.0 uA and no logged
    sample after the 60 s settling point exceeds 25.0 uA. Record ambient range.
12. **Reverse-input containment (3.7 V once per coupon).** With the electronic load disconnected and
    current limit 5 mA, apply -4.2 V at J1 for 10 s. Pass: `V_SHIP_IN` magnitude
    remains below 0.20 V, no damage/heating occurs, and the coupon subsequently
    repeats steps 1, 2, and 10 at +3.7 V. Do this once per coupon.

## Formal pass/fail

PW-05 passes only if every mandatory cell in `PW-05-results.csv` passes for all
three coupons. The controlling storage criterion is pack-terminal current
`<=25.0 uA` after 60 s settling and at 24 h at all three voltages. Any assembly
failure is a coupon-level fail; two passing units cannot qualify a third.

Do not average leakage across coupons or voltages. Do not subtract instrument
offset without recording the zeroing method and raw value. A retest after
rework must identify the rework and retain the failed result.

## Physical-only unresolved questions

- Actual distribution and temperature dependence of total ship leakage,
  especially Q1 gate/drain leakage, U1 current, U2 off leakage, and board residue.
- Forced-off timing distribution with real capacitor tolerance/DC bias.
- Whether 3.0 V startup margin survives IC/resistor tolerances and load ramp.
- Actual TPS259470 startup, current-limit timer, brownout, and latch behavior.
- Meter burden/transient sensitivity and 24-hour drift.
- Assembly-to-assembly variation across coupons A/B/C.

No further software work can answer these items.
