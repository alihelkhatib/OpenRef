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

Sheet 05 includes the harness and passive test sections from
`tools/reva_headset.py`. Sheet 01 connects seven local interfaces through
`tools/reva_power.py`. Sheet 06 SW2 now connects to the sheet 01 button
filter through POWER_BUTTON_N and GND on the root sheet. The existing
KSC6xxJ switch envelope needs verification against the intended KSC222JLFS.
KiCad ERC reports 42 `label_dangling` errors. Those errors are the executable
work list, not waivers and not a passing ERC result. Any other ERC class is an
unexpected regression.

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

## Capture Sequence

1. Complete sheet 01 with the downstream eFuse, system switch and pack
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
