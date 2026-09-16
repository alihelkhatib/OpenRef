# Rev-A Ship-Path Qualification Coupon

**Package ID:** OR-HW-020  
**Revision:** 0.1  
**Status:** Fabrication package; ship architecture remains provisional pending PW-05  
**Date:** 2026-09-15

This directory is the standalone qualification vehicle for the only material
Rev-A architectural change: the pack-side ship path. It does not change or
requalify RF, SPI, LC3, audio, or processor architecture.

The qualified path under test is:

```text
J1 pack -> J2 removable current link -> Q1 DMP2035U-7
        -> U2 TPS22919DCKR -> U3 TPS259470LRPWR -> J4 representative load

U1 LTC2955ITS8-1#TRMPBF controls U2 ON independently of firmware.
Q2 2N7002K-7 is the simulated MCU open-drain KILL output.
```

## Controlled deliverables

- `ship-path-coupon-schematic.md` and `ship-path-coupon-schematic.svg`:
  pin-level circuit definition, review drawing, and design calculations.
- `ship-path-coupon.kicad_pcb`: editable two-layer PCB source.
- `ship-path-coupon-bom.csv`: exact per-board and three-board procurement BOM.
- `assembly-notes.md`: fabrication, assembly, inspection, and current-link instructions.
- `PW-05-ship-path-qualification.md`: executable qualification procedure.
- `PW-05-results.csv`: blank result sheet covering coupons A/B/C and 3.0/3.7/4.2 V.
- `fab/`: Gerbers, Excellon drill, placement, board render, and DRC report generated
  from the PCB source.

The schematic is intentionally recorded as a reviewed pin/net table rather
than a drawing-only artifact; the PCB generator consumes the same net table.
Net names and component pins are therefore unambiguous even if a symbol is
rendered differently by a future CAD version.

## Build state

Three identical coupon assemblies are required and are serialized `A`, `B`,
and `C` at assembly. The coupon is fabrication-ready only when the generated
DRC report has no unwaived errors and the fabrication archive hash matches the
release manifest. Passing CAD checks does **not** qualify the ship path.

The ship architecture remains provisional until all three assemblies pass
PW-05, including pack-terminal current of no more than 25 uA both after settling
and after 24 hours at 3.0 V, 3.7 V, and 4.2 V.
