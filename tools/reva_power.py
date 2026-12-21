"""Rev A sheet 01. Coupon reference numbers offset by 100."""
P = "V_PACK_POLARIZED"
S = "V_SHIP_ON"
K = "SHIP_KILL_N"
E = "SHIP_ENABLE"
I = "SHIP_INT_N"
B = "POWER_BUTTON_N"
V = "VBAT_PROTECTED"
G = "GND"
SYS = "VSYS_BLOCKED"
RUN = "VSYS_SWITCHED"
AON = "V_ALWAYS_ON"
BOUND = {P, S, K, E, I, B, V, SYS, RUN, AON}
SHARED = {G, B, AON, "SYSTEM_EN"}
CAPTURED = {"01": BOUND | SHARED, "02": {G, AON, "SYSTEM_EN"}, "06": {G, B}, "07": {G, "V_AUDIO", "V_RADIO"}}
CAPTURED["05"] = {G, "V_CODEC", "CODEC_MUTE_N"}
SHARED.update((RUN, "V_CODEC", "V_RADIO", "V_AUDIO"))
SHARED.update((K, I, SYS))
CAPTURED["02"].update((K, I, SYS))
CAPTURED["02"].update((RUN, "V_CODEC", "V_RADIO", "RADIO_EN", "V_AUDIO", "AUDIO_EN"))
PTT = "PTT_N"
CONTROLS = {"SW1": ("PTT KSC222JLFS", "Button_Switch_SMD:SW_Push_1P1T_NO_CK_KSC6xxJ",
                    (PTT, G), 67, 46, 90),
            "TP601": (PTT, "TestPoint:TestPoint_Pad_D1.0mm", (PTT,), 62, 46, 0),
            "SW2": ("POWER KSC222JLFS", "Button_Switch_SMD:SW_Push_1P1T_NO_CK_KSC6xxJ",
                    (B, G), 67, 70.5, 90)}


def net_path(name):
    if name == PTT:
        return "/06_controls_status/" + name
    if name in ("UV_OK", "RUN_REQUEST", "RUN_ARMED", "KILL_GATE", "SHIP_IRQ") or (
            name.startswith(("RADIO_", "CODEC_", "AUDIO_")) and name not in SHARED):
        return "/02_power_sequence/" + name
    return ("/" if name in SHARED else "/01_pack_entry/") + name
PAD = "TestPoint:TestPoint_Pad_D1.0mm"
if __package__:
    from . import reva_regulators, reva_radio, reva_mcu, reva_haptic, reva_codec
else:
    import reva_regulators, reva_radio, reva_mcu, reva_haptic, reva_codec
