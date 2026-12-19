import re
from pathlib import Path

from tools.reva_headset import PARTS


def test_fixture_pad_assignments():
    board = (Path(__file__).parents[2] / "kicad/kicad.kicad_pcb").read_text()
    actual = {}
    for fp in board.split('\n\t(footprint "')[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', fp)[1]
        if ref in PARTS:
            for pad in fp.split('\n\t\t(pad "')[1:]:
                number = pad.split('"')[0]
                actual[ref, number] = re.search(r'\(net "/05_codec_headset/([^"]+)"', pad)[1]
    assert actual == {(ref, str(i)): net for ref, part in PARTS.items()
                      for i, net in enumerate(part[2], 1)}
    assert [actual["J501", str(i)] for i in range(1, 5)] == [
        "MIC_P", "MIC_RETURN", "EAR_P", "EAR_N"]
    assert PARTS["R501"][0] == "2k21"
    assert PARTS["R502"][0] == PARTS["R503"][0] == "47R"
    assert board.count("\n\t(segment") >= 10
