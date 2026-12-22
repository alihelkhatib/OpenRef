import re
from pathlib import Path

from tools.reva_headset import PARTS, net_path


def test_fixture_pad_assignments():
    board = (Path(__file__).parents[2] / "kicad/kicad.kicad_pcb").read_text()
    actual = {}
    for fp in board.split('\n\t(footprint "')[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', fp)[1]
        if ref in PARTS:
            for pad in fp.split('\n\t\t(pad "')[1:]:
                number = pad.split('"')[0]
                if not number:  # Separate stencil aperture.
                    continue
                actual[ref, number] = re.search(r'\(net "([^"]+)"', pad)[1]
    assert actual == {(ref, str(i)): net_path(net) for ref, part in PARTS.items()
                      for i, net in enumerate(part[2], 1)}
    assert [actual["J501", str(i)] for i in range(1, 5)] == [
        net_path(n) for n in ("MIC_P", "MIC_RETURN", "EAR_P", "EAR_N")]
    assert PARTS["R501"][0] == "2k21"
    assert PARTS["R505"][2] == ("MIC_RETURN", "GND")
    assert PARTS["C502"][2] == ("MIC_P", "IN1P")
    assert PARTS["C503"][2] == ("MIC_RETURN", "IN1M")
    assert PARTS["R502"][0] == PARTS["R503"][0] == "47R"
    assert board.count("\n\t(segment") >= 10


def test_grounded_mute_and_esd():
    assert PARTS["U6"][2] == ("V_CODEC", "MUTE_IN_P", "EAR_P", "GND", "CODEC_MUTE_N",
                              "GND", "CODEC_MUTE_N", "GND", "EAR_N", "MUTE_IN_N")
    assert PARTS["R504"][2] == ("CODEC_MUTE_N", "GND")
    pins = PARTS["D501"][2]
    assert pins[:5] == ("MIC_P", "MIC_RETURN", "GND", "EAR_P", "EAR_N")
    assert pins == pins[::-1]
