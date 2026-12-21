#!/usr/bin/env python3
"""Validate the controlled STM32H563 rev-A pin/peripheral allocation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


REQUIRED_SIGNALS = {
    "SAI1_SD_B", "SAI1_FS_A", "SAI1_SCK_A", "SAI1_SD_A",
    "AUD_SCLK", "AUD_COPI", "AUD_CIPO", "AUD_CSN", "AUD_REQ_N",
    "AUD_RESET_N", "RADIO_RESET_REQ_N", "CODEC_I2C_SCL",
    "CODEC_I2C_SDA", "CODEC_IRQ_N", "CODEC_RESET_N",
    "CODEC_MUTE_REQUEST_N", "CODEC_PG", "MIC_BIAS_SENSE", "POWER_FAULT_N",
    "GAUGE_I2C_SCL", "GAUGE_I2C_SDA", "GAUGE_ALERT_N",
    "AUDIO_CAPTURE_READY", "PLAYBACK_COMMIT", "AUDIO_UART_TX",
    "AUDIO_UART_RX", "SWDIO", "SWCLK", "HSE_IN", "HSE_OUT",
}

EXPECTED = {
    "SAI1_SD_B": ("PE3", "SAI1", 6, "input"),
    "SAI1_FS_A": ("PE4", "SAI1", 6, "output"),
    "SAI1_SCK_A": ("PE5", "SAI1", 6, "output"),
    "SAI1_SD_A": ("PE6", "SAI1", 6, "output"),
    "AUD_SCLK": ("PA5", "SPI1", 5, "input"),
    "AUD_COPI": ("PB5", "SPI1", 5, "input"),
    "AUD_CIPO": ("PG9", "SPI1", 5, "output"),
    "AUD_CSN": ("PG10", "SPI1", 5, "input"),
    "CODEC_I2C_SCL": ("PB8", "I2C1", 4, "open_drain_bidirectional"),
    "CODEC_I2C_SDA": ("PB9", "I2C1", 4, "open_drain_bidirectional"),
    "GAUGE_I2C_SCL": ("PB10", "I2C2", 4, "open_drain_bidirectional"),
    "GAUGE_I2C_SDA": ("PB11", "I2C2", 4, "open_drain_bidirectional"),
    "AUDIO_UART_TX": ("PD8", "USART3", 7, "output"),
    "AUDIO_UART_RX": ("PD9", "USART3", 7, "input"),
}


def validate_allocation(data: dict) -> list[str]:
    errors: list[str] = []
    if data.get("document_id") != "OR-HW-015" or data.get("revision", 0) < 1:
        errors.append("invalid allocation document identity or revision")
    if data.get("device") != "STM32H563ZIT6" or data.get("package") != "LQFP144":
        errors.append("allocation must name STM32H563ZIT6 in LQFP144")
    pins = data.get("pins", [])
    physical = [entry.get("pin") for entry in pins]
    signals = [entry.get("signal") for entry in pins]
    duplicate_pins = sorted({pin for pin in physical if physical.count(pin) > 1})
    duplicate_signals = sorted({signal for signal in signals if signals.count(signal) > 1})
    if duplicate_pins:
        errors.append(f"duplicate MCU pins: {duplicate_pins}")
    if duplicate_signals:
        errors.append(f"duplicate signal assignments: {duplicate_signals}")
    by_signal = {entry.get("signal"): entry for entry in pins}
    missing = sorted(REQUIRED_SIGNALS - set(by_signal))
    if missing:
        errors.append(f"required signals missing: {missing}")
    for signal, expected in EXPECTED.items():
        entry = by_signal.get(signal, {})
        actual = (entry.get("pin"), entry.get("peripheral"), entry.get("af"), entry.get("direction"))
        if actual != expected:
            errors.append(f"{signal} expected {expected}, got {actual}")
    for entry in pins:
        if entry.get("required") and not entry.get("reset_owner"):
            errors.append(f"required signal {entry.get('signal')} lacks reset owner")
    for peripheral in ("I2C1", "I2C2", "I2C3", "I2C4"):
        assigned = [entry for entry in pins if entry.get("peripheral") == peripheral]
        scl = [entry for entry in assigned if str(entry.get("signal", "")).endswith("_SCL")]
        sda = [entry for entry in assigned if str(entry.get("signal", "")).endswith("_SDA")]
        if len(scl) > 1 or len(sda) > 1:
            errors.append(f"{peripheral} has multiple SCL or SDA pin assignments")
        if bool(scl) != bool(sda):
            errors.append(f"{peripheral} must allocate SCL and SDA together")
    rules = data.get("rules", {})
    if rules.get("audio_sample_rate_hz") != 16000 or rules.get("audio_word_bits") != 16:
        errors.append("audio framing must remain 16 kHz/16 bit")
    dma = str(rules.get("dma_requirement", ""))
    for requirement in ("SAI1 A TX", "SAI1 B RX", "SPI1 RX", "SPI1 TX"):
        if requirement not in dma:
            errors.append(f"DMA requirement absent: {requirement}")
    expected_dma = {
        "GPDMA1_Channel0": "GPDMA1_REQUEST_SAI1_A transmit",
        "GPDMA1_Channel1": "GPDMA1_REQUEST_SAI1_B receive",
        "GPDMA1_Channel2": "GPDMA1_REQUEST_SPI1_TX",
        "GPDMA1_Channel3": "GPDMA1_REQUEST_SPI1_RX",
    }
    if rules.get("dma_channels") != expected_dma:
        errors.append("DMA channel/request allocation does not match the proven H563 adapter")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("allocation", type=Path)
    args = parser.parse_args()
    data = json.loads(args.allocation.read_text(encoding="utf-8"))
    errors = validate_allocation(data)
    for error in errors:
        print(f"ERROR: {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
