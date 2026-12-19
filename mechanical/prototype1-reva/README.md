# Prototype 1 Rev-A Handling Mockup

**Document ID:** OR-MEC-001  
**Revision:** 1  
**Status:** Provisional 1:1 fit check; not a tooling release

This parameterized OpenSCAD model turns the current mechanical assumptions into
a printable handling article. It represents the 55 x 90 x 25 mm maximum body,
52 x 86 mm PCB, battery planning proxy, top cable exit, side PTT, and guarded
secondary-control openings.

Generate the model from the repository root:

```powershell
python tools/generate_reva_enclosure_mockup.py
```

Then open `prototype1-reva-mockup.scad` in OpenSCAD and export an STL. The
model contains a removable rear cover and component proxies so board/battery
stack-up can be inspected. Component proxies appear only in preview. STL export
includes the shell and a loose lid. The shell reserves the lid thickness within
the 25 mm depth. The clip is intentionally absent.

The model is suitable for a 1:1 size, handedness, cable-routing, and control
conversation. It is not evidence of fit, comfort, sealing, retention, antenna
performance, drop safety, or manufacturability. Update the JSON only from
measured parts or a recorded product decision; regenerate rather than editing
the SCAD output manually.
