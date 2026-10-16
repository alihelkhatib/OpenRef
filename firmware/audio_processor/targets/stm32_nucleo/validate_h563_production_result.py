#!/usr/bin/env python3
"""Validate an STM32H563 OpenRef production-peripheral benchmark result."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ZERO_FIELDS = (
    "encode_failures",
    "decode_failures",
    "process_failures",
    "deadline_misses",
    "rx_overruns",
    "tx_underruns",
    "audio_dma_errors",
    "spi_errors",
    "spi_queue_overflows",
    "corrupted_buffers",
    "stale_buffers",
)


def validate(
    result: Any,
    require_full: bool = True,
    expect_timeout_recovery: bool = False,
    expect_data_fault_recovery: bool = False,
    expect_queue_pressure: bool = False,
) -> list[str]:
    if not isinstance(result, dict):
        return ["root must be a JSON object"]
    errors: list[str] = []
    expected = {
        "schema": "openref-audio-benchmark-v1",
        "benchmark_version": 1,
        "target": "NUCLEO-H563ZI",
        "execution_mode": "paced-target",
        "production_peripheral_harness": True,
        "sample_rate_hz": 16000,
        "channel_count": 1,
        "sample_format": "signed-16-bit-pcm",
        "frame_duration_us": 10000,
        "codec_frame_bytes": 40,
        "encoder_count": 1,
        "decoder_count": 5,
        "plc_period_packets": 97,
        "processing_budget_us": 8000,
    }
    for field, wanted in expected.items():
        if result.get(field) != wanted or type(result.get(field)) is not type(wanted):
            errors.append(f"{field} must equal {wanted!r}")

    for field in ZERO_FIELDS:
        if expect_timeout_recovery and field == "spi_errors":
            continue
        if expect_data_fault_recovery and field in ("corrupted_buffers", "stale_buffers"):
            continue
        if expect_queue_pressure and field == "spi_queue_overflows":
            continue
        if result.get(field) != 0:
            errors.append(f"{field} must equal 0")
    for field in (
        "warmup_blocks", "requested_blocks", "completed_blocks",
        "total_blocks_processed", "plc_calls", "block_processing_us",
        "maximum_total_us", "maximum_jitter_us", "average_jitter_us",
        "spi_transfers", "audio_rx_events", "audio_tx_events",
        "stack_high_water_bytes", "elapsed_us",
    ):
        value = result.get(field)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            errors.append(f"{field} must be a non-negative integer")

    if expect_timeout_recovery:
        timeouts = result.get("spi_timeouts")
        recoveries = result.get("spi_recoveries")
        if not isinstance(timeouts, int) or isinstance(timeouts, bool) or timeouts < 1:
            errors.append("spi_timeouts must be at least 1 in recovery mode")
        if recoveries != timeouts:
            errors.append("spi_recoveries must equal spi_timeouts in recovery mode")
        if result.get("spi_errors") != timeouts:
            errors.append("spi_errors must equal spi_timeouts in recovery mode")
    elif result.get("spi_timeouts", 0) != 0 or result.get("spi_recoveries", 0) != 0:
        errors.append("SPI timeout/recovery counters must equal 0 in nominal mode")

    if expect_data_fault_recovery:
        if result.get("corrupted_buffers") != 1:
            errors.append("corrupted_buffers must equal 1 in data-fault recovery mode")
        if result.get("stale_buffers") != 1:
            errors.append("stale_buffers must equal 1 in data-fault recovery mode")

    if expect_queue_pressure and result.get("spi_queue_overflows") != 3:
        errors.append("spi_queue_overflows must equal 3 in queue-pressure mode")

    warmup = result.get("warmup_blocks")
    requested = result.get("requested_blocks")
    completed = result.get("completed_blocks")
    total = result.get("total_blocks_processed")
    if all(isinstance(value, int) and not isinstance(value, bool)
           for value in (warmup, requested, completed, total)):
        if completed != requested:
            errors.append("completed_blocks must equal requested_blocks")
        if total != warmup + requested:
            errors.append("total_blocks_processed must equal warmup plus requested")
        interval = 2 * expected["plc_period_packets"]
        first_multiple = max(1, (warmup - 1 + interval - 1) // interval)
        last_multiple = (warmup + requested - 2) // interval
        expected_plc = max(0, last_multiple - first_multiple + 1)
        if result.get("plc_calls") != expected_plc:
            errors.append(f"plc_calls must equal {expected_plc}")
        expected_spi = result.get("expected_spi_transfers", 0)
        if "expected_spi_transfers" in result and (
            not isinstance(expected_spi, int)
            or isinstance(expected_spi, bool)
            or expected_spi < 0
        ):
            errors.append("expected_spi_transfers must be a non-negative integer")
        wanted_spi = expected_spi if isinstance(expected_spi, int) and expected_spi > 0 else total
        if result.get("spi_transfers", -1) != wanted_spi:
            errors.append(f"spi_transfers must equal {wanted_spi}")
        if expected_spi > 0 and result.get("spi_transfer_shortfall") != 0:
            errors.append("spi_transfer_shortfall must equal 0")
        elif "spi_transfer_shortfall" in result and result.get("spi_transfer_shortfall") != 0:
            errors.append("spi_transfer_shortfall must equal 0")
        for field in ("audio_rx_events", "audio_tx_events"):
            if result.get(field, -1) < total:
                errors.append(f"{field} must cover every processed block")

    maximum = result.get("maximum_total_us")
    if isinstance(maximum, int) and not isinstance(maximum, bool) and not 0 < maximum < 8000:
        errors.append("maximum_total_us must be positive and below 8000")
    stack = result.get("stack_high_water_bytes")
    if isinstance(stack, int) and not isinstance(stack, bool) and not 0 < stack < 32768:
        errors.append("stack_high_water_bytes must be within the 32 KiB probe")
    if result.get("complete") is not True:
        errors.append("complete must be true")
    if result.get("passed") is not True:
        errors.append("passed must be true")

    if require_full:
        if warmup != 1000:
            errors.append("full run warmup_blocks must equal 1000")
        if requested != 180000:
            errors.append("full run requested_blocks must equal 180000")
        if result.get("elapsed_us", 0) < 1_800_000_000:
            errors.append("full run elapsed_us must cover at least 30 minutes")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    parser.add_argument("--smoke", action="store_true",
                        help="allow reduced warmup/block counts and duration")
    parser.add_argument("--expect-timeout-recovery", action="store_true",
                        help="require an injected SPI timeout and bounded recovery")
    parser.add_argument("--expect-data-fault-recovery", action="store_true",
                        help="require one injected CRC fault and one stale sequence")
    parser.add_argument("--expect-queue-pressure", action="store_true",
                        help="require the bounded three-frame queue overflow test")
    args = parser.parse_args()
    try:
        result = json.loads(args.result.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}")
        return 2
    errors = validate(
        result,
        require_full=not args.smoke,
        expect_timeout_recovery=args.expect_timeout_recovery,
        expect_data_fault_recovery=args.expect_data_fault_recovery,
        expect_queue_pressure=args.expect_queue_pressure,
    )
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        return 1
    print(f"PASS {args.result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
