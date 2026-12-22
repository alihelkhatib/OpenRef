"""Sheet 05 fixture and harness. Coordinates in mm."""
from uuid import uuid5, NAMESPACE_URL

if __package__:
    from .reva_bench_population import HOLD_OUT
else:
    from reva_bench_population import HOLD_OUT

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
    PARTS[f"TP{501+i}"] = (net, PAD, (net,), 49 + 2.54*i, 29, 0)
for i, side in enumerate(("P", "N")):
    a, b = "DAC_" + side, "MUTE_IN_" + side
    y = 34 + 2.5*i
    PARTS[f"R{502+i}"] = ("47R", RES, (a, b), 61, y, 0)
    PARTS[f"TP{506+2*i}"] = (a, PAD, (a,), 58, y, 0)
    PARTS[f"TP{507+2*i}"] = (b, PAD, (b,), 64, y, 0)


G = "GND"
VC = "V_CODEC"
M = "CODEC_MUTE_N"
PARTS.update({
    "D501": ("TPD4E02B04DQAR", "OpenRef:TI_DQA0010A_USON-10",
             ("MIC_P", "MIC_RETURN", G, "EAR_P", "EAR_N", "EAR_N", "EAR_P", G, "MIC_RETURN", "MIC_P"),
             53, 26.5, 90),
    "U6": ("TS5A22364DGSR", "Package_SO:MSOP-10_3x3mm_P0.5mm",
           (VC, "MUTE_IN_P", "EAR_P", G, M, G, M, G, "EAR_N", "MUTE_IN_N"), 65, 30, 0),
    "C501": ("100n", "Capacitor_SMD:C_0402_1005Metric", (VC, G), 62, 27, 180),
    "R504": ("47k", RES, (M, G), 68.5, 34, 0),
    "TP510": (VC, PAD, (VC,), 62, 24, 0),
    "TP511": (M, PAD, (M,), 60, 31, 0),
    "TP512": (G, PAD, (G,), 60, 22.75, 0),
    "R505": ("0R", RES, ("MIC_RETURN", G), 54.5, 31, 0),
})
for i, source in enumerate(PORT[:2]):
    sense = ("IN1P", "IN1M")[i]
    x = 51 + 2.5*i
    PARTS[f"C{502+i}"] = ("1u", "Capacitor_SMD:C_0603_1608Metric",
                          (source, sense), x, 34, -90)
    PARTS[f"TP{513+i}"] = (sense, PAD, (sense,), x, 37, 0)


def net_path(name):
    return ("/" if name in (G, VC, "V_AUDIO", "SAI1_SCK_A", "SAI1_FS_A", "SAI1_SD_A", "SAI1_SD_B", "CODEC_I2C_SCL", "CODEC_I2C_SDA", "CODEC_IRQ_N", "CODEC_MUTE_N") else "/05_codec_headset/") + name


def uid(key):
    return str(uuid5(NAMESPACE_URL, "openref/reva/05/" + key))


def symbols():
    font = '(effects (font (size 1 1)))'
    library = []
    for count in (1, 2, 3, 4, 5, 6, 8, 10, 11, 14, 15, 16, 25, 48, 144):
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
    if parts is PARTS:
        if __package__:
            from .reva_codec import PARTS as codec, BUS_PARTS, CONTROL_PARTS
        else:
            from reva_codec import PARTS as codec, BUS_PARTS, CONTROL_PARTS
        parts = PARTS | codec | BUS_PARTS | CONTROL_PARTS
    lines[-1] = "(lib_symbols " + symbols() + ")"
    for i, (ref, (value, footprint, nets, *_)) in enumerate(parts.items()):
        x, y = 76.2 + 50.8*(i%3), 63.5 + 20.32*(i//3)
        if "U3" in parts and i >= len(PARTS):
            j = i - len(PARTS)
            x,y = (269.24, 63.5) if not j else (330.2 + 60.96*((j-1)%4), 63.5 + 40.64*((j-1)//4))
        elif "U3" not in parts:
            x, y = 101.6 + 76.2*(i%4), 91.44 + 33.02*(i//4)
            if "U1" in parts:
                x, y = (101.6, 25.4) if not i else (177.8 + 66.04*((i-1)%6), 55.88 + 30.48*((i-1)//6))
            if "U2" in parts:
                x, y = (101.6, 106.68) if not i else (177.8 + 66.04*((i-1)%5), 91.44 + 33.02*((i-1)//5))
            if "U4" in parts:
                y += 15.24*(i//4)
            if "U8" in parts:
                x, y = 88.9 + 66.04*(i%7), 63.5 + 43.18*(i//7)
        if "U3" in parts and 13 <= i < len(PARTS):
            y += 12.7 + (i//3-4)*12.7
        bom = "no" if ref.startswith("TP") or ref == "J101" else "yes"
        lines.append(f'''(symbol (lib_id "OpenRef:Port{len(nets)}") (at {x} {y} 0)
          (unit 1) (in_bom {bom}) (on_board yes) (dnp {"yes" if ref in HOLD_OUT else "no"}) (uuid {uid(ref)})
          (property "Reference" "{ref}" (at {x} {y-2.54} 0) {font})
          (property "Value" "{value}" (at {x+10.16} {y} 0) {font})
          (property "Footprint" "{footprint}" (at {x} {y} 0) (effects (font (size 1 1)) hide))''')
        for j in range(len(nets)):
            lines.append(f'(pin "{j+1}" (uuid {uid(ref+":"+str(j))}))')
        lines.append(f'(instances (project "kicad" (path "{path}" (reference "{ref}") (unit 1)))))')
        for j, net in enumerate(nets):
            if net is None:
                lines.append(f'(no_connect (at {x-5.08:.2f} {y+j*2.54:.2f}) (uuid {uid(ref+"NC"+str(j))}))')
                continue
            lines.append(f'(label "{net}" (at {x-5.08:.2f} {y+j*2.54:.2f} 180) '
                         f'(effects (font (size 1 1)) (justify right bottom)) (uuid {uid(ref+net+":"+str(j))}))')
