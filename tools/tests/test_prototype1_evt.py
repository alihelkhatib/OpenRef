import copy
import json
import subprocess
import sys
from pathlib import Path

from tools.prototype1_evt import (
    DESIGN_TEMPLATE,
    GATE_FOR_STATE,
    UNIT_TEMPLATE,
    promotion_errors,
    validate_design_release,
    validate_unit,
)


ROOT = Path(__file__).parents[2]
SCRIPT = ROOT / "tools/prototype1_evt.py"


def unit() -> dict:
    data = json.loads(UNIT_TEMPLATE.read_text(encoding="utf-8"))
    data.update({"engineering_serial": "OR-P1A-EVT-001", "record_status": "RECEIVED"})
    data["hardware"].update({
        "pcb_lot": "PCB-001",
        "assembly_lot": "ASM-001",
        "source_commit": "0123456789abcdef",
        "fabrication_package_sha256": "a" * 64,
        "bom_revision": "OR-HW-014-r1",
    })
    return data


def evidence(identifier: str, evidence_class: str = "target_hardware_test") -> dict:
    return {
        "id": identifier,
        "evidence_class": evidence_class,
        "artifact_file": f"{identifier}.json",
        "sha256": "b" * 64,
        "executed_utc": "2026-12-19T12:00:00Z",
        "result": "PASS",
        "reviewed_by": "EVT reviewer",
    }


def stage_gate(data: dict, state: str) -> None:
    gate = GATE_FOR_STATE[state]
    item = evidence(f"EV-{gate}")
    data["evidence"].append(item)
    data["gate_evidence"][gate] = [item["id"]]
    data["promotion_gates"][gate] = "PASS"


def test_templates_are_structurally_valid_and_fail_closed() -> None:
    assert validate_unit(json.loads(UNIT_TEMPLATE.read_text(encoding="utf-8"))) == []
    errors, blockers = validate_design_release(json.loads(DESIGN_TEMPLATE.read_text(encoding="utf-8")))
    assert errors == []
    assert len(blockers) == 10


def test_power_promotion_requires_inspection_and_physical_evidence() -> None:
    data = unit()
    assert any("physical evidence" in error for error in promotion_errors(data, "POWER_PASS"))
    stage_gate(data, "POWER_PASS")
    assert any("visual" in error for error in promotion_errors(data, "POWER_PASS"))
    data["inspection"].update({"visual": "PASS", "unpowered_resistance": "PASS"})
    assert promotion_errors(data, "POWER_PASS") == []
    data["record_status"] = "POWER_PASS"
    assert validate_unit(data) == []


def test_simulation_or_planning_assumption_cannot_close_a_unit_gate() -> None:
    data = unit()
    item = evidence("PW-05-assumption")
    item["evidence_class"] = "planning_assumption"
    data["evidence"].append(item)
    data["gate_evidence"]["power_and_ship_path"] = [item["id"]]
    data["promotion_gates"]["power_and_ship_path"] = "PASS"
    assert any("evidence_class" in error for error in validate_unit(data))


def test_gates_cannot_skip_ahead_or_promote_out_of_order() -> None:
    data = unit()
    stage_gate(data, "AUDIO_PASS")
    assert any("ahead of record_status" in error for error in validate_unit(data))
    assert promotion_errors(unit(), "FIRMWARE_PASS") == ["promotion must advance exactly one state"]


def test_firmware_promotion_requires_reproducible_images() -> None:
    data = unit()
    stage_gate(data, "POWER_PASS")
    data["inspection"].update({"visual": "PASS", "unpowered_resistance": "PASS"})
    data["record_status"] = "POWER_PASS"
    stage_gate(data, "FIRMWARE_PASS")
    assert any("firmware.radio_source_commit" in error for error in promotion_errors(data, "FIRMWARE_PASS"))
    data["firmware"].update({
        "radio_source_commit": "abc1234",
        "radio_image_sha256": "1" * 64,
        "system_source_commit": "def5678",
        "system_image_sha256": "2" * 64,
        "bootloader_image_sha256": "3" * 64,
        "build_provenance_uri": "artifacts/local/build/provenance.json",
    })
    assert promotion_errors(data, "FIRMWARE_PASS") == []


