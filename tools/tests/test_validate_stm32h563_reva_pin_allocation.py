import copy
import json
from pathlib import Path

from validate_stm32h563_reva_pin_allocation import validate_allocation


ROOT = Path(__file__).parents[2]
ALLOCATION = ROOT / "hardware/prototype1-wearable/stm32h563-reva-pin-allocation.json"


def load() -> dict:
    return json.loads(ALLOCATION.read_text(encoding="utf-8"))


def test_controlled_allocation_is_conflict_free() -> None:
    assert validate_allocation(load()) == []


def test_duplicate_pin_is_rejected() -> None:
    data = copy.deepcopy(load())
    next(pin for pin in data["pins"] if pin["signal"] == "CODEC_IRQ_N")["pin"] = "PE13"
    assert any("duplicate MCU pins" in error for error in validate_allocation(data))


def test_wrong_proven_spi_mapping_is_rejected() -> None:
    data = copy.deepcopy(load())
    next(pin for pin in data["pins"] if pin["signal"] == "AUD_CIPO")["af"] = 6
    assert any("AUD_CIPO expected" in error for error in validate_allocation(data))


def test_multiple_pin_pairs_on_one_i2c_peripheral_are_rejected() -> None:
    data = copy.deepcopy(load())
    for signal in ("GAUGE_I2C_SCL", "GAUGE_I2C_SDA"):
        next(pin for pin in data["pins"] if pin["signal"] == signal)["peripheral"] = "I2C1"
    errors = validate_allocation(data)
    assert any("I2C1 has multiple SCL or SDA" in error for error in errors)


def test_dma_channel_conflict_is_rejected() -> None:
    data = copy.deepcopy(load())
    data["rules"]["dma_channels"]["GPDMA1_Channel3"] = "GPDMA1_REQUEST_SPI1_TX"
    assert any("DMA channel/request allocation" in error for error in validate_allocation(data))
