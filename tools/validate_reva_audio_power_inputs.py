#!/usr/bin/env python3
"""Validate that rev-A audio/power selections and open inputs are explicit."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


REQUIRED_FUNCTIONS = {
    "interprocessor_domain_isolation",
    "audio_processor",
    "mono_microphone_codec_and_earpiece_driver",
    "microphone_bias_current_limit",
    "fail_safe_hardware_audio_mute",
    "physical_earpiece_output_ceiling",
    "headset_esd",
    "sealed_headset_connector",
    "protected_1s_battery_evaluation_pack",
    "battery_fuel_gauge_and_current_voltage_temperature_measurement",
    "external_single_cell_charger_per_bay",
    "zero_static_pack_reverse_polarity",
    "hardware_ship_controller",
    "pack_side_ship_load_switch",
    "prototype_sealed_control_switch",
    "wearable_input_reverse_and_fault_protection",
    "system_load_switch",
    "always_on_undervoltage_supervisor",
    "radio_and_codec_3v3_buck_boost",
    "audio_processor_3v3_buck_boost",
}

REQUIRED_BOM_FIELDS = {
    "primary_mpn", "manufacturer", "package", "status_observed", "interface",
    "electrical_limit", "estimated_load", "thermal_note", "source", "alternate",
    "risk",
}

REQUIRED_INPUT_FIELDS = {
    "id", "input", "owner", "status", "provisional_disposition",
    "evidence_required", "correction_path", "schedule_impact",
}


def validate_inputs(bom: dict, register: dict) -> list[str]:
    errors: list[str] = []
    if bom.get("document_id") != "OR-HW-014" or bom.get("revision", 0) < 1:
        errors.append("invalid rev-A BOM identity or revision")
    if bom.get("status") != "evaluation_selected_not_production_qualified":
        errors.append("BOM must explicitly deny production qualification")
    items = bom.get("items", [])
    functions = [item.get("function") for item in items]
    if len(functions) != len(set(functions)):
        errors.append("BOM functions must be unique")
    missing_functions = sorted(REQUIRED_FUNCTIONS - set(functions))
    if missing_functions:
        errors.append(f"required BOM functions missing: {missing_functions}")
    for item in items:
        function = item.get("function", "<unnamed>")
        missing = sorted(
            field for field in REQUIRED_BOM_FIELDS
            if not isinstance(item.get(field), str) or not item[field].strip()
        )
        if missing:
            errors.append(f"BOM function {function} lacks fields: {missing}")
        if not str(item.get("source", "")).startswith("https://"):
            errors.append(f"BOM function {function} lacks an HTTPS source")

    if register.get("document_id") != "OR-HW-016" or register.get("revision", 0) < 1:
        errors.append("invalid design-input register identity or revision")
    inputs = register.get("items", [])
    input_ids = [item.get("id") for item in inputs]
    if len(input_ids) != len(set(input_ids)):
        errors.append("design-input IDs must be unique")
    if len(inputs) < 1:
        errors.append("design-input register cannot be empty")
    for item in inputs:
        item_id = item.get("id", "<unnamed>")
        missing = sorted(
            field for field in REQUIRED_INPUT_FIELDS
            if not isinstance(item.get(field), str) or not item[field].strip()
        )
        if missing:
            errors.append(f"design input {item_id} lacks fields: {missing}")
    resolved = register.get("resolved_product_inputs", [])
    if not resolved:
        errors.append("resolved product inputs must be recorded")
    decisions = register.get("provisional_decisions", [])
    if not decisions:
        errors.append("provisional decisions must be explicit")
    for decision in decisions:
        decision_id = decision.get("id", "<unnamed>")
        for field in ("decision", "recommended", "impact"):
            if not isinstance(decision.get(field), str) or not decision[field].strip():
                errors.append(f"product decision {decision_id} lacks {field}")
        if not isinstance(decision.get("alternatives"), list) or not decision["alternatives"]:
            errors.append(f"product decision {decision_id} lacks alternatives")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("bom", type=Path)
    parser.add_argument("register", type=Path)
    args = parser.parse_args()
    load = lambda path: json.loads(path.read_text(encoding="utf-8"))
    errors = validate_inputs(load(args.bom), load(args.register))
    for error in errors:
        print(f"ERROR: {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
