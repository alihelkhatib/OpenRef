"""Build the Rev A Bench 01 quote package with KiCad 10's bundled Python."""

import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pcbnew

from reva_bench_population import HOLD_OUT

ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / "kicad/kicad.kicad_pcb"
SCH = PCB.with_suffix(".kicad_sch")
NAME = "openref-rev-a-bench-01"
LAYERS = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"
CAPACITORS = {
    ("0402", "100n"): ("GRM155R71C104KA88D", "100 nF, 16 V, X7R, 10%"),
    ("0402", "1u"): ("GRM155R61A105KE15D", "1 µF, 10 V, X5R, 10%"),
    ("0603", "3.3n"): ("GRM188R71H332KA01D", "3.3 nF, 50 V, X7R, 10%"),
    ("0603", "10n"): ("GRM188R71H103KA01D", "10 nF, 50 V, X7R, 10%"),
    ("0603", "100n"): ("GRM188R71C104KA01D", "100 nF, 16 V, X7R, 10%"),
    ("0603", "680n"): ("GRM188R71A684KA61D", "680 nF, 10 V, X7R, 10%"),
    ("0603", "1u"): ("GRM188R71A105KA61D", "1 µF, 10 V, X7R, 10%"),
    ("0603", "2u2"): ("GRM188R71A225KE15D", "2.2 µF, 10 V, X7R, 10%"),
    ("0603", "4u7"): ("GRM188R61A475KE15D", "4.7 µF, 10 V, X5R, 10%"),
    ("0603", "10u"): ("GRM188R61A106KE69D", "10 µF, 10 V, X5R, 10%"),
    ("0805", "10u"): ("GRM21BR61A106KE19L", "10 µF, 10 V, X5R, 10%"),
    ("0805", "22u"): ("GRM21BR61C226ME44L", "22 µF, 16 V, X5R, 20%"),
}
EXACT = {
    "D501": ("Texas Instruments", "TPD4E02B04DQAR"),
    "D601": ("Nexperia", "PMEG2010ER,115"),
    "J501": ("Samtec", "TSW-104-07-G-S"),
    "J801": ("Hirose", "U.FL-R-SMT-1(10)"),
    "L270": ("Bourns", "SRN3015TA-2R2M"),
    "L280": ("Coilcraft", "XFL4020-152MEC"),
    "L290": ("Bourns", "SRN3015TA-2R2M"),
    "R501": ("Panasonic", "ERJ-2RKF2211X"),
    "R502": ("Panasonic", "ERJ-2RKF47R0X"),
    "R503": ("Panasonic", "ERJ-2RKF47R0X"),
    "SW1": ("Littelfuse / C&K", "31B12132FPLFS"),
    "SW2": ("Littelfuse / C&K", "31B12132FPLFS"),
    "U1": ("STMicroelectronics", "STM32H563ZIT6"),
    "U2": ("Silicon Labs", "FGM230SB27HGN3"),
    "U101": ("Analog Devices", "LTC2955ITS8-1#TRMPBF"),
}
CATALOG = {
    "FGM230SB27HGN3": "C7191055",
    "SRN3015TA-2R2M": "C5362464",
    "STM32H563ZIT6": "C6807803",
    "TPS259470LRPWR": "C3662793",
    "TPS63070RNMR": "C109322",
    "TPS63900DSKR": "C1518762",
    "XFL4020-152MEC": "C3033018",
}


def procurement(ref, value, footprint):
    if ref in EXACT:
        return (*EXACT[ref], value)
    if ref.startswith("Q"):
        return "Diodes Incorporated", value, value
    if ref.startswith("U"):
        return "Texas Instruments", value.split()[0], value
    match = re.fullmatch(r"(?:Capacitor|Resistor)_SMD:[CR]_(0402|0603|0805)_\w+", footprint)
    if not match:
        raise ValueError(f"Unmapped procurement item {ref}: {value} / {footprint}")
    size = match[1]
    if ref.startswith("C"):
        mpn, spec = CAPACITORS[size, value]
        return "Murata", mpn, spec
    resistance = value.split()[0].split("_")[0].upper()
    resistance = re.sub(r"^(\d+)\.(\d+)([RKM])$", r"\1\3\2", resistance)
    if resistance == "0R":
        return "Yageo", f"RC{size}JR-070RL", value
    if not re.fullmatch(r"\d+(?:[RKM]\d*)", resistance):
        raise ValueError(f"Invalid resistor value at {ref}: {value}")
    return "Yageo", f"RC{size}FR-07{resistance}L", f"{value}, 1%"


def ref_key(ref):
    m = re.fullmatch(r"([A-Z]+)(\d+)", ref)
    return m[1], int(m[2])


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def stable_zip(path, entries):
    with ZipFile(path, "w") as archive:
        for item in sorted(entries):
            info = ZipInfo(item.name, (2020, 1, 1, 0, 0, 0))
            archive.writestr(info, item.read_bytes(), compress_type=ZIP_DEFLATED)


