#!/usr/bin/env python3
"""Check the Prototype 1 Rev-A BSP constants against OR-HW-015."""

from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ALLOCATION = ROOT / "hardware/prototype1-wearable/stm32h563-reva-pin-allocation.json"
HEADER = ROOT / "firmware/system/targets/prototype1/openref_prototype1_reva_board.h"

SIGNAL_MACROS = {
    "SAI1_MCLK_A": "OPENREF_REVA_PIN_SAI1_MCLK_A",
    "SAI1_SD_B": "OPENREF_REVA_PIN_SAI1_SD_B",
    "SAI1_FS_A": "OPENREF_REVA_PIN_SAI1_FS_A",
    "SAI1_SCK_A": "OPENREF_REVA_PIN_SAI1_SCK_A",
    "SAI1_SD_A": "OPENREF_REVA_PIN_SAI1_SD_A",
    "AUD_SCLK": "OPENREF_REVA_PIN_AUD_SCLK",
    "AUD_COPI": "OPENREF_REVA_PIN_AUD_COPI",
    "AUD_CIPO": "OPENREF_REVA_PIN_AUD_CIPO",
    "AUD_CSN": "OPENREF_REVA_PIN_AUD_CSN",
    "AUD_REQ_N": "OPENREF_REVA_PIN_AUD_REQ_N",
    "RADIO_RESET_REQ_N": "OPENREF_REVA_PIN_RADIO_RESET_REQ_N",
    "CODEC_I2C_SCL": "OPENREF_REVA_PIN_CODEC_I2C_SCL",
    "CODEC_I2C_SDA": "OPENREF_REVA_PIN_CODEC_I2C_SDA",
    "CODEC_RESET_N": "OPENREF_REVA_PIN_CODEC_RESET_N",
    "CODEC_PG": "OPENREF_REVA_PIN_CODEC_PG",
    "CODEC_MUTE_REQUEST_N": "OPENREF_REVA_PIN_CODEC_MUTE_REQUEST_N",
    "AUDIO_CAPTURE_READY": "OPENREF_REVA_PIN_AUDIO_CAPTURE_READY",
    "PLAYBACK_COMMIT": "OPENREF_REVA_PIN_PLAYBACK_COMMIT",
}

DMA_CONSTANTS = {
    "GPDMA1_Channel0": "OPENREF_REVA_DMA_SAI1_TX_CHANNEL",
    "GPDMA1_Channel1": "OPENREF_REVA_DMA_SAI1_RX_CHANNEL",
    "GPDMA1_Channel2": "OPENREF_REVA_DMA_SPI1_TX_CHANNEL",
    "GPDMA1_Channel3": "OPENREF_REVA_DMA_SPI1_RX_CHANNEL",
}


def validate(
    allocation_path: Path = ALLOCATION,
    header_path: Path = HEADER,
) -> list[str]:
    allocation = json.loads(allocation_path.read_text(encoding="utf-8"))
    header = header_path.read_text(encoding="utf-8")
    errors: list[str] = []
    pins = {item["signal"]: item for item in allocation["pins"]}

    for signal, macro in SIGNAL_MACROS.items():
        item = pins.get(signal)
        if item is None:
            errors.append(f"allocation missing BSP signal {signal}")
            continue
        match = re.search(
            rf"#define\s+{macro}\s+\(\(openref_reva_pin_t\)"
            rf"\{{OPENREF_REVA_PORT_([A-H]),\s*(\d+)u\}}\)",
            header,
        )
        if match is None:
            errors.append(f"header missing parseable {macro}")
            continue
        actual = f"P{match.group(1)}{match.group(2)}"
        if actual != item["pin"]:
            errors.append(f"{signal} BSP pin {actual} != allocation {item['pin']}")
        if signal in {
            "AUD_REQ_N",
            "RADIO_RESET_REQ_N",
            "CODEC_RESET_N",
            "CODEC_MUTE_REQUEST_N",
            "AUDIO_CAPTURE_READY",
            "PLAYBACK_COMMIT",
        } and item["direction"] not in {"output", "open_drain_output"}:
            errors.append(f"{signal} is not an output in the allocation")

    channels = allocation.get("rules", {}).get("dma_channels", {})
    for channel_name, constant in DMA_CONSTANTS.items():
        if channel_name not in channels:
            errors.append(f"allocation missing {channel_name}")
            continue
        expected = int(channel_name.removeprefix("GPDMA1_Channel"))
        match = re.search(rf"{constant}\s*=\s*(\d+)", header)
        if match is None or int(match.group(1)) != expected:
            errors.append(f"{constant} must be {expected}")

    if allocation.get("device") != "STM32H563ZIT6" or allocation.get("package") != "LQFP144":
        errors.append("BSP is only qualified against STM32H563ZIT6 LQFP144")
    return errors


def main() -> int:
    errors = validate()
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("Prototype 1 Rev-A BSP contract valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