AUDIO_BUS = {n+"_A" for n in reva_radio.B}
SHARED.update(AUDIO_BUS)
CAPTURED["04"] = AUDIO_BUS | {G, "V_AUDIO"} | set(reva_codec.SAI)
CAPTURED["04"].update(reva_codec.CTRL)
CAPTURED["05"].update((*reva_codec.SAI, *reva_codec.CTRL, "V_AUDIO"))
SHARED.update((*reva_codec.SAI, *reva_codec.CTRL, reva_codec.PG, reva_codec.MREQ, reva_codec.MUTE))
CAPTURED["02"].update((reva_codec.PG, reva_codec.MREQ, reva_codec.MUTE))
CAPTURED["04"].update((reva_codec.PG, reva_codec.MREQ))
CAPTURED["07"].update(AUDIO_BUS)
RADIO_BUS = {n+"_B" for n in reva_radio.B}
SHARED.update(RADIO_BUS | {reva_radio.RF})
SHARED.update(("RADIO_RESET_N", "HAPTIC_EN"))
CAPTURED["06"].update(("HAPTIC_EN", "VSYS_SWITCHED", "V_HAPTIC", "V_RADIO"))
CAPTURED["02"].add("RADIO_RESET_N")
CAPTURED["03"] = RADIO_BUS | {G, "V_RADIO", "RADIO_RESET_N", "HAPTIC_EN", reva_radio.RF}
CAPTURED["07"].update(RADIO_BUS)
CAPTURED["08"] = {G, reva_radio.RF}
SUPERVISOR = {
    **reva_regulators.PARTS,
    "U201": ("TPS3840DL30DBVR", "Package_TO_SOT_SMD:SOT-23-5",
             ("UV_OK", AON, G, None, None), 24, 52, 0),
    "C201": ("100n", "Capacitor_SMD:C_0603_1608Metric", (AON, G), 23, 55.25, 0),
    "R201": ("100k", "Resistor_SMD:R_0603_1608Metric", ("UV_OK", AON), 24, 49.25, 0),
    "TP201": ("UV_OK", PAD, ("UV_OK",), 21.5, 47, 0),
    "U202": ("SN74LVC1G08DCKR", "Package_TO_SOT_SMD:SOT-353_SC-70-5",
             ("RUN_ARMED", "RUN_REQUEST", G, "SYSTEM_EN", AON), 23.5, 58, 0),
    "C202": ("100n", "Capacitor_SMD:C_0402_1005Metric", (AON, G), 25.4, 56.4, 0),
    "R202": ("100k", "Resistor_SMD:R_0402_1005Metric", ("RUN_REQUEST", G), 22.5, 60, 0),
    "TP202": ("RUN_REQUEST", PAD, ("RUN_REQUEST",), 25, 61.5, 0),
    "U203": ("SN74LVC1G74DCUR", "Package_SO:VSSOP-8_2.3x2mm_P0.5mm",
             ("RUN_REQUEST", AON, None, G, "RUN_ARMED", "UV_OK", AON, AON), 23.5, 65, 180),
    "C203": ("100n", "Capacitor_SMD:C_0402_1005Metric", (AON, G), 22, 67, 0),
}
SOT = "Package_TO_SOT_SMD:SOT-23"
PARTS = {
    "J101": ("PACK_PIGTAIL", "Connector_Wire:SolderWire-0.25sqmm_1x03_P4.2mm_D0.65mm_OD1.7mm",
             (V, G, "PACK_NTC"), 21.75, 34.5, -90),
    "TP115": ("PACK_NTC", PAD, ("PACK_NTC",), 25, 43.5, 0),
    "U104": ("TPS22919DCKR", "Package_TO_SOT_SMD:SOT-363_SC-70-6",
             (SYS, G, "SYSTEM_EN", None, None, "RUN_RAW"), 41.5, 45, 0),
    "R115": ("100k", "Resistor_SMD:R_0603_1608Metric", ("SYSTEM_EN", G), 40, 47.5, 0),
    "R116": ("0R_LINK", "Resistor_SMD:R_0603_1608Metric", ("RUN_RAW", RUN), 44.5, 46, -90),
    "R117": ("0R_LINK", "Resistor_SMD:R_0603_1608Metric", (SYS, AON), 26.5, 47.5, 180),
    "C110": ("1u", "Capacitor_SMD:C_0603_1608Metric", ("RUN_RAW", G), 44.5, 42.5, 0),
    "TP112": ("SYSTEM_EN", PAD, ("SYSTEM_EN",), 37.5, 47.5, 0),
    "TP113": (RUN, PAD, (RUN,), 46.5, 48, 0),
    "TP114": (AON, PAD, (AON,), 23.5, 46, 0),
    "Q101": ("DMP2035U-7", SOT, ("Q_GATE", P, V), 29, 26, 0),
    "Q102": ("2N7002K-7", SOT, ("KILL_GATE", G, K), 25, 31, 0),
    "U101": ("LTC2955ITS8-1", "Package_TO_SOT_SMD:TSOT-23-8",
             (G, K, "TMR", G, "PB_FILT", P, E, I), 34, 30, 0),
    "U102": ("TPS22919DCKR", "Package_TO_SOT_SMD:SOT-363_SC-70-6",
             (P, G, E, None, "QOD", S), 40, 26, 0),
    "U103": ("TPS259470LRPWR", "OpenRef:TI_RPW0010A_VQFN-HR-10_2x2mm",
             ("UVLO", "OVLO", "AUXOFF_N", "FLT_N", S, SYS, "DVDT", G, "ILM", "ITIMER"),
             35, 41, 0),
    "C109": ("10u", "Capacitor_SMD:C_0805_2012Metric", (SYS, G), 36.5, 44, 0),
}
for ref, value, a, b, x, y, angle in [
    ("R101", "100k", "Q_GATE", G, 28, 23, 0),
    ("R102", "1k", B, "PB_FILT", 39, 33, 180),
    ("R103", "100k", S, K, 29, 29, 0),
    ("R104", "100k", S, I, 34, 25, 0),
    ("R106", "1M", "KILL_GATE", G, 23.5, 27, 0),
    ("R107", "1k", "QOD", S, 44, 26, 0),
    ("C101", "10n", "PB_FILT", G, 35, 33.5, 0),
    ("C102", "680n", "TMR", G, 30, 32, -90),
    ("C103", "100n", P, G, 38, 30, -90),
    ("C104", "1u", P, G, 37, 23, 0),
    ("C105", "1u", S, G, 42, 23, 0),
    ("C106", "1u", S, G, 33, 44, 180),
    ("C107", "3.3n", "DVDT", G, 39, 42, 0),
    ("C108", "10n", "ITIMER", G, 37, 38, 0),
    ("R108", "160k", S, "UVLO", 31.5, 39, 0),
    ("R109", "120k", "UVLO", G, 33, 36.5, 0),
    ("R110", "332k", S, "OVLO", 29, 41, 0),
    ("R111", "110k", "OVLO", G, 25, 41, 180),
    ("R112", "4.42k", "ILM", G, 39.5, 40, 0),
    ("R113", "100k", SYS, "FLT_N", 29, 45, 0),
    ("R114", "100k", SYS, "AUXOFF_N", 29, 43, 0),
]:
    lib = "Resistor" if ref.startswith("R") else "Capacitor"
    PARTS[ref] = (value, f"{lib}_SMD:{ref[0]}_0603_1608Metric", (a, b), x, y, angle)

