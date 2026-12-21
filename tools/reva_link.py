"""Sheet 07 translator breakout. A = audio and B = radio on both ICs."""
VA, VR = "V_AUDIO", "V_RADIO"
G = "GND"
PARTS = {}
for i, signals in enumerate([
    ("AUD_SCLK", "AUD_COPI", "AUD_CSN", "AUD_RESET_N"),
    ("AUD_CIPO", "AUD_REQ_N", "RADIO_RESET_REQ_N"),
]):
    y = 56 + i*14
    direction = VA if i else G
    oe = f"OE{i+4}_N"
    a = [name+"_A" for name in signals]
    b = [name+"_B" for name in signals]
    if i:
        a.append(G)
        b.append(None)
    PARTS[f"U{4+i}"] = (
        "SN74AXC4T245PWR", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
        (VA, direction, direction, *a, G, G, *reversed(b), oe, oe, VR), 56.5, y, 0)
    for j, rail in enumerate([VA, VR]):
        PARTS[f"C{701+i*2+j}"] = (
            "100n", "Capacitor_SMD:C_0402_1005Metric", (rail, G), 54+5*j, y-4, 180*j)
        for k, name in enumerate(signals):
            net = name + ("_B" if j else "_A")
            PARTS[f"TP{701+i*8+j*4+k}"] = (
                net, "TestPoint:TestPoint_Pad_D1.0mm", (net,), 51.5+10*j, y-1.7+2*k, 0)
    PARTS[f"R{701+i}"] = ("47k", "Resistor_SMD:R_0402_1005Metric", (VA, oe), 56.5, y-5.5, 0)
    PARTS[f"TP{720+i}"] = (oe, "TestPoint:TestPoint_Pad_D1.0mm", (oe,), 61.5, y-4.5, 0)


def net_path(name):
    return ("/" if name in (G, VR, VA) or name.endswith(("_A","_B")) else "/07_processor_link_test/") + name
