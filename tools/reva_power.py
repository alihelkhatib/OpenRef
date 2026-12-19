"""Rev A sheet 01. Coupon reference numbers offset by 100."""
P = "V_PACK_POLARIZED"
S = "V_SHIP_ON"
K = "SHIP_KILL_N"
E = "SHIP_ENABLE"
I = "SHIP_INT_N"
B = "POWER_BUTTON_N"
V = "VBAT_PROTECTED"
G = "GND"
BOUND = {P, S, K, E, I, B, V}
PAD = "TestPoint:TestPoint_Pad_D1.0mm"
SOT = "Package_TO_SOT_SMD:SOT-23"
PARTS = {
    "Q101": ("DMP2035U-7", SOT, ("Q_GATE", P, V), 29, 26, 0),
    "Q102": ("2N7002K-7", SOT, ("KILL_GATE", G, K), 25, 31, 0),
    "U101": ("LTC2955ITS8-1", "Package_TO_SOT_SMD:TSOT-23-8",
             (G, K, "TMR", G, "PB_FILT", P, E, I), 34, 30, 0),
    "U102": ("TPS22919DCKR", "Package_TO_SOT_SMD:SOT-363_SC-70-6",
             (P, G, E, None, "QOD", S), 40, 26, 0),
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
]:
    lib = "Resistor" if ref.startswith("R") else "Capacitor"
    PARTS[ref] = (value, f"{lib}_SMD:{ref[0]}_0603_1608Metric", (a, b), x, y, angle)

for i, (net, x, y) in enumerate([
    (V, 30.5, 23), (G, 32.5, 23), (P, 32, 27), (E, 40, 28.5), (S, 45, 23),
    (K, 28, 31), (I, 35, 27), ("KILL_GATE", 22, 30), (B, 42, 33),
]):
    PARTS[f"TP{101+i}"] = (net, PAD, (net,), x, y, 0)


def route(start, goal, blocked, via_blocked):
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
            if not (211 <= a <= 465 and 211 <= b <= 347) or nxt in blocked:
                continue
            d = g + (60 if via else 1)
            if d < cost.get(nxt, 100000):
                previous[nxt] = here
                cost[nxt] = d
                heappush(queue, (d + abs(a-goal[0]) + abs(b-goal[1]), d, nxt))
    raise ValueError(f"no path {start} to {goal}")


def place_power(board, add, pcb):
    from math import ceil
    groups, obstacles = {}, []
    for ref, (value, footprint, nets, x, y, angle) in PARTS.items():
        fp = add(board, ref, value, *footprint.split(":"), x, y, rotation=angle)
        fp.Reference().SetVisible(False)
        for i, name in enumerate(nets, 1):
            pad = fp.FindPadByNumber(str(i))
            pos = pad.GetPosition()
            center = round(pos.x/100000), round(pos.y/100000), 0
            box = pad.GetBoundingBox()
            obstacles.append((name, center, ceil(box.GetWidth()/200000), ceil(box.GetHeight()/200000)))
            if name:
                groups.setdefault(name, []).append((center, pad))
                if ref.startswith("U"):
                    sign = 1 if center[0] > x*10 else -1
                    obstacles.append((name, (center[0]+sign*8, center[1], 0), 5, 1))
    obstacles.append((None, (235,235,0), 15, 15))
    for name in [V, E, I, S, "PB_FILT", "TMR", K, G, P, "Q_GATE", "QOD", B, "KILL_GATE"]:
        net = pcb.NETINFO_ITEM(board, "/01_pack_entry/" + name)
        board.Add(net)
        width = 0.3 if name in (V, P, S, G) else 0.2
        blocked, no_via = set(), set()
        for other, (x,y,z), w,h in obstacles:
            for a in range(x-w-5, x+w+6):
                for b in range(y-h-5, y+h+6):
                    if not (w == 5 and h == 1):
                        no_via.add((a,b))
                    if other != name and abs(a-x)<=w+2 and abs(b-y)<=h+2:
                        blocked.add((a,b,z))
        points = []
        for center, pad in groups[name]:
            pad.SetNet(net)
            points.append(center)
        done = [points.pop()]
        while points:
            _, start, goal = min((abs(a[0]-b[0])+abs(a[1]-b[1]), a, b)
                                 for a in done for b in points)
            path = route(start, goal, blocked, no_via)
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
