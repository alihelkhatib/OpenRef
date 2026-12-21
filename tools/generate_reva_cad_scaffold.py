"""Generate the Prototype 1 Rev-A mechanical/placement CAD scaffold.

This intentionally creates an unrouted placement study.  It is not a
fabrication release: unresolved components and vendor reference circuits must
be captured in the schematic before connectivity can be imported and routed.

Run with KiCad's bundled Python:
    <kicad-install>/bin/python.exe tools/generate_reva_cad_scaffold.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pcbnew


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "kicad" / "kicad.kicad_pcb"
MANIFEST = ROOT / "hardware" / "prototype1-wearable" / "reva-cad-scaffold.json"
KICAD = Path(pcbnew.__file__).resolve().parents[3]
FOOTPRINTS = KICAD / "share" / "kicad" / "footprints"
CUSTOM = ROOT / "hardware" / "prototype1-wearable" / "cad" / "OpenRef-FGM230SB.pretty"
STACKUP_ID = "JLC04161H-3313"
# Published 1.6 mm bench construction. KiCad's Python binding does not
# expose the individual items of the board stackup descriptor.
STACKUP = '''		(stackup
			(layer "F.SilkS" (type "Top Silk Screen"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (thickness 0.03048) (epsilon_r 3.8))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "prepreg") (thickness 0.0994) (material "3313") (epsilon_r 4.1))
			(layer "In1.Cu" (type "copper") (thickness 0.0152))
			(layer "dielectric 2" (type "core") (thickness 1.265) (material "FR4") (epsilon_r 4.6))
			(layer "In2.Cu" (type "copper") (thickness 0.0152))
			(layer "dielectric 3" (type "prepreg") (thickness 0.0994) (material "3313") (epsilon_r 4.1))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.03048) (epsilon_r 3.8))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen"))
			(dielectric_constraints yes)
		)
'''


def mm(x: float, y: float) -> pcbnew.VECTOR2I:
    return pcbnew.VECTOR2I_MM(x, y)


def load(lib: str, name: str, *, custom: bool = False) -> pcbnew.FOOTPRINT:
    root = CUSTOM if custom else FOOTPRINTS / f"{lib}.pretty"
    if lib == "OpenRef":
        root = ROOT / "kicad" / "OpenRef.pretty"
    fp = pcbnew.FootprintLoad(str(root), name)
    if fp is None:
        raise RuntimeError(f"cannot load footprint {root}:{name}")
    return fp


def add_footprint(board, reference, value, lib, name, x, y, *, custom=False, rotation=0):
    fp = load(lib, name, custom=custom)
    fp.SetReference(reference)
    fp.SetValue(value)
    fp.SetPosition(mm(x, y))
    fp.SetOrientationDegrees(rotation)
    board.Add(fp)
    return fp


def line(board, start, end, layer=pcbnew.Edge_Cuts, width=0.05):
    item = pcbnew.PCB_SHAPE(board)
    item.SetShape(pcbnew.SHAPE_T_SEGMENT)
    item.SetLayer(layer)
    item.SetWidth(pcbnew.FromMM(width))
    item.SetStart(mm(*start))
    item.SetEnd(mm(*end))
    board.Add(item)


def rectangle(board, x1, y1, x2, y2, layer, width=0.25):
    for start, end in [
        ((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)),
        ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1)),
    ]:
        line(board, start, end, layer, width)


def text(board, value, x, y, layer=pcbnew.F_SilkS, size=1.0):
    item = pcbnew.PCB_TEXT(board)
    item.SetText(value)
    item.SetPosition(mm(x, y))
    item.SetLayer(layer)
    item.SetTextSize(mm(size, size))
    item.SetTextThickness(pcbnew.FromMM(0.15))
    board.Add(item)


def generate() -> None:
    # pcbnew assigns UUIDs while objects are loaded/created. A fixed seed makes
    # repeated generation byte-for-byte stable and prevents source diff churn.
    pcbnew.KIID.SeedGenerator(0x4F524856)
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    # The selected FGM230 module land pattern has 0.141 mm diagonal copper
    # separation at four castellated corners, so the scaffold uses a 0.10 mm
    # absolute minimum.  Final production rules require CM review.
    board.GetDesignSettings().m_MinClearance = pcbnew.FromMM(0.10)
    board.GetDesignSettings().m_TrackMinWidth = pcbnew.FromMM(0.15)
    board.GetDesignSettings().m_NetSettings.GetDefaultNetclass().SetClearance(pcbnew.FromMM(0.10))

    # A 52 x 86 mm provisional PCB fits inside the 55 x 90 mm body envelope.
    # The 1.5 mm perimeter allowance is explicitly provisional, not tooling data.
    outline = [(20, 20), (72, 20), (72, 106), (20, 106), (20, 20)]
    for start, end in zip(outline, outline[1:]):
        line(board, start, end)

    # Placement/keepout study zones.  These are drawings rather than copper
    # keepouts because their exact dimensions still require physical evidence.
    mechanical = json.loads((ROOT / "mechanical/prototype1-reva/mockup-parameters.json").read_text())
    bx, by, _ = mechanical["battery_proxy_mm"]
    body_height = mechanical["outer_mm"][1]
    ptt_y = 63 - body_height/2 + mechanical["ptt_center_from_top_mm"]
    if 63 + by/2 >= 86:
        raise ValueError("Battery proxy intrudes into RF study area")
    zones = [
        ("HEADSET / ESD", 22, 22, 70, 32),
        ("AUDIO ANALOG", 48, 32, 70, 55),
        ("PROCESSORS / LINK", 22, 43, 58, 78),
        ("POWER", 22, 32, 46, 43),
        ("CONTROLS", 63, ptt_y-4, 71, 83),
        ("BATTERY SHADOW (REAR)", 46-bx/2, 63-by/2, 46+bx/2, 63+by/2),
        ("RF / ANTENNA KEEPOUT", 22, 86, 70, 104),
    ]
    for label, x1, y1, x2, y2 in zones:
        rectangle(board, x1, y1, x2, y2, pcbnew.Dwgs_User, 0.2)
        text(board, label, x1 + 1, y1 + 1.5, pcbnew.Dwgs_User, 0.75)

    # Selected package envelopes.  Values are evaluation selections from
    # OR-HW-014; placement remains provisional until schematic review.
    parts = [
        ("U1", "STM32H563ZIT6", "Package_QFP", "LQFP-144_20x20mm_P0.5mm", 38.25, 62, False, 0),
        ("U2", "FGM230SB27HGN3", "OpenRef-FGM230SB", "FGM230SB27HGN3", 35, 94, True, 0),
        ("U3", "TAC5111IRGER", "Package_DFN_QFN", "Texas_RGE0024C_VQFN-24-1EP_4x4mm_P0.5mm_EP2.1x2.1mm", 58, 42, False, 0),
        ("U4", "SN74AXC4T245PWR", "Package_SO", "TSSOP-16_4.4x5mm_P0.65mm", 54, 62, False, 90),
        ("U5", "SN74AXC4T245PWR", "Package_SO", "TSSOP-16_4.4x5mm_P0.65mm", 54, 70, False, 90),
        ("U6", "TS5A22364DGSR", "Package_SO", "MSOP-10_3x3mm_P0.5mm", 67.8, 39, False, 0),
        ("U7", "TPS63900DSKR RADIO", "OpenRef", "TI_DSK0010A_WSON-10", 46, 79.5, False, 0),
        ("U9", "TPS63900DSKR CODEC", "OpenRef", "TI_DSK0010A_WSON-10", 30, 79.5, False, 0),
        ("SW1", "PTT KSC222JLFS", "Button_Switch_SMD", "SW_Push_1P1T_NO_CK_KSC6xxJ", 67, ptt_y, False, 90),
        ("SW2", "POWER KSC222JLFS", "Button_Switch_SMD", "SW_Push_1P1T_NO_CK_KSC6xxJ", 67, 70.5, False, 90),
    ]
    for ref, value, lib, name, x, y, custom, rotation in parts:
        if ref not in {"U4", "U5", "U6", "U7", "U9"}:
            add_footprint(board, ref, value, lib, name, x, y, custom=custom, rotation=rotation)

    for reference, x, y in [("H1", 23.5, 23.5), ("H2", 68.5, 23.5), ("H3", 23.5, 102.5), ("H4", 68.5, 102.5)]:
        fp = add_footprint(board, reference, "M2 PROVISIONAL", "MountingHole", "MountingHole_2.2mm_M2", x, y)
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_BOARD_ONLY)
        fp.Reference().SetVisible(False)

    from reva_power import place_power
    place_power(board, add_footprint, pcbnew, audio=True)
    place_power(board, add_footprint, pcbnew)
    from reva_power import reva_regulators, net_path
    reva_regulators.place(board, add_footprint, pcbnew, net_path)
    import reva_radio
    reva_radio.place(board, add_footprint, pcbnew)
    import reva_mcu
    reva_mcu.place(board, add_footprint, pcbnew)
    import reva_codec
    from reva_headset import net_path as audio_net_path
    reva_codec.place(board, add_footprint, pcbnew, audio_net_path)
    import reva_haptic
    reva_haptic.place(board, add_footprint, pcbnew)
    reva_codec.place_bus(board, add_footprint, pcbnew, audio_net_path)
    reva_codec.place_control(board, add_footprint, pcbnew, audio_net_path)
    reva_regulators.place_enables(board, add_footprint, pcbnew, net_path)
    reva_codec.place_safety(board, add_footprint, pcbnew)
    text(board, "NOT ROUTED - NOT FOR FABRICATION", 39, 85, size=.85)
    text(board, "TOP / HEADSET", 40, 21.5, pcbnew.Dwgs_User, 0.8)
    text(board, "BOTTOM / ANTENNA", 38, 104.5, pcbnew.Dwgs_User, 0.8)

    from generate_reva_schematic_scaffold import stable_uuid, PARTS, SUPERVISOR, CONTROLS, LINK
    from reva_headset import PARTS as headset, uid
    for sheet, group in (("01", PARTS), ("02", SUPERVISOR | reva_radio.RESET | reva_regulators.ENABLE_PARTS | reva_codec.SAFETY_PARTS), ("05", headset | reva_codec.PARTS | reva_codec.BUS_PARTS | reva_codec.CONTROL_PARTS),
                         ("06", CONTROLS | reva_haptic.PARTS), ("07", LINK), ("03", reva_radio.PARTS),
                         ("08", reva_radio.PORT), ("04", reva_mcu.PARTS)):
        for ref, (_, library_id, signals, *_) in group.items():
            fp = board.FindFootprintByReference(ref)
            fp.SetFPID(pcbnew.LIB_ID(*library_id.split(":")))
            path = pcbnew.KIID_PATH()
            for key in (stable_uuid("file/root"), stable_uuid(f"root/sheet/{sheet}"), uid(ref)):
                path.append(pcbnew.KIID(key))
            fp.SetPath(path)
            for pin, signal in enumerate(signals, 1):
                if signal is None:
                    nc = pcbnew.NETINFO_ITEM(board, f"unconnected-({ref}-Pad{pin})")
                    board.Add(nc)
                    fp.FindPadByNumber(str(pin)).SetNet(nc)
    # Include the module and conducted port, stop before the antenna study.
    plane = pcbnew.ZONE(board)
    plane.SetLayer(pcbnew.In1_Cu)
    plane.SetNet(board.FindNet("/GND"))
    plane.SetLocalClearance(pcbnew.FromMM(.2))
    plane.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    outline = plane.Outline()
    outline.NewOutline()
    for x, y in [(20.6,20.6),(71.4,20.6),(71.4,85.5),(49,85.5),(49,101.5),
                 (24,101.5),(24,85.5),(20.6,85.5)]:
        outline.Append(mm(x,y))
    board.Add(plane)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(OUT), board)
    board_text = OUT.read_text(encoding="utf-8")
    if board_text.count("\t(setup\n") != 1 or "(stackup" in board_text:
        raise RuntimeError("unexpected KiCad setup while setting bench stackup")
    OUT.write_text(board_text.replace("\t(setup\n", "\t(setup\n" + STACKUP, 1), encoding="utf-8")

    manifest = {
        "document_id": "OR-HW-021",
        "revision": 1,
        "status": "placement_scaffold_not_fabrication_release",
        "generated_output": "kicad/kicad.kicad_pcb",
        "board_outline_mm": {"width": 52, "height": 86, "provisional": True},
        "bench_stackup": {"id": STACKUP_ID, "reference": "https://jlcpcb.com/impedance",
                          "nominal_thickness_mm": 1.6, "rf_reference_layer": "In1.Cu"},
        "source_contracts": ["OR-HW-005", "OR-HW-006", "OR-HW-009", "OR-HW-014", "OR-HW-015", "OR-HW-016"],
        "placed_evaluation_parts": [part[1] for part in parts],
        "release_blockers": [
            "complete reviewed eight-sheet schematic and import its connectivity",
            "vendor-reference passives, magnetics, clocks, and decoupling",
            "TPS63070 RNM package assembly and stencil review",
            "approved battery interconnect and measured pack envelope",
            "approved headset connector PCB/panel interface and strain relief",
            "selected antenna, match, exact keepout, and body-worn placement evidence",
            "haptic, LED, and their driver/protection selections",
            "stackup, impedance rules, creepage/clearance rules, and CM DFM review",
            "ERC, routed-board DRC, assembly drawings, BOM, position data, and fabrication review",
        ],
        "coupon_assumption": {
            "disposition": "assumed_successful_for_v1_development_by_product_owner",
            "evidence_class": "program_assumption_not_measured_repository_evidence",
            "effect": "ship-path architecture may be carried into the full-board schematic; PW-05 records are not rewritten as measured passes",
        },
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    generate()
