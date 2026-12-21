import ast
from pathlib import Path
import re

from tools.reva_power import PARTS, SUPERVISOR, net_path
from tools import reva_link
from tools import reva_radio

ROOT = Path(__file__).parents[2]


def test_radio_domain():
    pins = reva_radio.PARTS["U2"][2]
    assert len(pins) == 48
    assert pins[17] is pins[23] is None
    assert pins[24:26] == ("V_RADIO", "V_RADIO")
    assert pins[2] == reva_radio.PORT["R801"][2][0] == "RF_50OHM"
    assert pins[43:] == ("GND",)*5
    for name in reva_radio.B:
        assert reva_radio.net_path(name+"_B") == reva_link.net_path(name+"_B")
        assert reva_radio.net_path(name+"_B") != reva_link.net_path(name+"_A")


def test_pack_harness():
    assert PARTS["J101"][2] == ("VBAT_PROTECTED", "GND", "PACK_NTC")
    assert {r for r, part in PARTS.items() if "PACK_NTC" in part[2]} == {"J101", "TP115"}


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
        if key not in (PARTS | SUPERVISOR) or key == "J101":  # Replaces two-terminal coupon input.
            continue
        actual, _, nets, *_ = (PARTS | SUPERVISOR)[key]
        assert actual == value.removesuffix("#TRMPBF").removesuffix("F")
        assert {str(i): n for i, n in enumerate(nets, 1) if n} == {
            i: names.get(n, n) for i, n in pins.items()}


def test_regulator_configuration():
    assert SUPERVISOR["U8"][2] == (
        "GND", "AUDIO_PG", "AUDIO_AUX", "GND", "AUDIO_FB", None,
        "AUDIO_RAW", "AUDIO_RAW", "AUDIO_L2", "GND", "AUDIO_L1",
        "VSYS_SWITCHED", "VSYS_SWITCHED", "AUDIO_EN", "GND")
    assert SUPERVISOR["R280"][0] == "470k 1%"
    assert SUPERVISOR["R281"][0] == "150k 1%"
    assert SUPERVISOR["R283"][2] == ("AUDIO_RAW", "V_AUDIO")
    for ref, n, rail in (("U7", 270, "RADIO"), ("U9", 290, "CODEC")):
        en = rail + "_EN"
        g = "GND"
        assert SUPERVISOR[ref][2] == (en, g, rail+"_CFG", g, rail+"_CFG3", rail+"_RAW",
                                     rail+"_LX2", g, rail+"_LX1", "VSYS_SWITCHED", g)
        assert SUPERVISOR[f"R{n}"][0] == "36k5 1%"
        assert SUPERVISOR[f"R{n}"][2] == (rail+"_CFG", g)
        assert SUPERVISOR[f"R{n+1}"][2] == (en, g)
        assert SUPERVISOR[f"R{n+3}"][:3:2] == ("16k2 1%", (rail+"_CFG3",g))
        assert SUPERVISOR[f"R{n+2}"][2] == (rail+"_RAW", "V_"+rail)
        assert SUPERVISOR[f"L{n}"][2] == (rail+"_LX1", rail+"_LX2")


def test_runtime_gate():
    assert SUPERVISOR["U204"][2] == (None, "SHIP_INT_N", "GND", "SHIP_IRQ", "V_ALWAYS_ON")
    assert SUPERVISOR["Q102"][2] == ("KILL_GATE", "GND", "SHIP_KILL_N")
    assert SUPERVISOR["R117"][2] == ("VSYS_BLOCKED", "V_ALWAYS_ON")
    assert SUPERVISOR["U202"][2] == ("RUN_ARMED", "RUN_REQUEST", "GND", "SYSTEM_EN", "V_ALWAYS_ON")
    supply = "V_ALWAYS_ON"
    assert SUPERVISOR["U203"][2] == ("RUN_REQUEST", supply, None, "GND",
                                     "RUN_ARMED", "UV_OK", supply, supply)
    assert SUPERVISOR["R202"][2] == ("RUN_REQUEST", "GND")
    assert PARTS["U104"][2][2] == "SYSTEM_EN"
    assert net_path("SYSTEM_EN") == "/SYSTEM_EN"


def test_pack_entry_board():
    board = (ROOT / "kicad/kicad.kicad_pcb").read_text()
    assert '(layer "In1.Cu")' in board and '(filled_polygon' in board
    assert '"In2.Cu" signal' in board
    actual = {}
    for fp in board.split('\n\t(footprint "')[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', fp)[1]
        if ref == "SW1":
            assert fp.count('(net "/06_controls_status/PTT_N")') == 2
            assert fp.count('(net "/GND")') == 2
        if ref == "SW2":
            assert fp.count('(net "/POWER_BUTTON_N")') == 2
            assert fp.count('(net "/GND")') == 2
        if ref in PARTS or ref in SUPERVISOR or ref in reva_link.PARTS:
            for pad in fp.split('\n\t\t(pad "')[1:]:
                if pad.startswith('"'):
                    continue
                number = int(pad.split('"')[0])
                match = re.search(r'\(net "([^"]+)"', pad.split('\n\t\t)')[0])
                actual[ref, number] = match[1] if match else None
    expected = {}
    for ref, part in (PARTS | SUPERVISOR | reva_link.PARTS).items():
        resolve = reva_link.net_path if ref in reva_link.PARTS else net_path
        for pin, name in enumerate(part[2], 1):
            expected[ref, pin] = resolve(name) if name else f"unconnected-({ref}-Pad{pin})"
    assert actual == expected


def test_translator_straps():
    for ref, direction in [("U4", "GND"), ("U5", "V_AUDIO")]:
        nets = reva_link.PARTS[ref][2]
        assert nets[0] == "V_AUDIO" and nets[-1] == "V_RADIO"
        assert nets[1:3] == (direction, direction)
        assert nets[7:9] == ("GND", "GND")
        assert nets[13] == nets[14] == f"OE{ref[1]}_N"
        assert ("V_AUDIO", nets[13]) in [p[2] for p in reva_link.PARTS.values() if p[0] == "47k"]
