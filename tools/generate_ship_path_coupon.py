"""Generate the OR-HW-020 ship-path coupon PCB and fabrication outputs.

Run with KiCad's bundled Python so the pcbnew module is available:
    H:\\KiCad\\bin\\python.exe tools\\generate_ship_path_coupon.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import pcbnew


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "hardware" / "prototype1-wearable" / "ship-path-coupon"
FAB = OUT / "fab"
KICAD = Path(sys.executable).resolve().parent.parent
FP = KICAD / "share" / "kicad" / "footprints"
CLI = KICAD / "bin" / "kicad-cli.exe"


def mm(x: float, y: float) -> pcbnew.VECTOR2I:
    return pcbnew.VECTOR2I_MM(x, y)


def load_fp(lib: str, name: str) -> pcbnew.FOOTPRINT:
    footprint = pcbnew.FootprintLoad(str(FP / f"{lib}.pretty"), name)
    if footprint is None:
        raise RuntimeError(f"Cannot load footprint {lib}:{name}")
    return footprint


def make_rpw(board: pcbnew.BOARD) -> pcbnew.FOOTPRINT:
    """TI RPW0010A recommended land pattern from package drawing 4225183/A."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID("OpenRef", "TI_RPW0010A_VQFN-HR-10_2x2mm"))
    positions = {
        "1": (-0.875, -0.75, 0.60, 0.25),
        "2": (-0.875, -0.25, 0.60, 0.25),
        "3": (-0.875, 0.25, 0.60, 0.25),
        "4": (-0.875, 0.75, 0.60, 0.25),
        "5": (-0.25, 0.875, 0.25, 0.60),
        "6": (0.25, 0.875, 0.25, 0.60),
        "7": (0.875, 0.75, 0.60, 0.25),
        "8": (0.875, 0.25, 0.60, 0.25),
        "9": (0.875, -0.25, 0.60, 0.25),
        "10": (0.875, -0.75, 0.60, 0.25),
    }
    for number, (x, y, sx, sy) in positions.items():
        pad = pcbnew.PAD(fp)
        pad.SetNumber(number)
        pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        pad.SetShape(pcbnew.PAD_SHAPE_ROUNDRECT)
        pad.SetRoundRectRadiusRatio(0.20)
        pad.SetSize(mm(sx, sy))
        pad.SetPosition(mm(x, y))
        pad.SetLayerSet(pad.SMDMask())
        fp.Add(pad)
    return fp


FOOTPRINTS = {
    "sot23": ("Package_TO_SOT_SMD", "SOT-23"),
    "tsot8": ("Package_TO_SOT_SMD", "TSOT-23-8"),
    "sc70_6": ("Package_TO_SOT_SMD", "SOT-363_SC-70-6"),
    "r0603": ("Resistor_SMD", "R_0603_1608Metric"),
    "r1206": ("Resistor_SMD", "R_1206_3216Metric"),
    "c0603": ("Capacitor_SMD", "C_0603_1608Metric"),
    "c0805": ("Capacitor_SMD", "C_0805_2012Metric"),
    "cp": ("Capacitor_SMD", "CP_Elec_6.3x5.8"),
    "header2": ("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical"),
    "header3": ("Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical"),
    "terminal2": ("TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"),
    "switch": ("Button_Switch_SMD", "SW_Push_1P1T_NO_CK_KSC6xxJ"),
    "tp": ("TestPoint", "TestPoint_Plated_Hole_D2.0mm"),
}


