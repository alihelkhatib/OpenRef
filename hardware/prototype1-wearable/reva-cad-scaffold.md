# Prototype 1 Rev-A CAD Scaffold

**Document ID:** OR-HW-021  
**Revision:** 1  
**Status:** Bench 01 quote candidate. Order approval and supplier CAM review pending.  
**Date:** 2026-12-19

## Purpose

The top-level `kicad/` project now contains the first physical Rev-A board
scaffold rather than an empty PCB. It establishes a provisional 52 x 86 mm
board inside the 55 x 90 mm enclosure envelope, marks the required placement
zones, and places the selected radio module, audio processor, codec, domain
isolators, primary regulators, and control-switch package envelopes.

The generator links captured footprints by schematic instance path and library
ID. Run `kicad-cli pcb drc --schematic-parity kicad/kicad.kicad_pcb` to
check assignments including isolated no-connect pins. Bare test pads and the
J101 solder landing are excluded from the component BOM. Track the removable
harness separately in the assembly list.
H1–H4 are board-only mechanical holes and are excluded from the
schematic comparison. They remain part of the provisional drill layout.

Sheet 05 has local routing for J501, D501, U6, C501–503, R501–505 and TP501–514. See
[ICD-001](../../docs/interfaces/ICD-001-headset.md) for the fixture mapping.
Sheet 01 carries the coupon reverse FET, LTC2955-1, TPS22919, KILL FET,
pulls and capacitors with local routing. TP101 through TP109
expose battery input, local ground, polarized input, enable, switched output,
KILL, interrupt, KILL gate and button respectively. U102 pin 4 stays open.
The controller and FET symbols use passive pin blocks, so ERC cannot check
pin direction. U204 and C204 occupy the old U9 reservation. TP204 carries
the inverted interrupt on the always-on side. Current paths need
width, via, transient and thermal review before energizing. U103 uses the
coupon RPW0010A footprint in OpenRef.pretty. TP110 exposes VSYS_BLOCKED
and TP111 exposes FLT_N. Confirm divider thresholds, fault behavior, ILM
and startup timing on the integrated board.

