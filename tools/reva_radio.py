"""Rev A radio, isolated B-side nets and conducted-only evaluation port."""
import csv
from pathlib import Path

G, V = "GND", "V_RADIO"
RF = "RF_50OHM"
RF_WIDTH_MM = .16
B = ("AUD_SCLK", "AUD_COPI", "AUD_CSN", "AUD_RESET_N", "AUD_CIPO", "AUD_REQ_N", "RADIO_RESET_REQ_N")
file = Path(__file__).resolve().parents[1] / "hardware/prototype1-wearable/cad/fgm230sb-symbol-pins.csv"
with file.open(encoding="utf-8-sig") as stream:
    PINS = {int(row["pin"]): row for row in csv.DictReader(stream)}
TP = "TestPoint:TestPoint_Pad_D1.0mm"
R = "Resistor_SMD:R_0402_1005Metric"
C = "Capacitor_SMD:C_0805_2012Metric"
PARTS = {
    "C301": ("10u", C, (V, G), 40.4, 91.8, 0),
    "C302": ("10u", C, (V, G), 40.4, 93.8, 0),
    "R301": ("33R", R, ("CLK_SOURCE", "AUD_SCLK_B"), 30.4, 90.6, 90),
    "R302": ("33R", R, ("COPI_SOURCE", "AUD_COPI_B"), 36.5, 88.7, 90),
    "R303": ("47k", R, ("AUD_RESET_N_B", G), 29.9, 93.4, 180),
    "R304": ("47k", R, ("AUD_REQ_N_B", V), 29.9, 92.25, 180),
    "R305": ("47k", R, ("RADIO_RESET_REQ_N_B", V), 39.4, 89, 0),
    "R306": ("47k", R, ("AUD_CSN_B", V), 28, 90.5, 90),
    "R307": ("47k", R, ("RADIO_UART_RX", V), 42.5, 87.2, 0),
    "R308": ("0R_HOLD", R, ("RADIO_RESET_N", G), 30.2, 98.1, 180),
}
for i, (signal, x, y) in enumerate([
    ("RADIO_RESET_N", 30, 100), ("RADIO_SWCLK", 30, 87),
    ("RADIO_SWDIO", 32, 87), ("RADIO_SWO", 32.65, 89),
    ("RADIO_UART_TX", 34.7, 89), ("RADIO_UART_RX", 37.9, 87),
    ("RADIO_PTI_FRAME", 34, 100), ("RADIO_PTI_DATA", 32, 100),
    (V, 43.8, 92), (G, 43.8, 94), ("HAPTIC_EN", 36, 100),
    ("RADIO_TX_START", 40, 87), ("RADIO_SCHEDULE_MARKER", 38, 100),
]):
    PARTS[f"TP{301+i}"] = (signal, TP, (signal,), x, y, 0)
active = {name for part in PARTS.values() for name in part[2]} | {RF}


def module_pin(n):
    name = PINS[n]["net"]
    if name in B:
        return {11: "CLK_SOURCE", 20: "COPI_SOURCE"}.get(n, name+"_B")
    return name if name in active else None


PARTS = {"U2": ("FGM230SB27HGN3", "OpenRef-FGM230SB:FGM230SB27HGN3",
                tuple(module_pin(n) for n in range(1,49)), 35, 94, 0), **PARTS}
RESET = {
    "U205": ("TPS3840DL30DBVR", "Package_TO_SOT_SMD:SOT-23-5",
             ("RADIO_RESET_N",V,G,None,None), 41.4, 99, 0),
    "C205": ("100n","Capacitor_SMD:C_0402_1005Metric",(V,G),43,96.4,0),
}
PORT = {
    "R801": ("0R_RF", R, (RF, "RF_TEST"), 30, 95.5, 180),
    "J801": ("CONDUCTED", "Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical",
             ("RF_TEST", G), 26.5, 95.5, 180),
}


def net_path(name):
    if name in (G, V, RF, "RADIO_RESET_N", "HAPTIC_EN") or name.endswith("_B"):
        return "/" + name
    return ("/08_rf_boundary/" if name == "RF_TEST" else "/03_radio_processor/") + name


def place(board, add, pcb):
    from reva_escape import Escape
    groups = {}
    for ref, (value, lib, names, x, y, rot) in (PARTS | RESET | PORT).items():
        fp = board.FindFootprintByReference(ref) if ref == "U2" else add(
            board, ref, value, *lib.split(":"), x, y, rotation=rot)
        fp.Reference().SetVisible(False)
        for pad in fp.Pads():
            if not pad.GetNumber():
                continue
            name = names[int(pad.GetNumber())-1]
            if not name:
                continue
            path = net_path(name)
            net = board.FindNet(path)
            if not net:
                net = pcb.NETINFO_ITEM(board, path)
                board.Add(net)
            pad.SetNet(net)
            pos = pad.GetPosition()
            groups.setdefault(name, []).append((round(pos.x/100000), round(pos.y/100000), 0))

    route = Escape(board, pcb)
    for name in (RF, "RF_TEST"):
        route.draw(net_path(name), groups[name], RF_WIDTH_MM)
    for x,y,tx,ty in [
        (321,950,312,950),(321,960,312,960),(325,969,325,977),
        (379,935,371,935),(346,936,337,936),(346,944,337,944),
        (354,936,363,936),(354,944,363,944),
        (265,940,265,930),(265,970,265,980),
        (414,918,424,918),(414,938,424,938),(438,940,438,950),
        (294,934,286,934),(297,981,288,981),
        (435,964,435,956),(403,1000,403,1009)]:
        route.draw("/GND", [(x,y,0),(tx,ty,0),(tx,ty,1)], .2)
    launch = {"AUD_COPI_B": (365,870,2), "AUD_SCLK_B": (304,890,2)}
    for name, goal in launch.items():
        route.draw(net_path(name), [groups[name][0], (*goal[:2],0), goal], .16)
    for name in dict.fromkeys(["CLK_SOURCE", "COPI_SOURCE", "RADIO_SCHEDULE_MARKER", "AUD_REQ_N_B", "AUD_CSN_B", *groups]):
        if name not in (G, RF, "RF_TEST") and name in groups:
            route.connect(net_path(name), groups[name].copy(), .25 if name == V else .16)
    route.connect("/V_RADIO", [(395,918,0),(543,825,1)], .25)
    for i in (6,1,0,2,3,4,5):
        signal = B[i]
        name = signal+"_B"
        route.connect(net_path(name), [launch.get(name,groups[name][-1] if i==6 else groups[name][0]),(615, (543+20*i) if i < 4 else 683+20*(i-4), 0)], .16)