# (reference, value, footprint key, {pad number: net})
PARTS = [
    ("J1", "PACK 3.0-4.2V", "terminal2", {"1": "VBAT_SRC", "2": "GND"}),
    ("J2", "CURRENT LINK", "header2", {"1": "VBAT_SRC", "2": "VBAT"}),
    ("Q1", "DMP2035U-7", "sot23", {"1": "Q1_GATE", "2": "V_SHIP_IN", "3": "VBAT"}),
    ("U1", "LTC2955ITS8-1#TRMPBF", "tsot8", {"1": "GND", "2": "KILL", "3": "TMR", "4": "GND", "5": "PB_FILT", "6": "V_SHIP_IN", "7": "V_SHIP_ON_CTRL", "8": "INT_N"}),
    ("U2", "TPS22919DCKR", "sc70_6", {"1": "V_SHIP_IN", "2": "GND", "3": "V_SHIP_ON_CTRL", "5": "QOD", "6": "V_SHIP_OUT"}),
    ("U3", "TPS259470LRPWR", "rpw", {"1": "UVLO", "2": "OVLO", "3": "AUXOFF_N", "4": "FLT_N", "5": "V_SHIP_OUT", "6": "VSYS", "7": "DVDT", "8": "GND", "9": "ILM", "10": "ITIMER"}),
    ("Q2", "2N7002K-7", "sot23", {"1": "KILL_GATE", "2": "GND", "3": "KILL"}),
    ("SW1", "WAKE/FORCE OFF", "switch", {"1": "PB_RAW", "2": "GND"}),
    ("SW2", "KILL", "switch", {"1": "V_SHIP_OUT", "2": "KILL_SW"}),
    ("J3", "MCU STATE", "header3", {"1": "V_SHIP_OUT", "2": "KILL_GATE", "3": "GND"}),
    ("J4", "SYSTEM LOAD", "terminal2", {"1": "VSYS", "2": "GND"}),
    ("J5", "10K LOAD", "header2", {"1": "VSYS", "2": "LOAD10"}),
    ("J6", "100R LOAD", "header2", {"1": "VSYS", "2": "LOAD100"}),
    ("J7", "100UF LOAD", "header2", {"1": "VSYS", "2": "LOADCAP"}),
    ("R1", "100k", "r0603", {"1": "Q1_GATE", "2": "GND"}),
    ("R2", "1k", "r0603", {"1": "PB_RAW", "2": "PB_FILT"}),
    ("R3", "100k", "r0603", {"1": "V_SHIP_OUT", "2": "KILL"}),
    ("R4", "100k", "r0603", {"1": "V_SHIP_OUT", "2": "INT_N"}),
    ("R5", "100k", "r0603", {"1": "KILL_SW", "2": "KILL_GATE"}),
    ("R6", "1M", "r0603", {"1": "KILL_GATE", "2": "GND"}),
    ("R7", "1k", "r0603", {"1": "QOD", "2": "V_SHIP_OUT"}),
    ("R8", "160k", "r0603", {"1": "V_SHIP_OUT", "2": "UVLO"}),
    ("R9", "120k", "r0603", {"1": "UVLO", "2": "GND"}),
    ("R10", "332k", "r0603", {"1": "V_SHIP_OUT", "2": "OVLO"}),
    ("R11", "110k", "r0603", {"1": "OVLO", "2": "GND"}),
    ("R12", "4.42k", "r0603", {"1": "ILM", "2": "GND"}),
    ("R13", "100k", "r0603", {"1": "VSYS", "2": "FLT_N"}),
    ("R14", "100k", "r0603", {"1": "VSYS", "2": "AUXOFF_N"}),
    ("R18", "10k", "r1206", {"1": "LOAD10", "2": "GND"}),
    ("R19", "100R 0.75W", "r1206", {"1": "LOAD100", "2": "GND"}),
    ("C1", "10nF", "c0603", {"1": "PB_FILT", "2": "GND"}),
    ("C2", "680nF", "c0603", {"1": "TMR", "2": "GND"}),
    ("C3", "100nF", "c0603", {"1": "V_SHIP_IN", "2": "GND"}),
    ("C4", "1uF", "c0603", {"1": "V_SHIP_IN", "2": "GND"}),
    ("C5", "1uF", "c0603", {"1": "V_SHIP_OUT", "2": "GND"}),
    ("C6", "1uF", "c0603", {"1": "V_SHIP_OUT", "2": "GND"}),
    ("C7", "3.3nF", "c0603", {"1": "DVDT", "2": "GND"}),
    ("C8", "10nF", "c0603", {"1": "ITIMER", "2": "GND"}),
    ("C9", "10uF", "c0805", {"1": "VSYS", "2": "GND"}),
    ("C12", "100uF", "cp", {"1": "LOADCAP", "2": "GND"}),
]

TPS = [
    ("TP1", "VBAT_SRC"), ("TP2", "VBAT"), ("TP3", "V_SHIP_IN"),
    ("TP4", "V_SHIP_OUT"), ("TP5", "VSYS"), ("TP6", "V_SHIP_ON_CTRL"),
    ("TP7", "KILL"), ("TP8", "PB_FILT"), ("TP9", "INT_N"),
    ("TP10", "TMR"), ("TP11", "UVLO"), ("TP12", "OVLO"),
    ("TP13", "DVDT"), ("TP14", "ILM"), ("TP15", "ITIMER"),
    ("TP16", "FLT_N"), ("TP17", "AUXOFF_N"), ("TP18", "GND"),
]


def add_track(board: pcbnew.BOARD, net, start, end, layer, width=0.25):
    if start == end:
        return
    track = pcbnew.PCB_TRACK(board)
    track.SetNet(net)
    track.SetLayer(layer)
    track.SetWidth(pcbnew.FromMM(width))
    track.SetStart(start)
    track.SetEnd(end)
    board.Add(track)


