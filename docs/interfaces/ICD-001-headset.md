# OR-ICD-001: Headset Interface

**Revision:** 0.6
**Status:** Rev-A evaluation electrical baseline; top-exit M5 is explicitly provisional

## Purpose

Connect the wearable communication unit to an approved microphone and earpiece assembly.

## Required Behaviors

The interface shall:

- carry microphone input and listening audio;
- tolerate connection and disconnection while the unit is powered;
- prevent a connector fault from damaging the wearable unit;
- provide strain relief appropriate for running and collision-prone use;
- resist sweat and rain ingress in normal use;
- permit replacement of the headset as a wear item;
- support deterministic accessory compatibility;
- avoid user-accessible settings that can create unsafe listening levels.

## Rev A bench reference

Use the [EPOS/Sennheiser PC 2 CHAT](https://www.eposaudio.com/globalassets/__pim/products/pc-2-chat/0d87782b-a3a9-4bfd-bd5d-f62efa0614d4_11682_pc-2-chat_fact-sheet_en_original.pdf)
for initial bench evaluation. Its single 32 ohm earpiece and separate 3.5 mm
plugs suit the four-wire fixture. Field suitability remains open.

J501 pins 1 through 4 are MIC_P, MIC_RETURN, EAR_P and EAR_N respectively.
Use two electrically isolated sockets on a removable harness. Keep EAR_N
floating relative to mic return, chassis and grounded instruments. Reject
shared-return adapters. Map the actual plug contacts on an unpowered sample
before wiring. Leave unused contacts isolated. M5 contact numbering remains
independent of J501 and belongs on the removable harness drawing.

TP501–504 follow J501 order. R505 ties MIC_RETURN to board ground for
the passive electret fixture. Remove it before testing a separately referenced
source and verify its return path. C502/C503 couple MIC_P and MIC_RETURN
to U3 IN1P/IN1M at TP513/514. Verify the provisional 1 µF
values against the selected input impedance and low-frequency response.
Leave TP505 disconnected from bias until the
microphone wiring, allowable bias and current are confirmed. R501 provides
2.21 kohm in series and may be omitted for unbiased fixture work. TP506/507
and TP508/509 bracket the two 47 ohm output resistors before the mute stage.
U6 now selects grounded mute or the resistor outputs. D501 protects the
four harness conductors in the evaluation design. TP510, TP511 and TP512
expose V_CODEC, CODEC_MUTE_N and ground. TP515 exposes codec MICBIAS
separately from TP505. U12 connects the serial audio data path to the MCU.
U13 and U14 isolate codec control and IRQ. The voltage supervisor and
the MCU request control mute. Enable codec power at TP290 for bench
tests. Start with a 32 ohm dummy load. Recheck
impedance, bias, fault thresholds and acoustic calibration for each headset
change before human use.

## Rev-A Evaluation Selection

- `TAC5111IRGER` mono codec, with `TAC5112IRGER` as a reviewed functional
  alternate rather than a drop-in qualification;
- 2.5 V microphone bias through `ERJ-2RKF2211X` (2.21 kohm, 1%);
- `TS5A22364DGSR` independent fail-safe output mute;
- `ERJ-2RKF47R0X` in each differential output leg as the initial physical
  electrical ceiling;
- `TPD4E02B04DQAR` connector ESD protection;
- top-face `M5-04PFFP-SF7001` four-contact sealed evaluation connector, with MIC+,
  microphone return, earpiece+, and earpiece-; shell is reserved for the
  reviewed chassis/shield connection.

Presence and fault classification use protected microphone-bias sensing. The
connector, cable exit, strain relief, headset impedance/sensitivity,
waterproofing, and acoustic limit remain named external/measurement inputs in
OR-HW-016. Selection permits rev-A capture and fixture orders, not production
qualification. The M5 connector must not be treated as frozen before mechanical
fit, sweat/wet leakage, mating-cycle, cable strain/side-load, and approved
headset compatibility tests pass.

## Prototype 1 Electrical Baseline

Prototype 1 uses a monaural analog headset with an electret microphone and one
earpiece. Keeping conversion inside the sealed wearable makes the headset a
passive, replaceable wear item and avoids putting an exposed digital bus in the
cable.

The custom electronics shall provide:

- current-limited, filtered microphone bias with open/short detection;
- AC-coupled differential or pseudo-differential microphone capture;
- input ESD protection and RF filtering at the connector boundary;
- a codec/headphone path rated for the approved minimum earpiece impedance;
- click/pop-controlled insertion, removal, mute, startup, and shutdown;
- a hardware output-gain ceiling that firmware cannot exceed;
- the block limiter and cumulative clipping diagnostics defined by the audio
  pipeline;
- the safe-boot, bounded-step, independent-mute, and no-rebound behavior defined
  by `OR-AUD-006`;
- series-impedance and measurement footprints for safe bring-up into a dummy
  load before human listening;
- an optional passive identification resistance, isolated from the audio path.

The four named analog conductors and safety behaviors are fixed for rev-A. The
M5 mechanical connector choice is not. Electrical starting values
remain tunable only through controlled schematic options. Representative
headset population, wet-fault thresholds, acoustic ceiling, and safe-output
measurements must pass OR-HW-018 before values are promoted or human listening
is permitted.

## Accessory Fault Classification

The portable accessory monitor classifies connector disconnected, microphone
short, microphone open, sensor fault, and normal operation from a digital
connector indication plus microphone-bias sense voltage. Short-entry,
short-exit, open-exit, and open-entry thresholds are separately configured to
provide hysteresis. A configurable number of consecutive samples confirms a
reported state transition and prevents noisy boundary measurements from
chattering diagnostics or status.

Safety actions do not wait for state confirmation. Any raw disconnected,
open/short, or invalid measurement immediately mutes local transmission. A
disconnected connector or invalid sensing path also immediately requests
playback mute for pop/noise containment. Confirmed transitions are logged as
`OPENREF_EVENT_ACCESSORY_STATE` and feed the accessory alert in `OR-ICD-004`.

`firmware/system/common/openref_accessory_monitor.h/.c` implements this policy.
Thresholds and sampling interval must be derived from the selected bias circuit,
approved headset population, temperature range, wet contamination tests, and
ADC error budget; the example unit tests are not production calibration values.
