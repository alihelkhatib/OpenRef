import json
from pathlib import Path

from tools.validate_reva_cad_scaffold import BOARD, MANIFEST, validate


def test_repository_scaffold_is_valid():
    assert validate() == []


def test_fabrication_status_cannot_be_promoted_silently(tmp_path: Path):
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    data["status"] = "fabrication_ready"
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(data), encoding="utf-8")

    errors = validate(manifest, BOARD)

    assert any("retain its order approval status" in error for error in errors)


def test_coupon_assumption_cannot_become_measured_evidence(tmp_path: Path):
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    data["coupon_assumption"]["evidence_class"] = "measured_pass"
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(data), encoding="utf-8")

    errors = validate(manifest, BOARD)

    assert any("measured evidence" in error for error in errors)
