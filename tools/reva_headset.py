"""Sheet 05 fixture and harness. Coordinates in mm."""
from uuid import uuid5, NAMESPACE_URL

PORT = ("MIC_P", "MIC_RETURN", "EAR_P", "EAR_N")
PAD = "TestPoint:TestPoint_Pad_D1.0mm"
RES = "Resistor_SMD:R_0402_1005Metric"
PARTS = {
    "J501": ("HARNESS", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
             PORT, 49, 23, 90),
    "R501": ("2k21", RES, ("MIC_P", "BIAS_SRC"), 49, 31, -90),
    "TP505": ("BIAS_SRC", PAD, ("BIAS_SRC",), 49, 34, 0),
}
for i, net in enumerate(PORT):
    PARTS[f"TP{501+i}"] = (net, PAD, (net,), 49 + 2.54*i, 27, 0)
for i, side in enumerate(("P", "N")):
    a, b = "DAC_" + side, "MUTE_IN_" + side
    y = 34 + 2.5*i
    PARTS[f"R{502+i}"] = ("47R", RES, (a, b), 61, y, 0)
    PARTS[f"TP{506+2*i}"] = (a, PAD, (a,), 58, y, 0)
    PARTS[f"TP{507+2*i}"] = (b, PAD, (b,), 64, y, 0)


def uid(key):
    return str(uuid5(NAMESPACE_URL, "openref/reva/05/" + key))


def symbols():
    font = '(effects (font (size 1 1)))'
    library = []
    for count in (1, 2, 3, 4, 5, 6, 8, 10, 16):
        name = f"Port{count}"
        pins = " ".join(
            f'(pin passive line (at -5.08 {-i*2.54} 0) (length 2.54) '
            f'(name "~" {font}) (number "{i+1}" {font}))' for i in range(count))
        library.append(f'''(symbol "OpenRef:{name}" (in_bom yes) (on_board yes)
          (property "Reference" "X" (at 0 2.54 0) {font})
          (property "Value" "{name}" (at 0 -12.7 0) {font})
          (symbol "{name}_1_1" (rectangle (start -2.54 1.27) (end 2.54 {1.27-count*2.54})
          (stroke (width 0) (type default)) (fill (type none))) {pins}))''')
    return " ".join(library)


def schematic(lines, path, parts=PARTS):
    font = '(effects (font (size 1 1)))'
    lines[-1] = "(lib_symbols " + symbols() + ")"
    for i, (ref, (value, footprint, nets, *_)) in enumerate(parts.items()):
        x, y = 76.2 + 50.8*(i%3), 63.5 + 20.32*(i//3)
        if parts is not PARTS:
            x, y = 101.6 + 76.2*(i%4), 91.44 + 33.02*(i//4)
            if "U4" in parts:
                y += 15.24*(i//4)
        lines.append(f'''(symbol (lib_id "OpenRef:Port{len(nets)}") (at {x} {y} 0)
          (unit 1) (in_bom yes) (on_board yes) (uuid {uid(ref)})
          (property "Reference" "{ref}" (at {x} {y-2.54} 0) {font})
          (property "Value" "{value}" (at {x+10.16} {y} 0) {font})
          (property "Footprint" "{footprint}" (at {x} {y} 0) (effects (font (size 1 1)) hide))''')
        for j in range(len(nets)):
            lines.append(f'(pin "{j+1}" (uuid {uid(ref+":"+str(j))}))')
        lines.append(f'(instances (project "kicad" (path "{path}" (reference "{ref}") (unit 1)))))')
        for j, net in enumerate(nets):
            if net is None:
                lines.append(f'(no_connect (at {x-5.08:.2f} {y+j*2.54:.2f}) (uuid {uid(ref+"NC")}))')
                continue
            lines.append(f'(label "{net}" (at {x-5.08:.2f} {y+j*2.54:.2f} 180) '
                         f'(effects (font (size 1 1)) (justify right bottom)) (uuid {uid(ref+net)}))')


def place(board, add, pcb):
    groups = {}
    for ref, (value, footprint, nets, x, y, angle) in PARTS.items():
        fp = add(board, ref, value, *footprint.split(":"), x, y, rotation=angle)
        fp.Reference().SetVisible(False)
        for i, name in enumerate(nets, 1):
            groups.setdefault(name, []).append(fp.FindPadByNumber(str(i)))
    for name, pads in groups.items():
        net = pcb.NETINFO_ITEM(board, "/05_codec_headset/" + name)
        board.Add(net)
        pads.sort(key=lambda p: p.GetPosition().x + p.GetPosition().y)
        for pad in pads:
            pad.SetNet(net)
        for a, b in zip(pads, pads[1:]):
            track = pcb.PCB_TRACK(board)
            track.SetStart(a.GetPosition())
            track.SetEnd(b.GetPosition())
            track.SetWidth(pcb.FromMM(0.2))
            track.SetLayer(pcb.F_Cu)
            track.SetNet(net)
            board.Add(track)
