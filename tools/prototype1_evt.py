#!/usr/bin/env python3
"""Fail-closed Prototype 1 EVT unit and design-release workflow."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
UNIT_TEMPLATE = ROOT / "docs/testing/prototype1-unit-record-template.json"
DESIGN_TEMPLATE = ROOT / "docs/testing/prototype1-design-release-template.json"
SHA256 = re.compile(r"^[0-9a-f]{64}$")
SERIAL = re.compile(r"^OR-P1A-EVT-[0-9]{3}$")
UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

STATES = (
    "UNBUILT", "RECEIVED", "POWER_PASS", "FIRMWARE_PASS", "AUDIO_PASS",
    "INTEGRATION_PASS", "WEARABLE_PASS", "FIELD_ELIGIBLE",
)
GATE_FOR_STATE = {
    "POWER_PASS": "power_and_ship_path",
    "FIRMWARE_PASS": "programming_and_recovery",
    "AUDIO_PASS": "audio_and_acoustic_safety",
    "INTEGRATION_PASS": "six_unit_integration",
    "WEARABLE_PASS": "wearable_and_endurance",
    "FIELD_ELIGIBLE": "field_test_entry",
}
PHYSICAL_CLASSES = {"physical_measurement", "target_hardware_test", "inspection"}
DESIGN_EVIDENCE_CLASSES = PHYSICAL_CLASSES | {"design_verification"}
DESIGN_CHECKS = {
    "schematic_erc", "pcb_drc", "connectivity_validation", "pin_validation",
    "layout_review", "assembly_outputs", "safe_power_access", "test_access",
    "firmware_reproducibility", "independent_review",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def safe_relative(value: object) -> bool:
    if not isinstance(value, str) or not value:
        return False
    path = Path(value)
    return not path.is_absolute() and ".." not in path.parts


def load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("record must be a JSON object")
    return data


def write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def validate_evidence(
    item: object, label: str, allowed_classes: set[str] = PHYSICAL_CLASSES
) -> list[str]:
    if not isinstance(item, dict):
        return [f"{label} must be an object"]
    errors: list[str] = []
    if not isinstance(item.get("id"), str) or not item["id"].strip():
        errors.append(f"{label} requires id")
    if item.get("evidence_class") not in allowed_classes:
        errors.append(f"{label} has an invalid evidence_class")
    if not safe_relative(item.get("artifact_file")):
        errors.append(f"{label} requires a safe relative artifact_file")
    if not SHA256.fullmatch(str(item.get("sha256", ""))):
        errors.append(f"{label} requires lowercase SHA-256")
    if not UTC.fullmatch(str(item.get("executed_utc", ""))):
        errors.append(f"{label} requires second-resolution UTC")
    if item.get("result") != "PASS":
        errors.append(f"{label}.result must be PASS")
    if not isinstance(item.get("reviewed_by"), str) or not item["reviewed_by"].strip():
        errors.append(f"{label} requires reviewed_by")
    return errors


def validate_unit(data: dict) -> list[str]:
    errors: list[str] = []
    if data.get("schema") != "openref-prototype1-unit-record-v1":
        errors.append("invalid unit-record schema")
    serial = data.get("engineering_serial")
    if serial is not None and not SERIAL.fullmatch(str(serial)):
        errors.append("engineering_serial must match OR-P1A-EVT-NNN")
    status = data.get("record_status")
    if status not in STATES and status != "QUARANTINED":
        errors.append("invalid record_status")
    gates = data.get("promotion_gates")
    if not isinstance(gates, dict) or set(gates) != set(GATE_FOR_STATE.values()):
        errors.append("promotion_gates must contain the six controlled EVT gates")
        gates = {}
    elif any(value not in {"NOT_RUN", "PASS", "FAIL"} for value in gates.values()):
        errors.append("promotion gate statuses must be NOT_RUN, PASS, or FAIL")
    evidence = data.get("evidence")
    if not isinstance(evidence, list):
        errors.append("evidence must be a list")
        evidence = []
    evidence_ids: set[str] = set()
    for index, item in enumerate(evidence):
        errors.extend(validate_evidence(item, f"evidence[{index}]"))
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            if item["id"] in evidence_ids:
                errors.append(f"duplicate evidence id {item['id']}")
            evidence_ids.add(item["id"])
    gate_evidence = data.get("gate_evidence")
    if not isinstance(gate_evidence, dict) or set(gate_evidence) != set(GATE_FOR_STATE.values()):
        errors.append("gate_evidence must contain the six controlled EVT gates")
        gate_evidence = {}
    for gate, refs in gate_evidence.items():
        if not isinstance(refs, list) or len(refs) != len(set(refs)):
            errors.append(f"gate_evidence.{gate} must be a unique list")
        elif any(ref not in evidence_ids for ref in refs):
            errors.append(f"gate_evidence.{gate} references unknown evidence")
        if gates.get(gate) == "PASS" and not refs:
            errors.append(f"{gate} PASS requires physical evidence")
    quarantine = data.get("quarantine")
    if not isinstance(quarantine, dict):
        errors.append("quarantine must be an object")
    else:
        active = quarantine.get("active")
        if active is True:
            if status != "QUARANTINED":
                errors.append("active quarantine requires QUARANTINED status")
            if not quarantine.get("reason") or not UTC.fullmatch(str(quarantine.get("opened_utc", ""))):
                errors.append("active quarantine requires reason and opened_utc")
            if quarantine.get("previous_status") not in STATES:
                errors.append("active quarantine requires previous_status")
        elif status == "QUARANTINED":
            errors.append("QUARANTINED status requires active quarantine")
    if status in STATES[1:]:
        hardware = data.get("hardware", {})
        for field in ("pcb_lot", "assembly_lot", "source_commit", "fabrication_package_sha256", "bom_revision"):
            if hardware.get(field) in (None, ""):
                errors.append(f"{status} requires hardware.{field}")
        if not SHA256.fullmatch(str(hardware.get("fabrication_package_sha256", ""))):
            errors.append("hardware.fabrication_package_sha256 must be lowercase SHA-256")
    effective_status = data.get("quarantine", {}).get("previous_status") if status == "QUARANTINED" else status
    if effective_status in STATES:
        reached = STATES.index(effective_status)
        for index, promoted_state in enumerate(STATES[2:], start=2):
            gate = GATE_FOR_STATE[promoted_state]
            if index <= reached and gates.get(gate) != "PASS":
                errors.append(f"{effective_status} requires {gate} PASS")
            if index > reached + 1 and gates.get(gate) == "PASS":
                errors.append(f"{gate} PASS is ahead of record_status {effective_status}")
    return errors


def promotion_errors(data: dict, target: str) -> list[str]:
    errors = validate_unit(data)
    if errors:
        return errors
    current = data["record_status"]
    if current == "QUARANTINED":
        return ["quarantined units cannot be promoted"]
    if target not in STATES or STATES.index(target) != STATES.index(current) + 1:
        return ["promotion must advance exactly one state"]
    hardware = data["hardware"]
    if target == "RECEIVED":
        return []
    gate = GATE_FOR_STATE[target]
    if data["promotion_gates"][gate] != "PASS" or not data["gate_evidence"][gate]:
        errors.append(f"{target} requires {gate} PASS with physical evidence")
    if target == "POWER_PASS":
        inspection = data.get("inspection", {})
        if inspection.get("visual") != "PASS" or inspection.get("unpowered_resistance") != "PASS":
            errors.append("POWER_PASS requires passing visual and unpowered-resistance inspection")
    if target == "FIRMWARE_PASS":
        firmware = data.get("firmware", {})
        for field in ("radio_source_commit", "radio_image_sha256", "system_source_commit", "system_image_sha256", "bootloader_image_sha256", "build_provenance_uri"):
            if firmware.get(field) in (None, ""):
                errors.append(f"FIRMWARE_PASS requires firmware.{field}")
        for field in ("radio_image_sha256", "system_image_sha256", "bootloader_image_sha256"):
            if not SHA256.fullmatch(str(firmware.get(field, ""))):
                errors.append(f"firmware.{field} must be lowercase SHA-256")
    configuration = data.get("configuration", {})
    if target == "AUDIO_PASS" and not configuration.get("headset_model"):
        errors.append("AUDIO_PASS requires configuration.headset_model")
    if target == "INTEGRATION_PASS" and not configuration.get("antenna_revision"):
        errors.append("INTEGRATION_PASS requires configuration.antenna_revision")
    if target == "WEARABLE_PASS":
        for field in ("battery_model", "enclosure_revision"):
            if not configuration.get(field):
                errors.append(f"WEARABLE_PASS requires configuration.{field}")
    if target == "FIELD_ELIGIBLE":
        review = data.get("review", {})
        if not review.get("prepared_by") or not review.get("reviewed_by") or not UTC.fullmatch(str(review.get("reviewed_utc", ""))):
            errors.append("FIELD_ELIGIBLE requires completed independent review")
    return errors


def verify_unit_artifacts(data: dict, root_path: Path) -> list[str]:
    errors: list[str] = []
    root = root_path.resolve()
    for item in data.get("evidence", []):
        path = (root / str(item.get("artifact_file", ""))).resolve()
        try:
            path.relative_to(root)
        except ValueError:
            errors.append(f"evidence artifact escapes root: {item.get('id')}")
            continue
        if not path.is_file():
            errors.append(f"evidence artifact missing: {item.get('id')}")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != item.get("sha256"):
            errors.append(f"evidence artifact hash mismatch: {item.get('id')}")
    return errors


def verify_design_artifacts(data: dict, root_path: Path) -> list[str]:
    flattened = {
        "evidence": [
            item
            for check in data.get("checks", [])
            for item in check.get("evidence", [])
        ]
    }
    return verify_unit_artifacts(flattened, root_path)


def validate_design_release(data: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    blockers: list[str] = []
    if data.get("schema") != "openref-prototype1-design-release-v1":
        errors.append("invalid design-release schema")
    checks = data.get("checks")
    if not isinstance(checks, list):
        return errors + ["checks must be a list"], blockers
    mapped = {item.get("id"): item for item in checks if isinstance(item, dict)}
    if len(mapped) != len(checks) or set(mapped) != DESIGN_CHECKS:
        errors.append("design release must contain the ten controlled checks")
    for check_id, item in mapped.items():
        status = item.get("status")
        if status not in {"NOT_RUN", "PASS", "FAIL"}:
            errors.append(f"{check_id} has invalid status")
        evidence = item.get("evidence")
        if not isinstance(evidence, list):
            errors.append(f"{check_id}.evidence must be a list")
            evidence = []
        for index, entry in enumerate(evidence):
            errors.extend(validate_evidence(
                entry, f"{check_id}.evidence[{index}]", DESIGN_EVIDENCE_CLASSES
            ))
        if status == "PASS" and not evidence:
            errors.append(f"{check_id} PASS requires reviewed evidence")
        if status != "PASS":
            blockers.append(check_id)
    if not isinstance(data.get("open_deviations"), list):
        errors.append("open_deviations must be a list")
    if not blockers:
        for field in ("source_commit", "fabrication_package_sha256", "approved_by", "approved_utc"):
            if data.get(field) in (None, ""):
                errors.append(f"passing design release requires {field}")
        if not SHA256.fullmatch(str(data.get("fabrication_package_sha256", ""))):
            errors.append("fabrication_package_sha256 must be lowercase SHA-256")
        if not UTC.fullmatch(str(data.get("approved_utc", ""))):
            errors.append("approved_utc must be second-resolution UTC")
        if data.get("open_deviations"):
            errors.append("passing design release cannot retain open deviations")
    return errors, blockers


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init-unit")
    init.add_argument("--serial", required=True)
    init.add_argument("--pcb-lot", required=True)
    init.add_argument("--assembly-lot", required=True)
    init.add_argument("--source-commit", required=True)
    init.add_argument("--fabrication-sha256", required=True)
    init.add_argument("--bom-revision", required=True)
    init.add_argument("--output", type=Path, required=True)
    validate = sub.add_parser("validate-unit")
    validate.add_argument("record", type=Path)
    validate.add_argument("--artifact-root", type=Path)
    promote = sub.add_parser("promote-unit")
    promote.add_argument("record", type=Path)
    promote.add_argument("--to", choices=STATES[1:], required=True)
    promote.add_argument("--artifact-root", type=Path)
    quarantine = sub.add_parser("quarantine-unit")
    quarantine.add_argument("record", type=Path)
    quarantine.add_argument("--reason", required=True)
    release_quarantine = sub.add_parser("release-quarantine")
    release_quarantine.add_argument("record", type=Path)
    release_quarantine.add_argument("--reset-to", choices=STATES[1:-1], required=True)
    release_quarantine.add_argument("--disposition", required=True)
    release = sub.add_parser("audit-design-release")
    release.add_argument("record", type=Path)
    release.add_argument("--artifact-root", type=Path)
    args = parser.parse_args()

    if args.command == "init-unit":
        if not SERIAL.fullmatch(args.serial) or not SHA256.fullmatch(args.fabrication_sha256):
            parser.error("serial or fabrication SHA-256 is invalid")
        data = copy.deepcopy(load(UNIT_TEMPLATE))
        data["engineering_serial"] = args.serial
        data["record_status"] = "RECEIVED"
        data["hardware"].update({
            "pcb_lot": args.pcb_lot, "assembly_lot": args.assembly_lot,
            "source_commit": args.source_commit,
            "fabrication_package_sha256": args.fabrication_sha256,
            "bom_revision": args.bom_revision,
        })
        write(args.output, data)
        print(f"Initialized {args.serial}: RECEIVED")
        return 0
    if args.command == "validate-unit":
        data = load(args.record)
        errors = validate_unit(data)
        if args.artifact_root:
            errors.extend(verify_unit_artifacts(data, args.artifact_root))
        for error in errors:
            print(f"ERROR: {error}")
        return 1 if errors else 0
    if args.command == "promote-unit":
        data = load(args.record)
        errors = promotion_errors(data, args.to)
        if args.to != "RECEIVED":
            if args.artifact_root is None:
                errors.append("physical promotion requires --artifact-root")
            else:
                errors.extend(verify_unit_artifacts(data, args.artifact_root))
        for error in errors:
            print(f"ERROR: {error}")
        if errors:
            return 1
        data["record_status"] = args.to
        write(args.record, data)
        print(f"Promoted {data['engineering_serial']}: {args.to}")
        return 0
    if args.command == "quarantine-unit":
        data = load(args.record)
        errors = validate_unit(data)
        if errors or data["record_status"] in {"UNBUILT", "QUARANTINED"}:
            for error in errors or ["unit cannot be quarantined from its current state"]:
                print(f"ERROR: {error}")
            return 1
        previous = data["record_status"]
        data["record_status"] = "QUARANTINED"
        data["quarantine"].update({
            "active": True, "reason": args.reason, "opened_utc": utc_now(),
            "closed_utc": None, "disposition": None, "previous_status": previous,
        })
        write(args.record, data)
        print(f"Quarantined {data['engineering_serial']} from {previous}")
        return 0
    if args.command == "release-quarantine":
        data = load(args.record)
        errors = validate_unit(data)
        quarantine_data = data.get("quarantine", {})
        previous = quarantine_data.get("previous_status")
        if errors or data.get("record_status") != "QUARANTINED":
            for error in errors or ["unit is not actively quarantined"]:
                print(f"ERROR: {error}")
            return 1
        if STATES.index(args.reset_to) > STATES.index(previous):
            print("ERROR: quarantine release cannot advance unit state")
            return 1
        reset_index = STATES.index(args.reset_to)
        for state in STATES[2:]:
            if STATES.index(state) > reset_index:
                gate = GATE_FOR_STATE[state]
                data["promotion_gates"][gate] = "NOT_RUN"
                data["gate_evidence"][gate] = []
        data["record_status"] = args.reset_to
        quarantine_data.update({
            "active": False, "closed_utc": utc_now(),
            "disposition": args.disposition,
        })
        write(args.record, data)
        print(f"Released {data['engineering_serial']} to {args.reset_to}; affected gates reset")
        return 0
    data = load(args.record)
    errors, blockers = validate_design_release(data)
    if not blockers:
        if args.artifact_root is None:
            errors.append("passing design release requires --artifact-root")
        else:
            errors.extend(verify_design_artifacts(data, args.artifact_root))
    for error in errors:
        print(f"ERROR: {error}")
    for blocker in blockers:
        print(f"BLOCKER: {blocker}")
    return 1 if errors or blockers else 0


if __name__ == "__main__":
    raise SystemExit(main())
