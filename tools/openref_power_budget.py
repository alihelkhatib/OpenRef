#!/usr/bin/env python3
"""Evaluate an OpenRef wearable power budget from explicit assumptions."""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
from typing import Any


VALID_EVIDENCE_CLASSES = {"assumed", "datasheet", "measured"}


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_config(path: Path) -> dict[str, Any]:
    value = json.loads(
        path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    if not isinstance(value, dict):
        raise ValueError("power budget root must be an object")
    return value


def _evidence_class(value: Any, label: str, unmeasured: list[str]) -> str:
    evidence_class = str(value)
    if evidence_class not in VALID_EVIDENCE_CLASSES:
        raise ValueError(f"invalid evidence class for {label}")
    if evidence_class != "measured":
        unmeasured.append(label)
    return evidence_class


def _evaluate_single(config: dict[str, Any]) -> dict[str, Any]:
    battery = config["battery"]
    voltage_v = float(battery["nominal_voltage_v"])
    capacity_mah = float(battery["capacity_mah"])
    target_h = float(config["target_endurance_h"])
    if voltage_v <= 0.0 or capacity_mah <= 0.0 or target_h <= 0.0:
        raise ValueError("battery voltage, capacity, and endurance must be positive")

    unmeasured_inputs: list[str] = []
    _evidence_class(
        battery.get("capacity_evidence_class", "assumed"),
        "battery.capacity_mah",
        unmeasured_inputs,
    )
    reserve_product = 1.0
    reserve_factors: dict[str, float] = {}
    factor_evidence = battery.get("factor_evidence_class", {})
    for name, factor in battery["usable_capacity_factors"].items():
        value = float(factor)
        if not 0.0 < value <= 1.0:
            raise ValueError("usable-capacity factors must be in (0, 1]")
        reserve_product *= value
        reserve_factors[name] = value
        _evidence_class(
            factor_evidence.get(name, "assumed"),
            f"battery.usable_capacity_factors.{name}",
            unmeasured_inputs,
        )

    loads: list[dict[str, Any]] = []
    total_mw = 0.0
    for load in config["loads"]:
        duty = float(load.get("duty_cycle", 1.0))
        efficiency = float(load.get("conversion_efficiency", 1.0))
        if not 0.0 <= duty <= 1.0 or not 0.0 < efficiency <= 1.0:
            raise ValueError("duty must be in [0, 1] and efficiency in (0, 1]")
        if "power_mw" in load:
            rated_mw = float(load["power_mw"])
            if rated_mw < 0.0:
                raise ValueError("load power must be nonnegative")
            rail_mw = rated_mw * duty
        else:
            load_voltage = float(load["voltage_v"])
            load_current = float(load["current_ma"])
            if load_voltage < 0.0 or load_current < 0.0:
                raise ValueError("load voltage and current must be nonnegative")
            rail_mw = load_voltage * load_current * duty
        evidence_class = _evidence_class(
            load.get("evidence_class", "assumed"),
            f"loads.{load['name']}",
            unmeasured_inputs,
        )
        battery_mw = rail_mw / efficiency
        total_mw += battery_mw
        loads.append({
            "name": load["name"],
            "evidence": load["evidence"],
            "evidence_class": evidence_class,
            "rail_mw": round(rail_mw, 3),
            "battery_mw": round(battery_mw, 3),
        })

    if total_mw <= 0.0:
        raise ValueError("total average load must be positive")
    nominal_wh = voltage_v * capacity_mah / 1000.0
    usable_wh = nominal_wh * reserve_product
    endurance_h = usable_wh * 1000.0 / total_mw
    required_usable_wh = total_mw * target_h / 1000.0
    required_nominal_mah = required_usable_wh / (voltage_v * reserve_product) * 1000.0
    maximum_average_mw = usable_wh * 1000.0 / target_h
    return {
        "name": config["name"],
        "status": config["status"],
        "total_average_mw": round(total_mw, 3),
        "nominal_battery_wh": round(nominal_wh, 3),
        "usable_battery_wh": round(usable_wh, 3),
        "usable_capacity_fraction": round(reserve_product, 5),
        "usable_capacity_factors": reserve_factors,
        "estimated_endurance_h": round(endurance_h, 3),
        "target_endurance_h": target_h,
        "target_margin_h": round(endurance_h - target_h, 3),
        "maximum_average_mw_at_target": round(maximum_average_mw, 3),
        "load_headroom_factor": round(maximum_average_mw / total_mw, 3),
        "required_nominal_capacity_mah": round(required_nominal_mah, 1),
        "release_ready": not unmeasured_inputs,
        "unmeasured_inputs": unmeasured_inputs,
        "loads": loads,
    }


def evaluate(config: dict[str, Any]) -> dict[str, Any]:
    """Evaluate the baseline and any explicitly named operating cases.

    A case inherits the baseline loads and may override only load calculation
    fields. This keeps evidence and part attribution in one place while making
    idle, coordinator, talker, retry, and other production cases comparable.
    """
    result = _evaluate_single(config)
    cases = config.get("operating_cases", [])
    if not isinstance(cases, list):
        raise ValueError("operating_cases must be a list")
    if not cases:
        return result

    load_names = [str(load["name"]) for load in config["loads"]]
    if len(load_names) != len(set(load_names)):
        raise ValueError("baseline load names must be unique")
    seen_cases: set[str] = set()
    evaluated_cases: list[dict[str, Any]] = []
    allowed_overrides = {
        "duty_cycle", "conversion_efficiency", "power_mw",
        "voltage_v", "current_ma",
    }
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("each operating case must be an object")
        case_name = str(case.get("name", "")).strip()
        if not case_name or case_name in seen_cases:
            raise ValueError("operating case names must be non-empty and unique")
        seen_cases.add(case_name)
        overrides = case.get("load_overrides", {})
        if not isinstance(overrides, dict):
            raise ValueError(f"load_overrides for {case_name} must be an object")
        unknown_loads = set(overrides) - set(load_names)
        if unknown_loads:
            raise ValueError(
                f"unknown load override in {case_name}: {sorted(unknown_loads)}")

        case_config = copy.deepcopy(config)
        case_config.pop("operating_cases", None)
        case_config["name"] = case_name
        if "target_endurance_h" in case:
            case_config["target_endurance_h"] = case["target_endurance_h"]
        for load in case_config["loads"]:
            values = overrides.get(load["name"], {})
            if not isinstance(values, dict) or set(values) - allowed_overrides:
                raise ValueError(f"invalid load override for {load['name']}")
            if "power_mw" in values:
                load.pop("voltage_v", None)
                load.pop("current_ma", None)
            elif "voltage_v" in values or "current_ma" in values:
                load.pop("power_mw", None)
            load.update(values)
        case_result = _evaluate_single(case_config)
        case_result["description"] = str(case.get("description", ""))
        evaluated_cases.append(case_result)

    result["operating_cases"] = evaluated_cases
    worst = max(evaluated_cases, key=lambda item: item["total_average_mw"])
    result["worst_active_case"] = {
        "name": worst["name"],
        "total_average_mw": worst["total_average_mw"],
        "estimated_endurance_h": worst["estimated_endurance_h"],
        "target_margin_h": worst["target_margin_h"],
    }
    result["release_ready"] = result["release_ready"] and all(
        case["release_ready"] for case in evaluated_cases)
    result["unmeasured_inputs"] = sorted(set(
        result["unmeasured_inputs"] + [
            item for case in evaluated_cases for item in case["unmeasured_inputs"]
        ]
    ))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate an OpenRef power budget")
    parser.add_argument("config", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = evaluate(load_config(args.config))
    rendered = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
