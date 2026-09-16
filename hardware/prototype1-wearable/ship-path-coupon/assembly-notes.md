# Ship-Path Coupon Fabrication and Assembly Notes

## Fabrication

- Two layers, 1.6 mm FR-4, 1 oz finished copper, lead-free HASL or ENIG.
- Minimum track/space 0.20/0.15 mm; minimum finished drill 0.30 mm.
- Released outline is approximately 315.35 x 138.05 mm. This is a bench
  fixture layout with generous probe/routing access, not the wearable outline.
- Board outline and four M3 mounting holes are in the PCB source.
- Do not substitute the RPW footprint: U3 is the TI `RPW0010A` 2 x 2 mm,
  0.5 mm-pitch VQFN-HR package.
- Assemble three electrically identical boards and mark the silkscreen serial
  box `A`, `B`, or `C` with permanent ink.

## Assembly order

1. Inspect the bare boards for shorts, opens, solder-mask registration, and
   the absence of any copper bypass around J2.
2. Place U3 first under magnification, then U1/U2/Q1/Q2 and the 0603 passives.
3. Install remaining passives, switches, headers, terminals, and test loops.
4. Clean flux thoroughly around J1/J2/Q1/U1/U2 and allow the board to dry for
   at least 12 hours before leakage testing. Flux residue can dominate a 25 uA
   limit.
5. Fit the J2 shunt for ordinary startup tests. Leave J3 open unless a named
   fault state is being applied. Leave J5-J7 open initially.

## Unpowered inspection

- Verify Q1 pin 3 faces the pack/current link and pin 2 faces `V_SHIP_IN`.
- Verify U1 is the `-1` active-high-EN variant, not LTC2955-2.
- Verify U3 top mark and pin-1 orientation before reflow.
- With J2 removed, confirm resistance from J2.1 to J2.2 is open at the meter's
  highest range. Any alternate path is a build defect.
- Check no power rail is shorted to GND. Record resistance and meter identity.

## First power

Use a floating, current-limited bench supply at 3.0 V, 20 mA limit, with J5-J7
open and the external load disconnected. Connect supply positive to J1.1 and
negative to J1.2. If input current immediately reaches the limit, disconnect;
do not increase the limit. Follow PW-05 after this smoke check.

## Pack-current measurement link

J2 is the sole series connection between the source terminal and the coupon.
For microamp measurement, power down, remove its shunt, connect SMU/ammeter HI
to J2.1 and LO to J2.2, then power up. Use a separate oscilloscope probe at
`TP_VBAT` to detect burden-voltage errors. Do not move the meter range while
the coupon is on; autoranging transients can wake or brown out the circuit.