def export(cli, stage):
    def run(*args):
        result = subprocess.run([str(cli), *map(str, args)], cwd=ROOT,
                                capture_output=True, text=True, encoding="utf-8")
        if result.returncode:
            report = Path(args[args.index("-o")+1]) if "-o" in args else None
            details = report.read_text(encoding="utf-8") if report and report.is_file() else ""
            raise RuntimeError(f"KiCad failed: {args}\n{result.stdout}{result.stderr}{details}")
        return result.stdout

    board = pcbnew.LoadBoard(str(PCB))
    origin = board.GetDesignSettings().GetAuxOrigin()
    assert pcbnew.ToMM(origin) == (20, 106)
    assert board.GetCopperLayerCount() == 4
    logs, fab, paste = (stage / d for d in ("checks", "fab", "stencil"))
    for folder in (logs, fab, paste):
        folder.mkdir()
    run("sch", "erc", "--severity-all", "--exit-code-violations", "-o", logs / "erc.rpt", SCH)
    drc = run("pcb", "drc", "--schematic-parity", "--all-track-errors", "--severity-all",
              "--exit-code-violations", "-o", logs / "drc.rpt", PCB)
    if not all(f"Found 0 {kind}" in drc for kind in
               ("violations", "unconnected items", "schematic parity issues")):
        raise ValueError(drc)
    xml = stage / "connectivity.xml"
    run("sch", "export", "netlist", "--format", "kicadxml", "-o", xml, SCH)
    from check_reva_export import check
    check(xml)
    xml.unlink()

    footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
    assert {r for r, fp in footprints.items() if fp.GetAttributes() & pcbnew.FP_DNP} == set(HOLD_OUT)
    fitted = set()
    classified = defaultdict(list)
    for ref in sorted(footprints, key=ref_key):
        fp = footprints[ref]
        value, footprint = fp.GetValue(), fp.GetFPIDAsString()
        if ref.startswith(("TP", "H")):
            continue
        if ref == "J101":
            maker, mpn, spec = "", "", "Bench harness wires soldered to the three plated pads"
            state, note = "HAND WIRE", "Pin 1 +, pin 2 return, pin 3 leave open with a bench supply"
        else:
            maker, mpn, spec = procurement(ref, value, footprint)
            if ref in HOLD_OUT:
                state, note = "DNP", HOLD_OUT[ref]
            elif ref == "J501":
                state, note = "HAND FIT", "Align pin 1 to MIC_P. Fit for headset fixture tests only."
            else:
                assert fp.GetAttributes() & pcbnew.FP_SMD
                state, note = "SMT", ""
                fitted.add(ref)
                if ref == "R308":
                    note = "Fit for assembly. Holds radio reset active."
        classified[state, maker, mpn, spec, footprint, note].append(ref)

    write_csv(stage / f"{NAME}-BOM.csv",
              ("Population","Designators","Qty","Manufacturer","MPN","Specification","Footprint","Notes"),
              ((state, ",".join(refs), len(refs), maker, mpn, spec, pkg, note)
               for (state,maker,mpn,spec,pkg,note),refs in sorted(classified.items())))
    write_csv(stage / f"{NAME}-SMT-BOM.csv",
              ("Comment","Designator","Footprint","Manufacturer Part Number","LCSC Part #"),
              ((spec, ",".join(refs), pkg.split(":")[-1], mpn, CATALOG.get(mpn,""))
               for (state,maker,mpn,spec,pkg,note),refs in sorted(classified.items()) if state == "SMT"))
    raw = stage / "kiCad-positions.csv"
    run("pcb","export","pos","--format","csv","--units","mm","--side","both",
        "--smd-only","--exclude-fp-th","--exclude-dnp","--use-drill-file-origin","-o",raw,PCB)
    with raw.open(encoding="utf-8",newline="") as stream:
        positions = [row for row in csv.DictReader(stream) if row["Ref"] in fitted]
    raw.unlink()
    if len(positions) != len(fitted) or {row["Ref"] for row in positions} != fitted:
        raise ValueError("SMT BOM and native placements differ")
    for row in positions:
        fp = footprints[row["Ref"]]
        x,y = pcbnew.ToMM(fp.GetPosition()-origin)
        assert abs(x - float(row["PosX"])) < .001 and abs(-y - float(row["PosY"])) < .001
        assert 0 < x < 52 and 0 < -y < 86
        assert fp.IsFlipped() == (row["Side"] == "bottom")
    positions.sort(key=lambda row: ref_key(row["Ref"]))
    write_csv(stage / f"{NAME}-CPL.csv", ("Designator","Mid X","Mid Y","Layer","Rotation"),
              ((p["Ref"],p["PosX"],p["PosY"],"Bottom" if p["Side"]=="bottom" else "Top",
                f'{float(p["Rot"]) % 360:.3f}') for p in positions))
    def pad_location(ref):
        fp = footprints[ref]
        pad = fp.FindPadByNumber("1")
        x,y = pcbnew.ToMM(pad.GetPosition()-origin)
        return x,-y
    write_csv(stage / f"{NAME}-pin1-audit.csv", ("Designator","Layer","Pad 1 X","Pad 1 Y"),
              ((p["Ref"],p["Side"],*pad_location(p["Ref"])) for p in positions
               if p["Ref"].startswith(("U","Q","D","SW","J"))))
    write_csv(stage / f"{NAME}-probe-map.csv", ("Designator","Layer","X (mm)","Y (mm)","PCB net"),
              ((ref,"Bottom" if fp.IsFlipped() else "Top",*pad_location(ref),
                fp.FindPadByNumber("1").GetNetname())
               for ref in sorted(footprints,key=ref_key)
               if ref.startswith("TP") for fp in (footprints[ref],)))

    run("pcb","export","gerbers","--layers",LAYERS,"--use-drill-file-origin",
        "--check-zones","-o",fab,PCB)
    run("pcb","export","drill","--drill-origin","plot","--excellon-separate-th",
        "--generate-report","--report-path",logs / "drill.rpt","-o",fab,PCB)
    run("pcb","export","ipcd356","-o",stage / f"{NAME}-netlist.d356",PCB)
    board_files = list(fab.iterdir())
    if len(board_files) != 12 or len(list(fab.glob("*.drl"))) != 2:
        raise ValueError(f"Unexpected Gerber/drill sets: {[p.name for p in board_files]}")
    profile = next(fab.glob("*.gm1")).read_text(encoding="ascii")
    points = re.findall(r"^X(\d+)Y(\d+)D0([12])\*$",profile,re.M)
    corners = {(int(x),int(y)) for x,y,_ in points}
    if len(points)!=8 or corners!={(0,0),(0,86000000),(52000000,0),(52000000,86000000)}:
        raise ValueError("Gerber profile does not match the 52 × 86 mm unit and placement origin")
    npth = next(fab.glob("*-NPTH.drl")).read_text(encoding="ascii")
    if "T1C2.200" not in npth or set(re.findall(r"^X.*$",npth,re.M)) != {
            "X3.5Y3.5","X3.5Y82.5","X48.5Y3.5","X48.5Y82.5"}:
        raise ValueError("Unexpected nonplated mounting hole diameters or centres")
    stable_zip(stage / f"{NAME}-Gerbers.zip", board_files)

    # Stencil data contains only first-pass fitted pads. DNP links retain
    # copper and mask in the fabrication plots for subsequent hand fit.
    paste_layers = (pcbnew.F_Paste, pcbnew.B_Paste)
    for ref,fp in footprints.items():
        if ref not in fitted:
            for pad in fp.Pads():
                layers = pad.GetLayerSet()
                for layer in paste_layers:
                    layers.RemoveLayer(layer)
                pad.SetLayerSet(layers)
    with tempfile.TemporaryDirectory(prefix="openref-stencil-") as temp:
        paste_board = Path(temp) / f"{NAME}-stencil.kicad_pcb"
        pcbnew.SaveBoard(str(paste_board),board)
        run("pcb","export","gerbers","--layers","F.Paste,B.Paste",
            "--use-drill-file-origin","-o",paste,paste_board)
    stencils = [p for p in paste.iterdir() if p.suffix in (".gtp",".gbp")]
    if len(stencils) != 2:
        raise ValueError("Expected front and back paste Gerbers")
    stable_zip(stage / f"{NAME}-stencils.zip",stencils)
    fit_top = sum(p["Side"]=="top" for p in positions)
    source_files = [PCB, SCH, PCB.with_suffix(".kicad_pro"), PCB.with_suffix(".kicad_dru"),
                    *sorted((PCB.parent / "sheets").glob("*.kicad_sch"))]
    manifest = {
        "revision": NAME, "purpose": "bench quote and CAM review",
        "order_status": "pending user authorization and fabricator review",
        "kicad": run("version").strip(),
        "source_lf_sha256": {p.relative_to(ROOT).as_posix():
                             hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                             for p in source_files},
        "stackup": "JLC04161H-3313", "nominal_thickness_mm": 1.6,
        "outline_mm": [52,86], "origin": "lower-left, top view; X right and Y up; bottom X not mirrored",
        "erc_drc_unrouted_parity": [0,0,0,0],
        "population": {"smt_top": fit_top, "smt_bottom": len(fitted)-fit_top,
                       "dnp": sorted(HOLD_OUT,key=ref_key), "manual": ["J101","J501"]},
    }
    (stage / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n",encoding="utf-8")
    hashes = [(hashlib.sha256(p.read_bytes()).hexdigest(),p.relative_to(stage).as_posix())
              for p in sorted(stage.rglob("*")) if p.is_file()]
    (stage / "SHA256SUMS").write_text("".join(f"{digest}  {name}\n" for digest,name in hashes),
                                      encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True,help="New or existing package directory")
    parser.add_argument("--kicad-cli",type=Path,default=Path(sys.executable).with_name("kicad-cli.exe"))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="openref-bench-") as temp:
        stage = Path(temp)
        export(args.kicad_cli.resolve(),stage)
        shutil.copytree(stage,args.output,dirs_exist_ok=True)
