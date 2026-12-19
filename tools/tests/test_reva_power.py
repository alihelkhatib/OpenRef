import ast
from pathlib import Path
import re

from tools.reva_power import PARTS, SUPERVISOR, net_path

ROOT = Path(__file__).parents[2]


def test_coupon_pin_map_and_values():
    tree = ast.parse((ROOT / "tools/generate_ship_path_coupon.py").read_text(encoding="utf-8"))
    coupon = next(ast.literal_eval(node.value) for node in tree.body
                  if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "PARTS")
    names = dict(VBAT="VBAT_PROTECTED", V_SHIP_IN="V_PACK_POLARIZED",
                 V_SHIP_OUT="V_SHIP_ON", V_SHIP_ON_CTRL="SHIP_ENABLE",
                 PB_RAW="POWER_BUTTON_N", INT_N="SHIP_INT_N", KILL="SHIP_KILL_N",
                 Q1_GATE="Q_GATE", VSYS="VSYS_BLOCKED")
    for ref, value, _, pins in coupon:
        key = ref[0] + str(100 + int(ref[1:])) if ref[1:].isdigit() else ""
        if key not in PARTS:
            continue
        actual, _, nets, *_ = PARTS[key]
        assert actual == value.removesuffix("#TRMPBF").removesuffix("F")
        assert {str(i): n for i, n in enumerate(nets, 1) if n} == {
            i: names.get(n, n) for i, n in pins.items()}


def test_pack_entry_board():
    board = (ROOT / "kicad/kicad.kicad_pcb").read_text()
    actual = {}
    for fp in board.split('\n\t(footprint "')[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', fp)[1]
        if ref == "SW2":
            assert fp.count('(net "/POWER_BUTTON_N")') == 2
            assert fp.count('(net "/GND")') == 2
        if ref in PARTS or ref in SUPERVISOR:
            for pad in fp.split('\n\t\t(pad "')[1:]:
                number = int(pad.split('"')[0])
                match = re.search(r'\(net "([^"]+)"', pad.split('\n\t\t)')[0])
                actual[ref, number] = match[1] if match else None
    assert actual == {(r, i): net_path(n) if n else None
                      for r, a in (PARTS | SUPERVISOR).items() for i, n in enumerate(a[2], 1)}