for i, (net, x, y) in enumerate([
    (V, 30.5, 23), (G, 32.5, 23), (P, 32, 27), (E, 40, 28.5), (S, 45, 23),
    (K, 28, 31), (I, 35, 27), ("KILL_GATE", 22, 30), (B, 42, 33),
    (SYS, 35.5, 46), ("FLT_N", 31.5, 46),
]):
    PARTS[f"TP{101+i}"] = (net, PAD, (net,), x, y, 0)


SUPERVISOR.update({
    "U204": ("SN74LVC1G14DCKR", "Package_TO_SOT_SMD:SOT-353_SC-70-5",
             (None, I, G, "SHIP_IRQ", AON), 42, 37, 0),
    "C204": ("100n", "Capacitor_SMD:C_0402_1005Metric", (AON, G), 43, 35.2, 180),
    "TP204": ("SHIP_IRQ", PAD, ("SHIP_IRQ",), 45, 37.5, 0),
})
# Preserve routing order while assigning the always-on interface to sheet 02.
POWER_LAYOUT = SUPERVISOR | PARTS
for ref in ("Q102", "R106", "TP108", "R117"):
    SUPERVISOR[ref] = PARTS.pop(ref)


def route(start, goal, blocked, via_blocked, link=False, audio=False):
    """Shortest Manhattan paths on a 0.1 mm grid, penalizing layer changes."""
    from heapq import heappop, heappush
    queue = [(0, 0, start)]
    cost = {start: 0}
    previous = {}
    while queue:
        _, g, here = heappop(queue)
        if g != cost[here]:
            continue
        if here == goal:
            result = [goal]
            while here != start:
                here = previous[here]
                result.append(here)
            return result[::-1]
        x, y, z = here
        for dx, dy in ((1,0), (-1,0), (0,1), (0,-1), (0,0)):
            via = not (dx or dy)
            if via and (x,y) in via_blocked:
                continue
            a, b = x+dx, y+dy
            nxt = a, b, z ^ via
            inside = (506 <= a <= 622 and 500 <= b <= 765) if link else (
                (206 if b > 555 else 211) <= a <= 465 and 211 <= b <= (685 if a < 265 else 485))
            if audio:
                inside = 476 <= a <= 705 and 224 <= b <= 380
            if not inside or nxt in blocked:
                continue
            d = g + (60 if via else 1)
            if d < cost.get(nxt, 100000):
                previous[nxt] = here
                cost[nxt] = d
                heappush(queue, (d + abs(a-goal[0]) + abs(b-goal[1]), d, nxt))
    raise ValueError(f"no path {start} to {goal}")


