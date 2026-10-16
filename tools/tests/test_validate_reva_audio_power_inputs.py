import copy
import json
from pathlib import Path

from validate_reva_audio_power_inputs import validate_inputs


ROOT = Path(__file__).parents[2]
HW = ROOT / "hardware/prototype1-wearable"


def load(name: str) -> dict:
    return json.loads((HW / name).read_text(encoding="utf-8"))


def inputs() -> tuple[dict, dict]:
    return load("reva-audio-power-bom.json"), load("reva-design-input-register.json")


def test_controlled_rev_a_inputs_are_complete() -> None:
    assert validate_inputs(*inputs()) == []


def test_missing_function_and_owner_are_rejected() -> None:
    bom, register = inputs()
    bom = copy.deepcopy(bom)
    register = copy.deepcopy(register)
    bom["items"] = [item for item in bom["items"] if item["function"] != "headset_esd"]
    del register["items"][0]["owner"]
    errors = validate_inputs(bom, register)
    assert any("required BOM functions missing" in error for error in errors)
    assert any("DI-001 lacks fields" in error for error in errors)


def test_production_qualification_claim_is_rejected() -> None:
    bom, register = inputs()
    bom = copy.deepcopy(bom)
    bom["status"] = "production_qualified"
    assert any("deny production qualification" in error for error in validate_inputs(bom, register))

