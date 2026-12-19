import copy
import json

import pytest

from tools.generate_reva_enclosure_mockup import DEFAULT_INPUT, render, validate


def parameters():
    return json.loads(DEFAULT_INPUT.read_text(encoding="utf-8"))


def test_repository_mockup_is_valid_and_explicitly_provisional():
    data = parameters()
    assert validate(data) == []
    output = render(data)
    assert "if ($preview) proxies();" in output
    assert "outer[2]-wall" in output
    assert "NOT A TOOLING OR ENCLOSURE RELEASE" in output
    assert "cube([52.0,86.0,1.6])" in output
    assert "cube([35.0,41.0,9.2])" in output


def test_oversize_board_is_rejected():
    data = copy.deepcopy(parameters())
    data["pcb_mm"][0] = 54.0
    assert any("axis 0" in error for error in validate(data))
    with pytest.raises(ValueError):
        render(data)


def test_clip_cannot_be_silently_frozen():
    data = copy.deepcopy(parameters())
    data["clip"]["included"] = True
    assert any("clip" in error for error in validate(data))