def test_design_release_needs_all_checks_and_cannot_keep_deviations() -> None:
    data = json.loads(DESIGN_TEMPLATE.read_text(encoding="utf-8"))
    for check in data["checks"]:
        check["status"] = "PASS"
        check["evidence"] = [evidence(check["id"], "design_verification")]
    data.update({
        "source_commit": "abc1234",
        "fabrication_package_sha256": "c" * 64,
        "approved_by": "Design authority",
        "approved_utc": "2026-12-19T13:00:00Z",
    })
    assert validate_design_release(data) == ([], [])
    data["open_deviations"] = [{"id": "DEV-1"}]
    errors, _ = validate_design_release(data)
    assert any("open deviations" in error for error in errors)


def test_cli_initializes_quarantines_and_resets_affected_gates(tmp_path: Path) -> None:
    record = tmp_path / "unit.json"
    command = [
        sys.executable, str(SCRIPT), "init-unit",
        "--serial", "OR-P1A-EVT-010", "--pcb-lot", "PCB-1",
        "--assembly-lot", "ASM-1", "--source-commit", "abc1234",
        "--fabrication-sha256", "d" * 64, "--bom-revision", "r1",
        "--output", str(record),
    ]
    assert subprocess.run(command, cwd=ROOT, check=False).returncode == 0
    initialized = json.loads(record.read_text(encoding="utf-8"))
    assert initialized["record_status"] == "RECEIVED"
    assert validate_unit(initialized) == []
    assert subprocess.run(
        [sys.executable, str(SCRIPT), "quarantine-unit", str(record), "--reason", "inspection outlier"],
        cwd=ROOT, check=False,
    ).returncode == 0
    quarantined = json.loads(record.read_text(encoding="utf-8"))
    assert quarantined["record_status"] == "QUARANTINED"
    assert quarantined["quarantine"]["previous_status"] == "RECEIVED"
    assert subprocess.run(
        [sys.executable, str(SCRIPT), "release-quarantine", str(record),
         "--reset-to", "RECEIVED", "--disposition", "reworked and reinspect required"],
        cwd=ROOT, check=False,
    ).returncode == 0
    released = json.loads(record.read_text(encoding="utf-8"))
    assert released["record_status"] == "RECEIVED"
    assert released["quarantine"]["active"] is False
    assert validate_unit(released) == []


def test_artifact_paths_and_duplicate_evidence_are_rejected() -> None:
    data = unit()
    first = evidence("EV-1")
    second = copy.deepcopy(first)
    first["artifact_file"] = "../escape.json"
    data["evidence"] = [first, second]
    errors = validate_unit(data)
    assert any("safe relative" in error for error in errors)
    assert any("duplicate evidence" in error for error in errors)


def test_cli_promotion_requires_and_verifies_artifact_root(tmp_path: Path) -> None:
    data = unit()
    stage_gate(data, "POWER_PASS")
    data["inspection"].update({"visual": "PASS", "unpowered_resistance": "PASS"})
    artifact = tmp_path / data["evidence"][0]["artifact_file"]
    artifact.write_bytes(b"measured evidence")
    import hashlib
    data["evidence"][0]["sha256"] = hashlib.sha256(artifact.read_bytes()).hexdigest()
    record = tmp_path / "unit.json"
    record.write_text(json.dumps(data), encoding="utf-8")
    base = [sys.executable, str(SCRIPT), "promote-unit", str(record), "--to", "POWER_PASS"]
    assert subprocess.run(base, cwd=ROOT, check=False).returncode == 1
    assert subprocess.run(
        base + ["--artifact-root", str(tmp_path)], cwd=ROOT, check=False
    ).returncode == 0
    assert json.loads(record.read_text(encoding="utf-8"))["record_status"] == "POWER_PASS"
