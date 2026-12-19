import json
from pathlib import Path

from tools.validate_prototype1_reva_bsp_contract import ALLOCATION, HEADER, validate


def test_repository_bsp_matches_allocation() -> None:
    assert validate() == []


def test_pin_drift_is_rejected(tmp_path: Path) -> None:
    header = tmp_path / "board.h"
    header.write_text(
        HEADER.read_text(encoding="utf-8").replace(
            "OPENREF_REVA_PORT_D, 1u", "OPENREF_REVA_PORT_D, 2u"
        ),
        encoding="utf-8",
    )
    assert any(
        "CODEC_MUTE_REQUEST_N BSP pin PD2" in error
        for error in validate(ALLOCATION, header)
    )


def test_missing_dma_channel_is_rejected(tmp_path: Path) -> None:
    data = json.loads(ALLOCATION.read_text(encoding="utf-8"))
    del data["rules"]["dma_channels"]["GPDMA1_Channel3"]
    allocation = tmp_path / "allocation.json"
    allocation.write_text(json.dumps(data), encoding="utf-8")
    assert any("missing GPDMA1_Channel3" in error for error in validate(allocation, HEADER))