def add_text(board: pcbnew.BOARD, value: str, x: float, y: float, size: float = 1.0):
    item = pcbnew.PCB_TEXT(board)
    item.SetText(value)
    item.SetPosition(mm(x, y))
    item.SetLayer(pcbnew.F_SilkS)
    item.SetTextSize(mm(size, size))
    item.SetTextThickness(pcbnew.FromMM(0.15))
    board.Add(item)


def generate_board() -> Path:
    board = pcbnew.BOARD()
    board.GetDesignSettings().m_MinClearance = pcbnew.FromMM(0.15)
    board.GetDesignSettings().m_TrackMinWidth = pcbnew.FromMM(0.20)
    board.GetDesignSettings().m_NetSettings.GetDefaultNetclass().SetClearance(pcbnew.FromMM(0.15))

    nets = sorted({net for _, _, _, pins in PARTS for net in pins.values()} | {n for _, n in TPS})
    netinfo = {}
    for name in nets:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni

    all_parts = list(PARTS)
    footprints = []
    # A single component row leaves an unobstructed fanout channel to the bus field.
    next_x = 6.0
    for i, (ref, value, fpkey, pins) in enumerate(all_parts):
        fp = make_rpw(board) if fpkey == "rpw" else load_fp(*FOOTPRINTS[fpkey])
        fp.SetReference(ref)
        fp.SetValue(value)
        if fpkey in {"header2", "header3"}:
            fp.SetOrientationDegrees(90)
        width = {
            "terminal2": 10.0, "header2": 5.0, "header3": 5.0,
            "switch": 8.0, "cp": 7.0,
            "r0603": 3.0, "r1206": 4.0, "c0603": 3.0, "c0805": 3.5,
        }.get(fpkey, 4.0)
        x = next_x + width / 2
        y = 12.0
        fp.SetPosition(mm(x, y))
        pad_count = len([p for p in fp.Pads() if p.GetNumber()])
        simple_fanout = fpkey in {"terminal2", "header2", "header3", "r0603", "r1206", "c0603", "c0805", "cp"}
        next_x += width + (3.0 if simple_fanout else max(4.0, 2.0 + 0.45 * pad_count))
        for pad in fp.Pads():
            if pad.GetNumber() in pins:
                pad.SetNet(netinfo[pins[pad.GetNumber()]])
        board.Add(fp)
        footprints.append(fp)

    bus_names = sorted(nets, key=lambda n: (n != "GND", n))
    bus_y_by_name = {name: 35.0 + index * 4.0 for index, name in enumerate(bus_names)}
    tp_x = next_x + 4.0
    for ref, net in TPS:
        fp = load_fp(*FOOTPRINTS["tp"])
        fp.SetReference(ref)
        fp.SetValue(net)
        fp.Reference().SetVisible(False)
        fp.SetPosition(mm(tp_x, bus_y_by_name[net]))
        for pad in fp.Pads():
            pad.SetNet(netinfo[net])
        board.Add(fp)
        footprints.append(fp)

    board_right = tp_x + 10.0
    board_bottom = max(bus_y_by_name.values()) + 5.0

    # Four unplated M3 mounting holes.
    for ref, x, y in [("H1", 3.5, 3.5), ("H2", board_right - 3.5, 3.5), ("H3", 3.5, board_bottom - 3.5), ("H4", board_right - 3.5, board_bottom - 3.5)]:
        hole = load_fp("MountingHole", "MountingHole_3.2mm_M3")
        hole.SetReference(ref)
        hole.SetPosition(mm(x, y))
        board.Add(hole)

    outline = [(1, 1), (board_right - 1, 1), (board_right - 1, board_bottom - 1), (1, board_bottom - 1), (1, 1)]
    for a, b in zip(outline, outline[1:]):
        shape = pcbnew.PCB_SHAPE(board)
        shape.SetShape(pcbnew.SHAPE_T_SEGMENT)
        shape.SetLayer(pcbnew.Edge_Cuts)
        shape.SetWidth(pcbnew.FromMM(0.05))
        shape.SetStart(mm(*a))
        shape.SetEnd(mm(*b))
        board.Add(shape)

    add_text(board, "OPENREF OR-HW-020 REV0.1 SHIP PATH COUPON", 5.0, 4.0, 1.2)
    add_text(board, "SERIAL: [ ] A   [ ] B   [ ] C", 5.0, 6.5, 1.0)
    add_text(board, "J2: FIT SHUNT NORMALLY; REMOVE ONLY TO INSERT uA METER", 15.0, 20.0, 0.9)
    for _, net in TPS:
        add_text(board, net, tp_x - 7.0, bus_y_by_name[net], 0.75)

    # Route every net: short F.Cu escape, a unique via, then one B.Cu bus.
    pad_groups = defaultdict(list)
    for fp in footprints:
        for pad in fp.Pads():
            if pad.GetNetname():
                pad_groups[pad.GetNetname()].append(pad)

    # Escape every pad horizontally away from its package. On each side, the
    # upper pad gets the outermost column so horizontal and vertical fanout
    # segments cannot cross one another.
    escape_x_by_pad = {}
    for fp in footprints:
        if fp.GetReference().startswith("TP"):
            continue
        pads = [p for p in fp.Pads() if p.GetNetname()]
        if not pads:
            continue
        cx = pcbnew.ToMM(fp.GetPosition().x)
        left = sorted([p for p in pads if pcbnew.ToMM(p.GetPosition().x) <= cx], key=lambda p: p.GetPosition().y)
        right = sorted([p for p in pads if pcbnew.ToMM(p.GetPosition().x) > cx], key=lambda p: p.GetPosition().y)
        min_x = min(pcbnew.ToMM(p.GetPosition().x) for p in pads)
        max_x = max(pcbnew.ToMM(p.GetPosition().x) for p in pads)
        x_values = [round(pcbnew.ToMM(p.GetPosition().x), 3) for p in pads]
        direct_drop = len(set(x_values)) == len(x_values)
        for rank, pad in enumerate(left):
            key = (fp.GetReference(), pad.GetNumber(), pad.GetPosition().x, pad.GetPosition().y)
            escape_x_by_pad[key] = pcbnew.ToMM(pad.GetPosition().x) if direct_drop else min_x - 1.0 - (len(left) - 1 - rank) * 0.65
        for rank, pad in enumerate(right):
            key = (fp.GetReference(), pad.GetNumber(), pad.GetPosition().x, pad.GetPosition().y)
            escape_x_by_pad[key] = pcbnew.ToMM(pad.GetPosition().x) if direct_drop else max_x + 1.0 + (len(right) - 1 - rank) * 0.65

        # Duplicate-number switch lands are the same physical terminal. Join
        # each pair locally so only one land needs a long route to the bus.
        by_number = defaultdict(list)
        for pad in pads:
            by_number[pad.GetNumber()].append(pad)
        for same_terminal in by_number.values():
            if len(same_terminal) > 1:
                first = same_terminal[0]
                for other in same_terminal[1:]:
                    add_track(board, first.GetNet(), first.GetPosition(), other.GetPosition(), pcbnew.F_Cu, 0.20)

    for net_index, name in enumerate(bus_names):
        bus_y = bus_y_by_name[name]
        points = []
        pads = [p for p in pad_groups[name] if not p.GetParentFootprint().GetReference().startswith("TP")]
        seen_terminals = set()
        for pad in pads:
            p = pad.GetPosition()
            fp = pad.GetParentFootprint()
            terminal = (fp.GetReference(), pad.GetNumber())
            if terminal in seen_terminals:
                continue
            seen_terminals.add(terminal)
            if fp.GetReference() == "U3" and pad.GetNumber() in {"5", "6"}:
                direction = -1.0 if pad.GetNumber() == "5" else 1.0
                mid = mm(pcbnew.ToMM(p.x), pcbnew.ToMM(p.y) + 1.5)
                escape_x = pcbnew.ToMM(p.x) + direction * 1.2
                elbow = mm(escape_x, pcbnew.ToMM(p.y) + 1.5)
                add_track(board, netinfo[name], p, mid, pcbnew.F_Cu, 0.20)
                add_track(board, netinfo[name], mid, elbow, pcbnew.F_Cu, 0.20)
            else:
                escape_x = escape_x_by_pad[(fp.GetReference(), pad.GetNumber(), p.x, p.y)]
                elbow = mm(escape_x, pcbnew.ToMM(p.y))
                add_track(board, netinfo[name], p, elbow, pcbnew.F_Cu, 0.20)
            via_pos = mm(escape_x, bus_y)
            add_track(board, netinfo[name], elbow, via_pos, pcbnew.F_Cu, 0.20)
            via = pcbnew.PCB_VIA(board)
            via.SetNet(netinfo[name])
            via.SetPosition(via_pos)
            via.SetWidth(pcbnew.FromMM(0.65))
            via.SetDrill(pcbnew.FromMM(0.30))
            board.Add(via)
            points.append(via_pos)
        # The through-hole test loop sits directly on its net bus.
        for pad in pad_groups[name]:
            if pad.GetParentFootprint().GetReference().startswith("TP"):
                points.append(pad.GetPosition())
        points.sort(key=lambda p: p.x)
        for a, b in zip(points, points[1:]):
            width = 0.80 if name in {"VBAT_SRC", "VBAT", "V_SHIP_IN", "V_SHIP_OUT", "VSYS", "GND"} else 0.25
            add_track(board, netinfo[name], a, b, pcbnew.B_Cu, width)

    board_path = OUT / "ship-path-coupon.kicad_pcb"
    pcbnew.SaveBoard(str(board_path), board)
    return board_path


