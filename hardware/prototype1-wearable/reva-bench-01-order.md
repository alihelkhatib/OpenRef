# Rev A Bench 01 fabrication and assembly

The files in [bench-01](bench-01/) are for a first-article quote and CAM review.
The assembly is for conducted RF, dummy-load audio and a current-limited
bench supply. Pack, wearable enclosure and antenna work remain separate.

## Files for the quote

| File | Use |
|---|---|
| [Gerbers and drills](bench-01/openref-rev-a-bench-01-Gerbers.zip) | Four copper layers, both solder masks and legend layers, one outline, plated and nonplated Excellon |
| [SMT BOM](bench-01/openref-rev-a-bench-01-SMT-BOM.csv) and [CPL](bench-01/openref-rev-a-bench-01-CPL.csv) | Two-sided SMT population |
| [Full BOM](bench-01/openref-rev-a-bench-01-BOM.csv) | Initial SMT, manual work and components omitted for bring-up |
| [Stencil data](bench-01/openref-rev-a-bench-01-stencils.zip) | Separate top and bottom paste plots with first-pass omissions applied |
| [Pin 1 audit](bench-01/openref-rev-a-bench-01-pin1-audit.csv) | Pin 1, repeated pad 1 or diode cathode coordinates for checking the assembly preview |
| [Probe map](bench-01/openref-rev-a-bench-01-probe-map.csv) | Test point coordinates, board side and PCB net for bring-up |
| [IPC-D-356](bench-01/openref-rev-a-bench-01-netlist.d356) | Electrical test data derived from the board |
| [Manifest](bench-01/manifest.json) and [checksums](bench-01/SHA256SUMS) | Revision, input hashes, assembly counts and file integrity |

Keep Gerbers, drills and CPL in the common lower-left origin. CPL units
are mm and coordinates are from the top view, including bottom placements.
The CPL uses KiCad rotations. Match the vendor previews against the pin 1
audit after applying the supplier's part-specific rotations.
[JLCPCB BOM and placement workflow](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad)

## Checks completed

KiCad 10.0.5 reported zero ERC violations, DRC violations, unrouted
connections and schematic-to-board mismatches. The exported connectivity
agreed with the controlled pin map for 711 pins on 136 nets. There are
122 top and 50 bottom SMT placements. Every fitted reference appears
once in the CPL and once in the SMT BOM. All component footprints have
courtyards. The Gerber profile and CPL use the same checked origin.

The drill set has 436 plated 0.30 mm vias, three 0.85 mm plated wire
holes, four 1.00 mm plated header holes and four 2.20 mm nonplated
mounting holes. The 0.16 mm RF feed retains continuous In1.Cu ground.
The D501 copper pattern and split paste openings follow DQA0010A. U103
has a marked pin 1 and is included in the SMT population. SW1 and SW2
use the 4 mm row pitch, 3 mm inside pad gap and 8.6 mm outside span of
the J-lead KSC pattern. [C&K KSC2 datasheet](https://www.littelfuse.com/assetdocs/littelfuse-ck-tactile-ksc2-series-datasheet?assetguid=b361b219-03b0-4b9b-a135-817f5f3816b0)

## Quote settings and CAM review

- Use the 52 × 86 mm, nominal 1.6 mm, JLC04161H-3313 construction with
  1 oz outer and 0.5 oz inner copper. Lead-free ENIG and green mask are
  the proposed quote settings. For the 0.16 mm F.Cu RF line, preserve the
  In1.Cu reference and request the shop's 50 Ω impedance check and
  coupon report. Confirm any adjustment with the PCB source before release.
  [Published stackup](https://jlcpcb.com/impedance)
- Quote standard two-sided SMT. Request the assembler's panel rails,
  tooling holes and fiducials outside the unit outline. Ask for rail
  removal from delivered units. The unit is 52 mm wide, below the shop's
  70 mm standard assembly minimum. Ask the CAM team for a suitable panel
  or 10 mm rails on both long edges. Confirm 0.10 mm design clearance,
  0.30 mm through via drill, solder-mask registration and tenting in CAM.
  [JLCPCB rail and fiducial requirements](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order)
  [JLCPCB standard assembly dimensions](https://jlcpcb.com/capabilities/pcb-assembly-capabilities)
- Inspect orientation for U1, U2, U3, U103, U8, both TPS63900s, D501 and
  D601. Check exposed-pad paste, mask registration and the RF launch.
  Request inspection of hidden joints on the radio SiP and no-lead
  packages. Use a 100 µm stencil as the review starting point for the
  radio and D501. Confirm paste volume for U8 with the assembler.
  [FGM230 package requirements](cad/fgm230sb-footprint-requirements.md)
  [D501 package drawing](https://www.ti.com/lit/ds/symlink/tpd4e02b04.pdf)
- Confirm stock and package against every quoted MPN. The draft includes
  TI-reference-style magnetics with exact lands for L270/L290
  SRN3015TA-2R2M and L280 XFL4020-152MEC. Review alternate magnetics for
  footprint, current rating and saturation before accepting substitutions.
  Confirm capacitance under DC bias for regulator input/output MLCCs.
  [Bourns magnetics drawing](https://www.bourns.com/docs/Product-Datasheets/srn3015ta.pdf)
  [Coilcraft magnetics drawing](https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xfl/xfl4020/xfl4020-152/)
- The SMT BOM includes verified catalog IDs where available. Match
  the remaining rows by exact MPN in the quote. Verify the sourcing path
  for U2 and U3 first. The radio module has an LCSC listing and an
  alternate distributor listing. Ask the assembler if either part
  requires turnkey sourcing or consignment.
  [LCSC FGM230](https://www.lcsc.com/product-detail/C7191055.html)
  [DigiKey FGM230](https://www.digikey.com/en/products/detail/silicon-labs/FGM230SB27HGN3/16927925)
  [DigiKey TAC5111](https://www.digikey.com/en/products/detail/texas-instruments/TAC5111IRGER/26251203)

## First population

Keep R308 fitted to hold radio reset low. Omit R272, R274, R283, R284,
R292, R603 and R801 through first reflow. Keep these parts as rework
spares. R116 and R117 are fitted. J101 is a solder landing for bench
wires. Hand fit J501 if the headset breakout is needed. H1–H4 and TP pads
are board features. Do not populate a battery, motor, antenna or headset
on the assembled board.

Use the [bring-up plan](reva-audio-power-validation-plan.md) before
fitting each link. Initial operation uses manual rail enable points.
When ready for conducted RF, attach the terminated fixture, fit R801,
and remove R308 only for the controlled radio test.

## Rebuild

Run from the repository root with KiCad 10's bundled Python after
generating the schematic and board. The exporter runs ERC, DRC with
schematic comparison, a native netlist check and BOM-to-CPL checks.

```powershell
& H:/KiCad/bin/python.exe tools/export_reva_bench.py --output hardware/prototype1-wearable/bench-01
```

## Required before placing the order

Confirm quantity, spending limit and whether to purchase two-sided SMT
assembly or bare boards and stencils. The proposed first lot is **three
assembled boards**. Approve the supplier's quote, stock substitutions,
placement preview and CAM findings once available. Give explicit
authorization to place the order after that review. No order has been
submitted.