U104 is the second TPS22919DCKR (SC70-6). QOD is open for evaluation.
U203 captures the rising edge at TP202 and UV_OK clears it when low.
U202 gates the request with U203 Q. R202 biases the request low.
R115 pulls down SYSTEM_EN when U202 is high impedance. TP112 monitors
enable. R116 and R117 are removable 0 ohm links to TP113 (VSYS_SWITCHED)
and TP114 (V_ALWAYS_ON). Verify link current ratings and inrush before use.
U9 and U7 occupy the strip below U1 at Y=79.5 mm. Their input comes from
VSYS_SWITCHED. Output links feed U6 and the translator B supplies. Review
switch loops, ground returns, long codec feed impedance and RF coupling
before wearable release. Bench 01 uses the Bourns SRN3015TA land pattern
at L270/L290 and 0805 regulator bulk capacitors.
The local DSK0010A pattern follows [TI drawing 4218903/C](https://www.ti.com/lit/ds/symlink/tps63900.pdf)
with 0.60 × 0.25 mm perimeter pads, 2.30 mm row spacing and two 1.13 × 0.89 mm
paste openings over the exposed pad. Optional vias are omitted for this study.
Verify saturation current, effective capacitance under bias, stencil thickness,
mask expansion and thermal performance before fabrication.

U8 occupies (59, 80) mm. The custom RNM0015A pattern uses paired copper
lands for VIN and VOUT and separate mask and paste openings on pads 7–13.
Inspect the plotted layers against TI drawing 4222000/B and confirm
registration with the assembler. L280 uses the Coilcraft XFL4020 land
pattern, with a marking at pad 1 for the short-winding end. Confirm
inductor saturation, switching loop area, feedback noise, loaded droop and
heat next to the battery. In2.Cu carries the switched feed and audio output.
SW2 moved from (67, 74) to (67, 70.5) mm. Use the new centre for the
recessed power plunger study. SW1 stays at (67, 46) mm.

Sheet 07 includes local translator breakout routing. The U1 footprint moved
0.75 mm left for fixture access. U1 has rear-side bypass capacitors
and fixture pads, plus an In2.Cu V_AUDIO plane. Confirm rear component
height and probe access with the battery removed. U3 has local supply bypass,
mixed-signal fixture access and routed analog connections to the headset
network. Review the reference bypass loops and analog pair symmetry with
the final stackup. U12 provides the rear-side SAI translation. Verify
both power-off cases and BCLK/data timing at the connected fixture pads.
U13 and U14 are rear-side control interfaces near the left edge. U15–U17 sit near the mute network. TP523 is the rear-side rail-good probe near the STM32. Check
I²C rise and fall times and IRQ response at the enclosed-board test pads.
In1.Cu
extends under U2 and the conducted port to Y=101.5 mm between X=24 and
49 mm. In2.Cu carries distribution and signal escapes. The radio layout
uses NumPy in KiCad Python. Check the bus lengths, layer changes and
return continuity before setting SPI speed. Check the placement of vias
under U2 with the assembly house. Keep R308 fitted to hold reset until
the fixture is reviewed. U205 and C205 sit near U2 and monitor V_RADIO.

J801 is the conducted RF destination. R801 disconnects the port. Both
segments are straight 0.16 mm F.Cu microstrip over the In1.Cu ground plane.
The KiCad rules enforce width, layer and absence of signal vias.

The bench board uses JLC04161H-3313 at nominal 1.6 mm, with 35 µm outer
copper, 15.2 µm inner copper, 99.4 µm 3313 prepreg above and below the
core, and a 1.265 mm core. Preserve that build in the fabrication request.
[Published JLCPCB stackup](https://jlcpcb.com/impedance)

A 2D electrostatic cross-section model gives 49.5–50.0 Ω at 0.16 mm on
1.75 and 2.50 µm grids. It uses prepreg Dk 4.1, mask Dk 3.8 and a
17.8 µm difference between top and base trace width. The calculation
covers the uniform line. Verify the fabricated width with the board
house and measure the assembled U.FL and resistor launch. Keep the
eventual antenna matching network on an exclusive selection path.
[JLCPCB calculation parameters](https://jlcpcb.com/help/article/user-guide-to-the-jlcpcb-impedance-calculator)
Reproduce the calculation with `python tools/model_reva_rf_feed.py`
in an environment with NumPy and SciPy.

The haptic test branch stays at the right edge below SW1. Route HAPTIC_EN
from the radio to U11 and keep In1.Cu as the return reference. U10, R603,
D601 and TP602/603 form the switched load path. Locate the actuator and
its cable using the final enclosure mockup.
U7 and U9 have ground stitching outside the exposed pads. Review the stack,
return continuity and signal integrity before any high-speed test. U6 selects
grounded mute or the U3 DAC output through the series resistors.
The [Bench 01 package](reva-bench-01-order.md) contains Gerbers, assembly
outputs and quote settings for a supervised bench build.

Regenerate it with KiCad 10's bundled Python (replace the example install
path for the local machine):

```powershell
& "C:\Program Files\KiCad\10.0\bin\python.exe" tools\generate_reva_cad_scaffold.py
```

Verify that the generated board and its release guardrails remain coherent:

```powershell
python tools\validate_reva_cad_scaffold.py
H:\KiCad\bin\kicad-cli.exe pcb drc kicad\kicad.kicad_pcb
```

The machine-readable release state and blocker list are in
`reva-cad-scaffold.json`.

## Coupon Disposition

For continuation into v1 development, the product owner has directed the team
to assume the OR-HW-020 ship-path coupon was completely successful. This is
program authority to carry the selected ship architecture into the full-board
schematic. It is not a measured PW-05 result, does not alter the coupon CSV,
and must remain distinguishable from repository bench evidence.

## Placement Rules Encoded

- headset entry and ESD are at the top edge;
- codec and analog audio occupy a top-side quiet zone;
- STM32H563 and both domain isolators are central;
- FGM230 is adjacent to the lower RF/antenna region;
- the antenna region is separated from the rear battery shadow and switching
  power;
- PTT and power switches sit on the outboard long edge. SW1 closes TP601
  to the ground return. The signal trace ends at TP601 pending GPIO assignment.
- four provisional M2 mechanical holes preserve enclosure/fixture options.

The rear battery outline and antenna region are drawings, not final keepouts.
The board generator reads the handling model's centered 35 x 41 mm battery
proxy and 28 mm PTT offset. The proxy ends at board drawing Y=83.5 mm,
leaving 2.5 mm to the RF study area at Y=86 mm. This allowance excludes
lead bends, the connector, retention and pack tolerance. Obtain the lot
drawing or measure the protected pack before fixing the harness route.
SW1 is a top-actuated envelope. Side actuation still needs a plunger
mechanism or a revised switch. U6 moved clear of its courtyard.
They require physical pack and body-worn evidence before the board edge or
antenna implementation freezes.

## Wearable Release Gate

Before this design can progress from the Bench 01 first article to a
wearable build:

1. capture and review all eight OR-HW-005 schematic sheets, including the
   vendor reference passives, clocks, magnetics, decoupling, safe-state pulls,
   and tuning footprints;
2. import schematic connectivity and assign every approved footprint;
3. close or explicitly disposition the battery interconnect, headset
   panel/PCB interface, antenna/match, haptic, and LED-driver selections;
4. obtain a CM-reviewed stackup and encode impedance/net-class rules;
5. route the board and pass ERC/DRC plus independent schematic, layout, DFM,
   assembly, and safety reviews;
6. release revisioned BOM, centroid, drawings, Gerbers, drills, source archive,
   and checksums only after those reviews.

Use the order package for the electrically limited first article and the
validation plan to record actual behavior.
