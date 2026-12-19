# Prototype 1 Wearable Integration Baseline

**Document ID:** OR-HW-010  
**Revision:** 0.2  
**Status:** Provisional Rev-A layout and handling-mockup baseline

## Purpose

Define the mechanical boundaries that must be settled before the PCB outline,
antenna placement, connector footprints, and enclosure can be released. The
machine-readable authority is
`hardware/prototype1-wearable/wearable-mechanical-contract.json` (OR-HW-009).

The contract now authorizes a provisional 55 x 90 x 25 mm vertical body,
battery-behind-PCB arrangement, top headset exit, lower antenna region, and
outboard-side PTT for Rev-A fit work. These values permit placement and a 1:1
handling mockup; they are not mechanical-release evidence.

The parameterized mockup is in
`mechanical/prototype1-reva/`. It deliberately omits the clip and uses a
part-number-derived battery proxy so those assumptions cannot be mistaken for
measured purchased-part geometry.

## Fixed Constraints

- The antenna volume excludes the battery, headset cable, debug access,
  switching-power loop, and haptic actuator.
- The analog-audio region excludes switching, haptic, and high-edge-rate
  digital routing.
- The removable pack is polarized, independently retained, sealed at its
  boundary, and charged outside the wearable.
- Headset cable load is transferred into enclosure strain relief rather than
  the PCB solder joint.
- User controls remain sealed and require wet-hand, glove, motion, and
  accidental-activation testing.
- Debug and production-test contacts remain fixture-accessible in the service
  configuration but inaccessible to the wearer.
- Normal and foreseeable damaged configurations may not expose sharp edges or
  allow the battery to become a projectile.

## Required Physical Decisions for Release

Before mechanical release, replace the provisional inputs with measured pack
and connector geometry, select antenna and body clearance, decide clip side and
handedness, define clothing/belt range and retention/breakaway behavior, and
close control force/guarding, gasket, fastener, vent, material, drop, and
sealing decisions using representative body-worn articles.

Run:

```text
python tools/validate_wearable_mechanical_contract.py \
  hardware/prototype1-wearable/wearable-mechanical-contract.json \
  --require-release
```

Without `--require-release`, the tool validates that the incomplete baseline is
safe and internally consistent while listing the genuine physical-input
blockers. Strict mode fails until every decision is populated.

Generate the current handling article with:

```text
python tools/generate_reva_enclosure_mockup.py
```

## Verification Required After Integration

The final assembly must produce AV-015 rain/sweat/mud, AV-016 drop and battery
retention, AV-017 wet/glove controls, AV-018 headset fault/wet leakage, AV-019
listening-level, and AV-036 mount/strain-relief/damaged-edge evidence. Passing a
bare-PCB electrical test cannot substitute for these enclosure-level tests.

## Revision History

| Revision | Date | Change |
|---|---|---|
| 0.1 | Initial | Established the controlled mechanical interface and release gates. |
| 0.2 | 2026-12-19 | Recorded the provisional Rev-A physical baseline and linked the parameterized 1:1 handling mockup without closing physical evidence gates. |