def expand_results_template() -> None:
    rows = []
    tests = [
        ("01", "initial ship state", "V_SHIP_OUT", "V", "<=0.20"),
        ("02", "pushbutton wake/startup", "successful", "bool", "true"),
        ("03", "hardware hold 10 min", "successful", "bool", "true"),
        ("04", "normal MCU shutdown", "successful", "bool", "true"),
        ("05", "open-drain KILL", "successful", "bool", "true"),
        ("06", "hung KILL high forced off", "forced_off_delay", "s", "3.0..4.5"),
        ("07", "cycling", "successful_cycles", "count", "10"),
        ("08", "brownout recovery", "no_chatter", "bool", "true"),
        ("09", "configurable loads", "all_pass", "bool", "true"),
        ("10", "ship settled 60 s", "pack_current", "uA", "<=25.0"),
        ("11", "ship 24 h", "pack_current", "uA", "<=25.0"),
        ("12", "reverse-input containment", "successful", "bool", "true"),
    ]
    for coupon in "ABC":
        for voltage in (3.0, 3.7, 4.2):
            for test in tests:
                if test[0] in {"08", "12"} and voltage != 3.7:
                    continue
                rows.append([coupon, voltage, *test, "", "", ""])
    with (OUT / "PW-05-results.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["coupon", "input_V", "test_id", "condition", "measurement", "unit", "limit", "result", "raw_capture", "notes"])
        writer.writerows(rows)


def run_outputs(board_path: Path) -> None:
    if FAB.exists():
        shutil.rmtree(FAB)
    FAB.mkdir(parents=True)
    commands = [
        [CLI, "pcb", "drc", "--refill-zones", "--save-board", "--severity-all", "-o", FAB / "ship-path-coupon-drc.txt", board_path],
        [CLI, "pcb", "drc", "--severity-error", "--exit-code-violations", "-o", FAB / "ship-path-coupon-drc-errors.txt", board_path],
        [CLI, "pcb", "export", "gerbers", "-o", FAB, "-l", "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts", board_path],
        [CLI, "pcb", "export", "drill", "-o", FAB, "--format", "excellon", "--generate-map", "--map-format", "pdf", board_path],
        [CLI, "pcb", "export", "pos", "-o", FAB / "ship-path-coupon-pos.csv", "--format", "csv", "--units", "mm", board_path],
        [CLI, "pcb", "render", "-o", FAB / "ship-path-coupon-top.png", "--side", "top", "--quality", "high", "--width", "1800", "--height", "1200", board_path],
    ]
    logs = []
    for cmd in commands:
        completed = subprocess.run([str(v) for v in cmd], cwd=ROOT, text=True, capture_output=True)
        logs.append({"command": [str(v) for v in cmd], "returncode": completed.returncode, "stdout": completed.stdout, "stderr": completed.stderr})
        if completed.returncode != 0:
            raise RuntimeError(f"Output command failed ({completed.returncode}): {' '.join(str(v) for v in cmd)}\n{completed.stdout}\n{completed.stderr}")
    (FAB / "generation-log.json").write_text(json.dumps(logs, indent=2) + "\n", encoding="utf-8")

    fab_suffixes = {".gtl", ".gbl", ".gts", ".gbs", ".gto", ".gbo", ".gm1", ".drl", ".gbrjob"}
    archive = FAB / "OR-HW-020-REV01-fabrication.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(FAB.iterdir()):
            if path.suffix.lower() in fab_suffixes:
                zf.write(path, path.name)

    manifest = []
    for path in sorted(FAB.iterdir()):
        if path.is_file() and path.name != "SHA256SUMS.txt":
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            manifest.append(f"{digest}  {path.name}")
    (FAB / "SHA256SUMS.txt").write_text("\n".join(manifest) + "\n", encoding="utf-8")
    local_settings = OUT / "ship-path-coupon.kicad_prl"
    if local_settings.exists():
        local_settings.unlink()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    expand_results_template()
    run_outputs(generate_board())
