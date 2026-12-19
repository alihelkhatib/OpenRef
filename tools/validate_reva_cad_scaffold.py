"""Validate the Rev-A placement scaffold and its non-release guardrails."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "hardware" / "prototype1-wearable" / "reva-cad-scaffold.json"
BOARD = ROOT / "kicad" / "kicad.kicad_pcb"

REQUIRED_PARTS = {
    "STM32H563ZIT6",
    "FGM230SB27HGN3",
    "TAC5111IRGER",
    "SN74AXC4T245PWR",
    "TS5A22364DGSR",
    "TPS63900DSKR RADIO",
    "TPS63900DSKR CODEC",
    "PTT KSC222JLFS",
    "POWER KSC222JLFS",
}


def validate(manifest_path: Path = MANIFEST, board_path: Path = BOARD) -> list[str]:
    errors: list[str] = []
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    board = board_path.read_text(encoding="utf-8")

    if data.get("document_id") != "OR-HW-021" or data.get("revision", 0) < 1:
        errors.append("manifest must identify OR-HW-021 revision 1 or newer")
    if data.get("status") != "placement_scaffold_not_fabrication_release":
        errors.append("scaffold must remain explicitly blocked from fabrication")
    if data.get("board_outline_mm") != {"width": 52, "height": 86, "provisional": True}:
        errors.append("provisional 52 x 86 mm board outline declaration is missing")

    placed = set(data.get("placed_evaluation_parts", []))
    missing_parts = sorted(REQUIRED_PARTS - placed)
    if missing_parts:
        errors.append("manifest missing placed parts: " + ", ".join(missing_parts))
    for part in REQUIRED_PARTS:
        if f'"{part}"' not in board:
            errors.append(f"board missing evaluation footprint value {part}")

    blockers = data.get("release_blockers", [])
    if len(blockers) < 8:
        errors.append("fabrication release blocker list is incomplete")
    required_blocker_terms = ["schematic", "battery", "headset", "antenna", "stackup", "ERC", "TPS63070"]
    joined_blockers = " ".join(blockers)
    for term in required_blocker_terms:
        if term not in joined_blockers:
            errors.append(f"release blockers do not name {term}")

    coupon = data.get("coupon_assumption", {})
    if coupon.get("evidence_class") != "program_assumption_not_measured_repository_evidence":
        errors.append("coupon disposition must not be represented as measured evidence")
    if "NOT ROUTED - NOT FOR FABRICATION" not in board:
        errors.append("board is missing the visible fabrication prohibition")
    if board.count('(layer "Edge.Cuts")') < 4:
        errors.append("board outline is incomplete")
    if len(board) < 50_000:
        errors.append("board still appears to be an empty placeholder")
    return errors


def main() -> int:
    errors = validate()
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("Rev-A CAD scaffold guardrails valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