def place_power(board, add, pcb, link=False, audio=False):
    import reva_link
    import reva_headset
    from math import ceil
    groups, obstacles = {}, []
    parts = reva_link.PARTS if link else POWER_LAYOUT
    if not link and not audio:
        parts = {ref: data for ref, data in parts.items() if ref not in reva_regulators.PARTS}
    if audio:
        parts = reva_headset.PARTS
    for ref, (value, footprint, nets, x, y, angle) in parts.items():
        if ref == "U103":
            from generate_ship_path_coupon import make_rpw
            fp = make_rpw(board)
            fp.SetReference(ref)
            fp.SetValue(value)
            fp.SetPosition(pcb.VECTOR2I_MM(x, y))
            board.Add(fp)
        else:
            fp = add(board, ref, value, *footprint.split(":"), x, y, rotation=angle)
        fp.Reference().SetVisible(False)
        for i, name in enumerate(nets, 1):
            pad = fp.FindPadByNumber(str(i))
            pos = pad.GetPosition()
            center = (pos.x+50000)//100000, (pos.y+50000)//100000, 0
            box = pad.GetBoundingBox()
            obstacles.append((name, center, ceil(box.GetWidth()/200000), ceil(box.GetHeight()/200000)))
            if pad.GetAttribute() == pcb.PAD_ATTRIB_PTH:
                obstacles.append((name, (*center[:2], 1), ceil(box.GetWidth()/200000),
                                  ceil(box.GetHeight()/200000)))
            if name:
                if ref == "U6" and i in (4, 6, 8):
                    # Ground escapes under the package, with a dedicated return via.
                    vx = 645 if i == 4 else 655
                    obstacles.extend([(G, (vx,305,z), 3, 3) for z in (0,1)])
                    center = (vx,310 if i == 6 else 305,1)
                groups.setdefault(name, []).append((center, pad))
                if ref == "U6":
                    side = 1 if i > 5 else -1
                    if i in (2, 4, 6, 8, 10):
                        side *= -1
                    obstacles.append((name, (center[0]+side*8, center[1], 0), 5, 0))
                if ref == "U103":
                    dx = -1 if i < 5 else 1 if i > 6 else 0
                    dy = int(dx == 0)
                    obstacles.append((name, (center[0]+dx*8, center[1]+dy*8, 0),
                                      abs(dx)*5, dy*5))
                if ref in ("U101", "U102", "U104"):
                    sign = 1 if center[0] > x*10 else -1
                    obstacles.append((name, (center[0]+sign*8, center[1], 0), 5, 1))
    obstacles.append((None, (235,235,0), 15, 15))
    obstacles.extend([(None,(280,370,0),19,19),
                      (None,(445,330,1),15,5), (None,(440,330,0),4,4)])
    order = ["PACK_NTC", V, E, "SHIP_IRQ", I, "UVLO", "OVLO", "ILM", "ITIMER", "DVDT", "AUXOFF_N", "FLT_N",
             "RUN_REQUEST", "RUN_ARMED", "UV_OK", "SYSTEM_EN", RUN, "RUN_RAW", SYS, S, AON, "PB_FILT", "TMR", K, G, P, "Q_GATE", "QOD", B, "KILL_GATE"]
    if link:
        order = sorted(groups, key=lambda name: (not name.startswith("OE"), len(groups[name])))
        order.remove(G)
        order.insert(-2, G)
    if audio:
        order = ["V_CODEC", "CODEC_MUTE_N", "MIC_RETURN", "EAR_P", "MIC_P", "EAR_N", G, "MUTE_IN_P", "MUTE_IN_N",
                 "DAC_P", "DAC_N", "BIAS_SRC", "IN1P", "IN1M"]
        obstacles.append((None, (685,235,0), 15,15))
        for x in range(475, 631):
            obstacles.append((None, (x, 330+max(0,x-470), 1), 2, 2))
    for name in order:
        path_name = reva_link.net_path(name) if link else net_path(name)
        if audio:
            path_name = reva_headset.net_path(name)
        net = board.FindNet(path_name)
        if not net:
            net = pcb.NETINFO_ITEM(board, path_name)
            board.Add(net)
        width = 0.3 if name in (V, P, S, G, SYS, RUN, "RUN_RAW", AON) else 0.2
        blocked, no_via = set(), set()
        for other, (x,y,z), w,h in obstacles:
            for a in range(x-w-5, x+w+6):
                for b in range(y-h-5, y+h+6):
                    if not (max(w,h) == 5 and min(w,h) <= 1) and (
                            other != name or max(w,h) >= 3):
                        no_via.add((a,b))
                    if other != name and abs(a-x)<=w+2 and abs(b-y)<=h+2:
                        blocked.add((a,b,z))
        points = []
        for center, pad in groups[name]:
            pad.SetNet(net)
            if center[2]:
                x, y, _ = center
                target = pcb.VECTOR2I(x*100000, 30500000)
                elbow = pcb.VECTOR2I(target.x, pad.GetPosition().y)
                for a, b in [(pad.GetPosition(), elbow), (elbow, target)]:
                    if a == b:
                        continue
                    stub = pcb.PCB_TRACK(board)
                    stub.SetStart(a)
                    stub.SetEnd(b)
                    stub.SetWidth(200000)
                    stub.SetLayer(pcb.F_Cu)
                    stub.SetNet(net)
                    board.Add(stub)
                if y == 310:  # Pin 6 shares the pin 8 via.
                    continue
                via = pcb.PCB_VIA(board)
                via.SetPosition(target)
                via.SetWidth(600000)
                via.SetDrill(300000)
                via.SetNet(net)
                board.Add(via)
            points.append(center)
        done = [points.pop()]
        while points:
            _, start, goal = min((abs(a[0]-b[0])+abs(a[1]-b[1]), a, b)
                                 for a in done for b in points)
            path = route(start, goal, blocked, no_via, link, audio)
            done.append(goal)
            points.remove(goal)
            corners = [start]
            for j, p in enumerate(path):
                obstacles.append((name, p, ceil(width*5), ceil(width*5)))
                if 0 < j < len(path)-1 and any(2*p[k] != path[j-1][k]+path[j+1][k] for k in range(3)):
                    corners.append(p)
            corners.append(goal)
            for a,b in zip(corners, corners[1:]):
                pos = pcb.VECTOR2I(a[0]*100000, a[1]*100000)
                if a[2] != b[2]:
                    item = pcb.PCB_VIA(board)
                    item.SetPosition(pos)
                    item.SetWidth(600000)
                    item.SetDrill(300000)
                    obstacles.extend([(name, a, 3, 3), (name, b, 3, 3)])
                    no_via.update((a[0]+i, a[1]+j) for i in range(-7,8) for j in range(-7,8))
                else:
                    item = pcb.PCB_TRACK(board)
                    item.SetStart(pos)
                    item.SetEnd(pcb.VECTOR2I(b[0]*100000, b[1]*100000))
                    item.SetLayer(pcb.B_Cu if a[2] else pcb.F_Cu)
                    item.SetWidth(pcb.FromMM(width))
                item.SetNet(net)
                board.Add(item)
    if audio:
        via = pcb.PCB_VIA(board)
        via.SetPosition(pcb.VECTOR2I_MM(60,21.6))
        via.SetWidth(600000)
        via.SetDrill(300000)
        via.SetNet(board.FindNet("/GND"))
        board.Add(via)
        track = pcb.PCB_TRACK(board)
        track.SetStart(via.GetPosition())
        track.SetEnd(board.FindFootprintByReference("TP512").FindPadByNumber("1").GetPosition())
        track.SetLayer(pcb.F_Cu)
        track.SetWidth(300000)
        track.SetNet(via.GetNet())
        board.Add(track)
    elif not link:
        route_button(board, pcb, add)
        place_power(board, add, pcb, True)
        start = board.FindFootprintByReference("R115").FindPadByNumber("2").GetPosition()
        points = [start, pcb.VECTOR2I(start.x, 49300000), pcb.VECTOR2I_MM(49,49.3),
                  pcb.VECTOR2I_MM(55.5,49.3), pcb.VECTOR2I_MM(55.5,52)]
        for point in (points[2], points[-1]):
            via = pcb.PCB_VIA(board)
            via.SetPosition(point)
            via.SetWidth(600000)
            via.SetDrill(300000)
            via.SetNet(board.FindNet("/GND"))
            board.Add(via)
        for index, (a, b) in enumerate(zip(points, points[1:])):
            track = pcb.PCB_TRACK(board)
            track.SetStart(a)
            track.SetEnd(b)
            track.SetWidth(300000)
            track.SetLayer(pcb.F_Cu if index < 2 else pcb.B_Cu)
            track.SetNet(board.FindNet("/GND"))
            board.Add(track)


