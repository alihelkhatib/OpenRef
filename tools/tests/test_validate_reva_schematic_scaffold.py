import json
from pathlib import Path

from tools.validate_reva_schematic_scaffold import MANIFEST, validate, validate_erc_report


def test_repository_schematic_scaffold_is_valid():
    assert validate() == []


def test_fabrication_status_cannot_be_promoted_silently(tmp_path: Path):
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    data["status"] = "fabrication_ready"
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(data), encoding="utf-8")

    assert any("blocked from fabrication" in error for error in validate(manifest))


def test_stale_contract_digest_is_rejected(tmp_path: Path):
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    data["source_contracts"]["schematic_connectivity"]["sha256"] = "0" * 64
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(data), encoding="utf-8")

    assert any("digest is stale" in error for error in validate(manifest))


def test_erc_rejects_unexpected_error_class(tmp_path: Path):
    report = tmp_path / "erc.rpt"
    report.write_text("[label_dangling]: open\n[pin_not_connected]: bad\n", encoding="utf-8")

    errors = validate_erc_report(report, 1)

    assert any("pin_not_connected" in error for error in errors)
