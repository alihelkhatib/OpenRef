# OR-HW-020 Fabrication Readiness

**Revision:** 0.1  
**Date:** 2026-09-16  
**Coupon fabrication disposition:** READY TO ORDER THREE ASSEMBLIES  
**Rev-A incorporation disposition:** BLOCKED PENDING PW-05

## Release evidence

- Controlled schematic/net definition and review drawing are present.
- Editable two-layer KiCad PCB source is present.
- KiCad 10.0.5 strict DRC reports zero errors, zero unconnected pads, and zero
  footprint errors in `fab/ship-path-coupon-drc-errors.txt`.
- Gerber X2, Excellon drill, Gerber job, placement CSV, drill map, and a visual
  top render were regenerated from the checked-in PCB.
- `fab/OR-HW-020-REV01-fabrication.zip` is the orderable board archive; verify
  its SHA-256 against `fab/SHA256SUMS.txt` before upload.
- The BOM gives per-coupon, three-coupon, and spare-inclusive order quantities.
- PW-05 and the complete A/B/C by voltage/test results sheet are present.

The full DRC report retains non-electrical silkscreen-overlap warnings caused
by the intentionally dense test-fixture annotation and one warning that the
script-generated U3 footprint is not registered in the user's global library.
The strict report proves there are no copper, connectivity, hole, footprint,
or courtyard errors. U3 lands are embedded in the board and do not rely on the
global library at fabrication time.

## Physical work now required

Order five bare boards and enough parts for three assembled coupons using the
released archive and BOM. Assemble/serialize A, B, and C, inspect them using
`assembly-notes.md`, and execute PW-05. No headset, pack mechanical sample,
radio board, processor board, firmware build, or RF fixture is needed for this
coupon gate; a calibrated 3.0/3.7/4.2 V source is the pack surrogate.

## Final Rev-A statement

**Ship path remains blocked.** No electrical failure has been observed because
physical coupons do not yet exist; the exact missing gate is measured
pack-terminal current `<=25.0 uA` after 60 seconds and at 24 hours for every
coupon A/B/C at 3.0 V, 3.7 V, and 4.2 V, together with all PW-05 sequencing,
forced-off, cycling, startup, and brownout passes. The ship path is ready for
incorporation into Rev A only after those measurements pass without averaging
or waiver.
