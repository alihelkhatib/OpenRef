# Prototype 1 Rev-A Schematic Interface Scaffold

**Document ID:** OR-HW-022  
**Revision:** 1  
**Status:** Hierarchical interface scaffold; not a fabrication release  
**Date:** 2026-12-19

## Purpose

The top-level KiCad schematic now instantiates the eight controlled OR-HW-005
sheets and exposes every inter-sheet signal and power boundary derivable from
OR-HW-005 and OR-HW-008. This replaces the empty schematic with a native KiCad
hierarchy that can be populated sheet by sheet.

Sheet 05 includes a removable microphone ground link and paired AC coupling
to IN1P/IN1M test pads. The harness and passive test sections come from
`tools/reva_headset.py`. Sheet 01 connects eleven contract interfaces locally through
`tools/reva_power.py`. Sheet 06 SW2 now connects to the sheet 01 button
filter through POWER_BUTTON_N and GND on the root sheet. The existing
KSC6xxJ switch envelope needs verification against the intended KSC222JLFS.
Sheet 02 receives V_ALWAYS_ON and GND. U201 uses the
[TPS3840 DBV pinout](https://www.ti.com/lit/ds/symlink/tps3840.pdf).
MR and CT are open for the initial minimum-delay study. R201 pulls UV_OK
up to the always-on supply. Monitor TP201 and verify threshold, startup,
delay and load sag before connecting safety logic. UV_OK alone does not
implement a shutdown latch. U202 [SN74LVC1G08DCKR](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf)
drives SYSTEM_EN from RUN_ARMED AND RUN_REQUEST. R202 defaults the request low.
U203 [SN74LVC1G74DCUR](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf)
clocks a high D on the rising request edge. UV_OK low asynchronously clears Q.
With a current-limited bench supply and runtime loads disconnected, monitor
TP201, TP112 and TP113. Confirm TP112 stays low with TP202 open, then
apply a clean rail-referenced rising edge at TP202 after reset recovery.
Verify loss of UV_OK drops SYSTEM_EN. Keep the request high through
voltage recovery and verify no restart until a new low-to-high transition.
Check request removal shuts off U104. Do not drive TP112 externally.
Scope slow ramps, cold start, short dips and edges near reset release.
The edge interlock assumes valid supply and timing. The autonomous request
source and complete fault handling remain pending.
Sheet 07 uses the [SN74AXC4T245 PW pin map](https://www.ti.com/lit/ds/symlink/sn74axc4t245.pdf).
U4 drives radio B to audio A. U5 drives audio A to radio B with the
unused input grounded and its output open. R701 and R702 pull both OE
groups high on their respective parts. TP720 and TP721 monitor these
disabled defaults. C701–704 bypass both supplies. TP701–708 expose U4
and TP709–711 plus TP713–715 expose U5. Processor pads, source termination,
domain-local idle pulls and enable sequencing remain open. Preserve the
distinct A/B nets when replacing the root processor-link placeholders.
Sheet 06 adds SW1 and TP601 on local PTT_N. Check continuity between
TP601 and TP512 with power removed, open at rest and closed when pressed.
The processor input, pull-up and debounce remain pending. Keep this contact
separate from the power button.

On sheet 05, [U6](https://www.ti.com/lit/ds/symlink/ts5a22364.pdf)
connects both earpiece leads to ground when powered with both controls low.
R504 holds the shared control low. Check unpowered behavior separately.
[D501](https://www.ti.com/lit/ds/symlink/tpd4e02b04.pdf) uses external
flow-through copper with pins 3 and 8 grounded. Verify the USON land
pattern, return inductance and surge performance before release.
U7 and U9 follow [TPS63900 tables 7-2 and 7-3](https://www.ti.com/lit/ds/symlink/tps63900.pdf).
EN has its own pulled-down bench request. SEL stays low and selects 3.3 V
via 16.2 kΩ at CFG3. CFG1 at 36.5 kΩ and grounded CFG2 also program 3.3 V
for the alternate selection and leave the programmable input current limit
disabled. Fit R274 and R284 to start their respective radio and audio
regulators when the supervised runtime switch brings up VSYS_SWITCHED.
Omit either 10 kΩ resistor for separate bench enable injection at TP270
or TP280. The 100 kΩ pull-downs hold the enables low with the links
removed. The links support bench startup. They bypass idle power policy.

| Rail | Enable | Removable link | Load-side probe |
|---|---|---|---|
| V_RADIO | TP270 | R272 | TP271 |
| V_CODEC | TP290 | R292 | TP291 |

First test with links omitted and a current-limited supply. Scope each
converter at its output capacitor, confirm default off and measure startup,
load-step response and shutdown. Check the far-end voltage with links fitted.
Enable sequencing and independent power-good feedback remain open.

U8 supplies the audio processor domain. The [TPS63070 design tables](https://www.ti.com/lit/ds/symlink/tps63070.pdf)
specify 470 kΩ over 150 kΩ for nominal 3.3 V. PS/SYNC and VSEL are low
for forced PWM and a fixed set point. FB2 is open. TP280 drives AUDIO_EN
against R282. Remove R283 to scope the unloaded output at C284, then
measure loaded voltage at TP281. TP282 exposes open-drain PG for an
external pull-up to a compatible powered rail. Never infer power-good from
a floating test point. U8 does not provide codec rail feedback.

Sheet 02 owns R117 at the VSYS_BLOCKED to V_ALWAYS_ON boundary and the
Q102 shutdown driver. TP108 is an active-high gate request with R106
holding it low. TP106 is the active-low controller input. The pull-up
holds it high when V_SHIP_ON is valid and Q102 is off. Check the forced-off
path independently of firmware. [U204](https://www.ti.com/lit/ds/symlink/sn74lvc1g14.pdf)
inverts SHIP_INT_N to a positive request at TP204. Compare TP107 and TP204
while V_ALWAYS_ON is valid. Check for false pulses during supply ramps.
TP204 remains a monitor pending the shutdown policy circuit.

Sheet 03 routes U2 to the B side of U4/U5 on sheet 07. The logical bus
names acquire a B suffix across this boundary to keep both domains separate.
R301 and R302 are provisional 33 Ω source resistors on clock and COPI.
C301/C302 bypass pins 25/26. Pins 18/24 remain reserved. Other no-connect
markers on U2 describe unused pins for this bench population only. Restore
the allocated control, status, wake and sensing functions before wearable use.
The footprint pin numbers come from OR-HW-006. The schematic still uses
passive blocks, so compare direction and safe state independently.

| Test points | Signals in order |
|---|---|
| TP301–306 | Reset, SWCLK, SWDIO, SWO, UART TX, UART RX |
| TP307–310 | PTI frame, PTI data, V_RADIO, ground |
| TP311–313 | Haptic enable, TX start, schedule marker |

R308 holds RESETn low for assembly. U205 monitors V_RADIO and drives
RESETn low on undervoltage. Its open-drain output releases to the module's
internal pull-up. With RF inhibited, remove R308 and scope TP301 and
TP309 through startup, a supply dip and shutdown. Never drive RESETn high
from the fixture. [TPS3840 datasheet](https://www.ti.com/lit/ds/symlink/tps3840.pdf)
Sheet 08
provides a conducted connector only. Maintain RF inhibit for digital testing.

Sheet 04 routes U1 power, debug and the isolated A side of the link.
Its LDO supply scheme follows figures 10 and 22 of DS14258. Pins 70 and
142 share VCAP and each has a local 2.2 µF capacitor. Use the internal
oscillator for initial debug. The crystal networks remain open. Codec,
gauge and timing signals have fixture pads pending downstream circuits.
Start with U4/U5 disabled and verify V_AUDIO, VCAP, BOOT0, reset, SWD
and a fixture UART exchange before enabling the processor link.
[STM32H563 datasheet](https://www.st.com/resource/en/datasheet/stm32h563zi.pdf)

U3 connects IN1P/IN1M to the microphone coupling capacitors and
OUT1P/OUT1M to the differential earpiece mute network. AVDD and IOVDD
share V_CODEC. ADDR is grounded. TP515 is MICBIAS and TP505 is the separate
connector bias injection point. Fit an external jumper only after checking
bias and microphone DC conditions. TP516–522 expose BCLK, FSYNC, DOUT,
DIN, SCL, SDA and IRQ, in that order. U12 connects STM32 SAI clock, frame,
and transmit data to U3 and returns codec DOUT to the STM32. The two
domains supply their own side of U12. Use BCLK as the codec clock source
for this fixture population. Drive TP516–519 externally only with the
corresponding translator output isolated. U13 buffers I²C with 4.7 kΩ
pull-ups on the MCU side and an internal current source on the codec side.
Keep external pull-ups off TP520 and TP521. U14 isolates the codec IRQ,
and R508 holds the MCU input high if either rail is absent.
U15 senses the post-link V_CODEC rail. Its nominal 3.0 V threshold drives
U16 rail-good feedback to STM32 PC1 at TP523. R511 holds the feedback
low when U16 is high impedance. U16 also translates the PD1 playback
request. R510 defaults that request low. U17 requires both the request
and valid V_CODEC before releasing the mute. U6 retains its pull-down.
With a dummy load, verify mute through cold start, rail sag, codec link
removal and MCU reset. Codec power enable still uses TP290.
PD0 remains a fixture signal.
[TAC5111 datasheet](https://www.ti.com/lit/ds/symlink/tac5111.pdf)
[TXU0304 datasheet](https://www.ti.com/lit/ds/symlink/txu0304.pdf)
[TCA9800 datasheet](https://www.ti.com/lit/ds/symlink/tca9800.pdf)

Sheet 06 routes HAPTIC_EN through U11 from V_RADIO to the switched input
supply domain. R602 and R601 hold the input and switch command low.
U10 switches VSYS_SWITCHED through removable link R603 to TP602. D601
provides the flyback path to TP603 ground. The fixture output follows the
switched supply voltage. Use a current-limited resistive load first, then
verify flyback and inrush with a rated actuator. The actuator voltage,
enclosure mount and vibration performance need physical validation.
[TXU0101 datasheet](https://www.ti.com/lit/ds/symlink/txu0101.pdf)
[TPS22919 datasheet](https://www.ti.com/lit/ds/symlink/tps22919.pdf)

KiCad ERC reports zero open hierarchical boundaries for the captured
evaluation circuit. The board still requires first-article measurements.

The machine-readable state is in `reva-schematic-scaffold.json`. Its validator
binds the hierarchy to SHA-256 digests of the two controlling contracts,
compares every sheet interface, and prevents the scaffold from being silently
marked fabrication-ready.

## Regeneration and Validation

```powershell
.\.venv\Scripts\python.exe tools\generate_reva_schematic_scaffold.py --kicad-cli H:\KiCad\bin\kicad-cli.exe
H:\KiCad\bin\kicad-cli.exe sch erc --severity-all -o artifacts\local\reva-schematic-erc.rpt kicad\kicad.kicad_sch
.\.venv\Scripts\python.exe tools\validate_reva_schematic_scaffold.py --erc-report artifacts\local\reva-schematic-erc.rpt
```

Replace the KiCad executable path for the local installation. Generated UUIDs
are stable, so identical contracts produce byte-identical schematic sources
after normalization with the same KiCad version.

Export the schematic with `kicad-cli sch export netlist --format kicadxml -o artifacts/local/p.xml kicad/kicad.kicad_sch`.
Run `python tools/check_reva_export.py artifacts/local/p.xml` and the PCB
pad tests together to check the captured pins against the shared pin map.
Unpopulated placement envelopes remain outside this comparison.

## Capture Sequence

1. Complete sheet 01 with the polarized pack
   interconnect. Repeat the assumed-successful coupon cases on the integrated
   board; the planning assumption is not coupon evidence.
2. Populate sheet 02 with always-on supervision, domain regulators, sequencing,
   current links, and test points.
3. Populate sheets 03 and 04 from the controlled FGM230 and STM32H563 pin maps.
4. Populate sheet 07 isolation and fixture access before enabling either
   processor domain.
5. Populate sheet 05 only after the codec reference design and headset boundary
   are reviewed; keep the independent mute and ceiling visible.
6. Populate sheet 06 around mechanically approved controls and sheet 08 around
   the selected antenna/reference layout.

A boundary is removed only when component pins, safe-state bias, test access,
power ownership, footprints, and purchasing identity are captured and reviewed.

## Release Gate

Fabrication remains prohibited until all open boundaries are replaced by
reviewed circuitry, ERC has no unexplained violations, all symbols and
footprints are independently checked, PCB connectivity imports cleanly, and
the remaining battery, headset, antenna, haptic, LED, stackup, DFM, assembly,
and safety inputs are dispositioned.
