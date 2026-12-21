#!/usr/bin/env python3
"""Generate the Rev-A KiCad hierarchical interface scaffold.

The generated sheets intentionally stop at explicit, no-connect hierarchical
boundaries.  They control sheet ownership and net naming without pretending
that unresolved vendor reference circuits are a fabrication-ready schematic.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import uuid
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "hardware/prototype1-wearable/electrical-interface-contract.json"
CONNECTIVITY = ROOT / "hardware/prototype1-wearable/schematic-connectivity.json"
SCHEMATIC = ROOT / "kicad/kicad.kicad_sch"
SHEETS = ROOT / "kicad/sheets"
MANIFEST = ROOT / "hardware/prototype1-wearable/reva-schematic-scaffold.json"
PROJECT = "kicad"
NAMESPACE = uuid.UUID("33f568a8-7d21-5dc1-9428-cdbcf22e93fc")


def stable_uuid(name: str) -> str:
    return str(uuid.uuid5(NAMESPACE, name))


def quote(value: str) -> str:
    return json.dumps(value)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def header(file_uuid: str, title: str, page: str) -> list[str]:
    return [
        "(kicad_sch (version 20231120) (generator openref_schematic_scaffold)",
        f"  (uuid {file_uuid})",
        '  (paper "A2")',
        "  (title_block",
        f"    (title {quote(title)})",
        '    (date "2026-12-19")',
        '    (rev "0.1-interface-scaffold")',
        '    (company "OpenRef")',
        '    (comment 1 "NOT FOR FABRICATION - unresolved boundaries are explicitly open")',
        "  )",
        "  (lib_symbols)",
    ]


def effects(indent: str) -> list[str]:
    return [
        f"{indent}(effects",
        f"{indent}  (font (size 1.27 1.27))",
        f"{indent})",
    ]


def find_kicad_cli(explicit: str | None) -> str | None:
    if explicit:
        return explicit
    discovered = shutil.which("kicad-cli")
    if discovered:
        return discovered
    candidates = [
        Path("H:/KiCad/bin/kicad-cli.exe"),
        Path("C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"),
    ]
    return str(next((path for path in candidates if path.exists()), "")) or None


def build_interfaces(contract: dict, connectivity: dict) -> dict[str, list[dict[str, str]]]:
    sheet_ids = {sheet["id"] for sheet in contract["sheets"]}
    interfaces: dict[str, dict[str, str]] = {sheet_id: {} for sheet_id in sheet_ids}

    for signal in contract["signals"]:
        source = signal["source"]
        sink = signal["sink"]
        if source == sink:
            interfaces[source][signal["name"]] = "bidirectional"
        else:
            interfaces[source][signal["name"]] = "output"
            interfaces[sink][signal["name"]] = "input"

    block_sheet = {block["id"]: block["sheet"] for block in connectivity["blocks"]}
    for path in connectivity["power_paths"]:
        source_sheet = block_sheet[path["source"]]
        sink_sheets = {block_sheet[sink] for sink in path["sinks"]}
        participating = sink_sheets | {source_sheet}
        for sheet_id in participating:
            if len(participating) == 1:
                shape = "bidirectional"
            elif sheet_id == source_sheet:
                shape = "output"
            else:
                shape = "input"
            interfaces[sheet_id][path["net"]] = shape

    for signal in reva_radio.B:
        audio = interfaces["04"].pop(signal)
        interfaces["04"][signal+"_A"] = audio
        interfaces["07"][signal+"_A"] = "output" if audio == "input" else "input"
        shape = interfaces["03"].pop(signal)
        interfaces["03"][signal+"_B"] = shape
        interfaces["07"][signal+"_B"] = "output" if shape == "input" else "input"

    interfaces["03"]["RF_50OHM"] = "bidirectional"
    interfaces["08"]["RF_50OHM"] = "bidirectional"
    for sheet_id in ("01", "02", "03", "04", "05", "06", "07", "08"):
        interfaces[sheet_id]["GND"] = "bidirectional"

    return {
        sheet_id: [
            {"name": name, "shape": shape}
            for name, shape in sorted(values.items())
        ]
        for sheet_id, values in sorted(interfaces.items())
    }


if __package__:
    from .reva_link import PARTS as LINK
    from .reva_power import PARTS, CAPTURED, CONTROLS, SHARED, SUPERVISOR, reva_radio, reva_mcu, reva_haptic, reva_regulators, reva_codec
else:
    from reva_link import PARTS as LINK
    from reva_power import PARTS, CAPTURED, CONTROLS, SHARED, SUPERVISOR, reva_radio, reva_mcu, reva_haptic, reva_regulators, reva_codec


def render_child(sheet: dict, root_uuid: str, sheet_uuid: str, pins: list[dict[str, str]]) -> str:
    sheet_id = sheet["id"]
    file_uuid = stable_uuid(f"file/sheet/{sheet_id}")
    lines = header(file_uuid, f"OpenRef Rev-A {sheet_id} {sheet['name']}", str(int(sheet_id) + 1))
    if sheet_id in ("01", "02", "03", "04", "05", "06", "07", "08"):
        if __package__:
            from .reva_headset import schematic
        else:
            from reva_headset import schematic
        path = f"/{root_uuid}/{sheet_uuid}"
        if sheet_id == "05":
            schematic(lines, path)
        else:
            schematic(lines, path, {"01": PARTS, "02": SUPERVISOR | reva_radio.RESET | reva_regulators.ENABLE_PARTS | reva_codec.SAFETY_PARTS, "06": CONTROLS | reva_haptic.PARTS, "07": LINK,
                                    "04": reva_mcu.PARTS, "03": reva_radio.PARTS, "08": reva_radio.PORT}[sheet_id])
    for index, pin in enumerate(pins):
        y = 25.4 + index * 5.08
        label_uuid = stable_uuid(f"sheet/{sheet_id}/label/{pin['name']}")
        wire_uuid = stable_uuid(f"sheet/{sheet_id}/wire/{pin['name']}")
        nc_uuid = stable_uuid(f"sheet/{sheet_id}/open/{pin['name']}")
        endpoint = f"(no_connect (at 35.56 {y:.2f}) (uuid {nc_uuid}))"
        if pin["name"] in CAPTURED.get(sheet_id, set()):
            endpoint = (f'(label "{pin["name"]}" (at 35.56 {y:.2f} 0) '
                        f'(effects (font (size 1 1)) (justify left bottom)) (uuid {nc_uuid}))')
        lines.extend([
            endpoint,
            f"  (wire (pts (xy 30.48 {y:.2f}) (xy 35.56 {y:.2f}))",
            "    (stroke (width 0) (type default))",
            f"    (uuid {wire_uuid})",
            "  )",
            f"  (hierarchical_label {quote(pin['name'])} (shape {pin['shape']}) (at 30.48 {y:.2f} 0)",
            *effects("    "),
            f"    (uuid {label_uuid})",
            "  )",
        ])
    lines.extend([
        "  (sheet_instances",
        f'    (path "/{root_uuid}/{sheet_uuid}" (page {quote(str(int(sheet_id) + 1))}))',
        "  )",
        ")",
        "",
    ])
    return "\n".join(lines)


def render_root(contract: dict, interfaces: dict[str, list[dict[str, str]]]) -> str:
    root_uuid = stable_uuid("file/root")
    lines = header(root_uuid, "OpenRef Prototype 1 Rev-A Interface Scaffold", "1")
    for index, sheet in enumerate(contract["sheets"]):
        sheet_id = sheet["id"]
        row = index % 4
        column = index // 4
        x = 20.32 + column * 120.65
        y = 20.32 + row * 88.9
        width = 88.9
        height = 76.2 if sheet_id == "07" else 69.85
        sheet_uuid = stable_uuid(f"root/sheet/{sheet_id}")
        lines.extend([
            f"  (sheet (at {x:.2f} {y:.2f}) (size {width:.2f} {height:.2f})",
            "    (stroke (width 0) (type default) (color 0 0 0 0))",
            "    (fill (color 0 0 0 0))",
            f"    (uuid {sheet_uuid})",
            f"    (property \"Sheetname\" {quote(sheet_id + '_' + sheet['name'])} (at {x:.2f} {y - 0.64:.2f} 0)",
            *effects("      "),
            "    )",
            f"    (property \"Sheetfile\" {quote('sheets/' + sheet_id + '_' + sheet['name'] + '.kicad_sch')} (at {x:.2f} {y + height + 0.64:.2f} 0)",
            *effects("      "),
            "    )",
        ])
        left_index = 0
        right_index = 0
        for pin in interfaces[sheet_id]:
            if pin["shape"] == "input":
                pin_x = x
                pin_y = y + 7.62 + left_index * 5.08
                angle = 180
                left_index += 1
            else:
                pin_x = x + width
                pin_y = y + 7.62 + right_index * 5.08
                angle = 0
                right_index += 1
            pin_uuid = stable_uuid(f"root/sheet/{sheet_id}/pin/{pin['name']}")
            lines.extend([
                f"    (pin {quote(pin['name'])} {pin['shape']} (at {pin_x:.2f} {pin_y:.2f} {angle})",
                *effects("      "),
                f"      (uuid {pin_uuid})",
                "    )",
            ])
        lines.extend([
            "    (instances",
            f"      (project {quote(PROJECT)}",
            f'        (path "/{root_uuid}/{sheet_uuid}" (page {quote(str(int(sheet_id) + 1))}))',
            "      )",
            "    )",
            "  )",
        ])
        # Explicit no-connects keep ERC focused on the still-open child circuit
        # boundaries instead of reporting every top-level interface twice.
        left_index = 0
        right_index = 0
        for pin in interfaces[sheet_id]:
            if pin["shape"] == "input":
                pin_x = x
                pin_y = y + 7.62 + left_index * 5.08
                left_index += 1
            else:
                pin_x = x + width
                pin_y = y + 7.62 + right_index * 5.08
                right_index += 1
            nc_uuid = stable_uuid(f"root/sheet/{sheet_id}/open/{pin['name']}")
            if pin["name"] in SHARED and pin["name"] in CAPTURED.get(sheet_id, set()):
                direction = 180 if pin["shape"] == "input" else 0
                lines.append(f'(label "{pin["name"]}" (at {pin_x:.2f} {pin_y:.2f} {direction}) '
                             f'(effects (font (size 1 1)) (justify left bottom)) (uuid {nc_uuid}))')
            else:
                lines.append(f"  (no_connect (at {pin_x:.2f} {pin_y:.2f}) (uuid {nc_uuid}))")
    lines.extend([
        "  (sheet_instances",
        '    (path "/" (page "1"))',
        "  )",
        ")",
        "",
    ])
    return "\n".join(lines)


def generate(kicad_cli: str | None = None) -> None:
    if __package__:
        from .reva_headset import symbols
    else:
        from reva_headset import symbols
    SCHEMATIC.with_name("OpenRef.kicad_sym").write_text(
        "(kicad_symbol_lib (version 20231120) (generator openref)\n"
        + symbols().replace("OpenRef:", "") + ")\n", encoding="utf-8")
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    connectivity = json.loads(CONNECTIVITY.read_text(encoding="utf-8"))
    interfaces = build_interfaces(contract, connectivity)
    root_uuid = stable_uuid("file/root")
    SHEETS.mkdir(parents=True, exist_ok=True)
    SCHEMATIC.write_text(render_root(contract, interfaces), encoding="utf-8", newline="\n")
    outputs = [SCHEMATIC]
    for sheet in contract["sheets"]:
        sheet_id = sheet["id"]
        path = SHEETS / f"{sheet_id}_{sheet['name']}.kicad_sch"
        path.write_text(
            render_child(sheet, root_uuid, stable_uuid(f"root/sheet/{sheet_id}"), interfaces[sheet_id]),
            encoding="utf-8",
            newline="\n",
        )
        outputs.append(path)

    resolved_cli = find_kicad_cli(kicad_cli)
    if resolved_cli:
        for output in outputs:
            subprocess.run(
                [resolved_cli, "sch", "upgrade", "--force", str(output)],
                cwd=ROOT,
                check=True,
            )

    manifest = {
        "document_id": "OR-HW-022",
        "revision": 1,
        "status": "hierarchical_interface_scaffold_not_fabrication_release",
        "root_schematic": "kicad/kicad.kicad_sch",
        "source_contracts": {
            "electrical_interface_contract": {"path": str(CONTRACT.relative_to(ROOT)).replace("\\", "/"), "sha256": digest(CONTRACT)},
            "schematic_connectivity": {"path": str(CONNECTIVITY.relative_to(ROOT)).replace("\\", "/"), "sha256": digest(CONNECTIVITY)},
        },
        "sheets": [
            {
                "id": sheet["id"],
                "name": sheet["name"],
                "path": f"kicad/sheets/{sheet['id']}_{sheet['name']}.kicad_sch",
                "interfaces": interfaces[sheet["id"]],
            }
            for sheet in contract["sheets"]
        ],
        "open_boundary_count": sum(map(len, interfaces.values())) - sum(map(len, CAPTURED.values())),
        "erc_policy": "Each child hierarchical label remains explicitly open until its owning circuit is captured; any other ERC class is unexpected.",
        "release_blockers": [
            "replace every explicit child-sheet open boundary with reviewed component-level circuitry",
            "complete vendor reference passives, decoupling, clocks, magnetics, RF matching, and safe-state networks",
            "resolve battery, headset, antenna, haptic, LED, and mechanical-interface selections",
            "assign and independently review every symbol, footprint, manufacturer part, and do-not-populate option",
            "pass clean ERC, connectivity comparison, PCB import, routed-board DRC, DFM, and release review",
        ],
        "coupon_assumption": "PW-05 is assumed successful for development; integrated-board ship-path verification remains required.",
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kicad-cli", help="optional path used to normalize outputs to the installed KiCad format")
    args = parser.parse_args()
    generate(args.kicad_cli)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
