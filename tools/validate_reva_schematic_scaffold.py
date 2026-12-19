#!/usr/bin/env python3
"""Validate Rev-A hierarchical interface coverage and non-release guardrails."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

try:
    from tools.generate_reva_schematic_scaffold import (
        CONNECTIVITY,
        CONTRACT,
        MANIFEST,
        ROOT,
        SCHEMATIC,
        build_interfaces,
    )
except ModuleNotFoundError:  # Direct `python tools/...` execution.
    from generate_reva_schematic_scaffold import (  # type: ignore[no-redef]
        CONNECTIVITY,
        CONTRACT,
        MANIFEST,
        ROOT,
        SCHEMATIC,
        build_interfaces,
    )


if __package__:
    from .reva_power import CAPTURED
else:
    from reva_power import CAPTURED


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def validate(manifest_path: Path = MANIFEST) -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot read schematic manifest: {exc}"]

    if data.get("document_id") != "OR-HW-022" or data.get("revision", 0) < 1:
        errors.append("manifest must identify OR-HW-022 revision 1 or newer")
    if data.get("status") != "hierarchical_interface_scaffold_not_fabrication_release":
        errors.append("schematic scaffold must remain blocked from fabrication")

    sources = data.get("source_contracts", {})
    for key, path in [
        ("electrical_interface_contract", CONTRACT),
        ("schematic_connectivity", CONNECTIVITY),
    ]:
        record = sources.get(key, {})
        if record.get("sha256") != digest(path):
            errors.append(f"{key} digest is stale")

    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    connectivity = json.loads(CONNECTIVITY.read_text(encoding="utf-8"))
    expected = build_interfaces(contract, connectivity)
    sheets = data.get("sheets", [])
    if [sheet.get("id") for sheet in sheets] != [sheet["id"] for sheet in contract["sheets"]]:
        errors.append("manifest sheet order or membership differs from OR-HW-005")

    root_text = SCHEMATIC.read_text(encoding="utf-8") if SCHEMATIC.exists() else ""
    open_count = 0
    for sheet in sheets:
        sheet_id = sheet.get("id")
        if sheet_id not in expected:
            continue
        if sheet.get("interfaces") != expected[sheet_id]:
            errors.append(f"sheet {sheet_id} interfaces differ from controlled contracts")
        path_value = sheet.get("path", "")
        path = ROOT / path_value
        if not path.is_file():
            errors.append(f"sheet {sheet_id} file is missing: {path_value}")
            continue
        text = path.read_text(encoding="utf-8")
        for interface in expected[sheet_id]:
            name = interface["name"]
            if f'(hierarchical_label "{name}"' not in text:
                errors.append(f"sheet {sheet_id} lacks hierarchical label {name}")
            if f'(pin "{name}"' not in root_text:
                errors.append(f"root sheet lacks hierarchical pin {name} for sheet {sheet_id}")
        remaining = len(expected[sheet_id]) - len(CAPTURED.get(sheet_id, set()))
        if text.count("(no_connect") < remaining:
            errors.append(f"sheet {sheet_id} does not explicitly mark every open boundary")
        open_count += remaining

    if data.get("open_boundary_count") != open_count:
        errors.append("open-boundary count does not match controlled interfaces")
    if root_text.count("(sheet") < len(expected) + 1:
        errors.append("root schematic does not contain all hierarchical sheets")
    if len(data.get("release_blockers", [])) < 5:
        errors.append("fabrication release blocker list is incomplete")
    if "integrated-board" not in data.get("coupon_assumption", ""):
        errors.append("coupon assumption must retain integrated-board verification")
    return errors


def validate_erc_report(report_path: Path, expected_open_boundaries: int) -> list[str]:
    text = report_path.read_text(encoding="utf-8")
    classes = re.findall(r"^\[([^]]+)\]:", text, re.MULTILINE)
    errors: list[str] = []
    unexpected = sorted({kind for kind in classes if kind != "label_dangling"})
    if unexpected:
        errors.append("unexpected ERC classes: " + ", ".join(unexpected))
    if classes.count("label_dangling") != expected_open_boundaries:
        errors.append(
            f"ERC open-boundary count is {classes.count('label_dangling')}; "
            f"expected {expected_open_boundaries}"
        )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--erc-report", type=Path)
    args = parser.parse_args()
    errors = validate()
    if args.erc_report:
        expected = json.loads(MANIFEST.read_text(encoding="utf-8"))["open_boundary_count"]
        errors.extend(validate_erc_report(args.erc_report, expected))
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("Rev-A schematic interface scaffold valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
