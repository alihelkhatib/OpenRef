#!/usr/bin/env python3
"""Generate the non-production Prototype 1 Rev-A OpenSCAD handling mockup."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "mechanical/prototype1-reva/mockup-parameters.json"
DEFAULT_OUTPUT = ROOT / "mechanical/prototype1-reva/prototype1-reva-mockup.scad"


def validate(data: dict) -> list[str]:
    errors: list[str] = []
    if data.get("document_id") != "OR-MEC-001":
        errors.append("document_id must be OR-MEC-001")
    if data.get("status") != "provisional_fit_check_not_tooling_release":
        errors.append("mockup must remain explicitly blocked from tooling release")
    outer = data.get("outer_mm", [])
    pcb = data.get("pcb_mm", [])
    wall = data.get("wall_mm", 0)
    clearance = data.get("pcb_edge_clearance_mm", 0)
    if len(outer) != 3 or len(pcb) != 3 or wall <= 0 or clearance < 0:
        errors.append("outer, PCB, wall, and clearance dimensions must be positive")
        return errors
    for axis in (0, 1):
        if pcb[axis] + 2 * clearance > outer[axis] - 2 * wall:
            errors.append(f"PCB does not fit inside enclosure on axis {axis}")
    battery = data.get("battery_proxy_mm", [])
    gap = data.get("pcb_to_battery_gap_mm", 0)
    if len(battery) != 3 or 0.8 + pcb[2] + gap + battery[2] > outer[2] - 2 * wall:
        errors.append("PCB and battery proxy do not fit in enclosure depth")
    if data.get("clip", {}).get("included") is not False:
        errors.append("clip must remain excluded until physical inputs are recorded")
    if len(data.get("release_blockers", [])) < 6:
        errors.append("mechanical release blocker list is incomplete")
    return errors


def render(data: dict) -> str:
    errors = validate(data)
    if errors:
        raise ValueError("; ".join(errors))
    x, y, z = data["outer_mm"]
    wall = data["wall_mm"]
    radius = data["corner_radius_mm"]
    px, py, pz = data["pcb_mm"]
    bx, by, bz = data["battery_proxy_mm"]
    gap = data["pcb_to_battery_gap_mm"]
    ptt_y = data["ptt_center_from_top_mm"]
    ptt_x, ptt_z = data["ptt_opening_mm"]
    headset_d = data["headset_exit_diameter_mm"]
    secondary_d = data["secondary_control_opening_diameter_mm"]
    secondary_pitch = data["secondary_control_pitch_mm"]
    return f'''// Generated from OR-MEC-001. Do not edit manually.
// PROVISIONAL FIT CHECK - NOT A TOOLING OR ENCLOSURE RELEASE.
$fn = 48;
outer = [{x}, {y}, {z}];
wall = {wall};
radius = {radius};

module rounded_box(size, r) {{
  hull() for (xx=[r,size[0]-r], yy=[r,size[1]-r])
    translate([xx,yy,0]) cylinder(h=size[2], r=r);
}}

module shell() {{
  difference() {{
    rounded_box([outer[0],outer[1],outer[2]-wall], radius);
    translate([wall,wall,wall])
      rounded_box([outer[0]-2*wall,outer[1]-2*wall,outer[2]], radius-wall);
    // Top headset/cable exit.
    translate([outer[0]/2, outer[1]+1, outer[2]/2])
      rotate([90,0,0]) cylinder(h=wall+2, d={headset_d});
    // Right-side PTT opening.
    translate([outer[0]-wall-1, outer[1]-{ptt_y}-{ptt_x}/2, (outer[2]-{ptt_z})/2])
      cube([wall+2,{ptt_x},{ptt_z}]);
    // Guarded secondary control openings.
    for (offset=[-{secondary_pitch}/2,{secondary_pitch}/2])
      translate([outer[0]/2+offset, -1, outer[2]/2])
        rotate([-90,0,0]) cylinder(h=wall+2, d={secondary_d});
  }}
}}

// Loose cover proxy is displayed beside the body. Fasteners and gasket are
// intentionally absent until the sealing and service strategy is selected.
module rear_cover() {{
  rounded_box([outer[0],outer[1],wall], radius);
}}

module proxies() {{
  color("green",0.65) translate([(outer[0]-{px})/2,(outer[1]-{py})/2,wall+0.8])
    cube([{px},{py},{pz}]);
  color("silver",0.65) translate([(outer[0]-{bx})/2,(outer[1]-{by})/2,wall+0.8+{pz}+{gap}])
    cube([{bx},{by},{bz}]);
}}

color("orange",0.35) shell();
if ($preview) proxies();
color("gray",0.5) translate([outer[0]+10,0,0]) rear_cover();
'''


def generate(input_path: Path = DEFAULT_INPUT, output_path: Path = DEFAULT_OUTPUT) -> None:
    data = json.loads(input_path.read_text(encoding="utf-8"))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(render(data), encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    try:
        generate(args.input, args.output)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}")
        return 1
    print(f"Generated provisional mockup: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