def route_button(board, pcb, add):
    board.Add(pcb.NETINFO_ITEM(board, net_path(PTT)))
    y = pcb.ToMM(board.FindFootprintByReference("SW1").GetPosition().y)
    value, lib, _, x, *_ = CONTROLS["TP601"]
    add(board, "TP601", value, *lib.split(":"), x, y).Reference().SetVisible(False)
    for ref, part in CONTROLS.items():
        for pad in board.FindFootprintByReference(ref).Pads():
            name = part[2][int(pad.GetNumber())-1]
            pad.SetNet(board.FindNet(net_path(name)))
    for name, back, front in [
        (PTT, [], [[(65,y-2.9),(65,y),(65,y+2.9)],[(x,y),(65,y)]]),
        (B, [(44,33),(47,33),(63,49),(63,70)], [[(42,33),(44,33)],[(63,70),(65,70),(65,67.6)],[(65,70),(65,73.4)]]),
        (G, [(41.6,23),(43,21.6),(62,21.6),(69,28.6),(69,y),(69,69)],
         [[(69,y-2.9),(69,y),(69,y+2.9)],[(69,69),(69,67.6)],[(69,69),(69,73.4)]]),
    ]:
        net = board.FindNet(net_path(name))
        for x, y in ([back[0], back[-1]] if name == B else back[-2:]):
            via = pcb.PCB_VIA(board)
            via.SetPosition(pcb.VECTOR2I_MM(x, y))
            via.SetWidth(600000)
            via.SetDrill(300000)
            via.SetNet(net)
            board.Add(via)
        for path in [back, *front]:
            for a,b in zip(path, path[1:]):
                track = pcb.PCB_TRACK(board)
                track.SetStart(pcb.VECTOR2I_MM(*a))
                track.SetEnd(pcb.VECTOR2I_MM(*b))
                track.SetLayer(pcb.B_Cu if path is back else pcb.F_Cu)
                track.SetWidth(250000)
                track.SetNet(net)
                board.Add(track)
