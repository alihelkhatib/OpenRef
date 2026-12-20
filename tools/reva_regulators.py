"""Repeated TPS63900 evaluation layout, millimetres relative to U7/U9."""
G, VIN = "GND", "VSYS_SWITCHED"
CELLS = [(9, 30, "CODEC"), (7, 46, "RADIO")]
PARTS = {}
Y = 79.5
for u, x, domain in CELLS:
    n = 200 + u*10
    en, out = domain+"_EN", "V_"+domain
    lx, ly, raw, cfg = [domain+s for s in ("_LX1", "_LX2", "_RAW", "_CFG")]
    r = "Resistor_SMD:R_0603_1608Metric"
    c = "Capacitor_SMD:C_0805_2012Metric"
    tp = "TestPoint:TestPoint_Pad_D1.0mm"
    PARTS.update({
        f"U{u}": ("TPS63900DSKR "+domain, "OpenRef:TI_DSK0010A_WSON-10",
                  (en, en, cfg, G, G, raw, ly, G, lx, VIN, G), x, Y, 0),
        f"L{n}": ("2u2", "Inductor_SMD:L_1210_3225Metric", (lx, ly), x+4.6, Y, -90),
        f"C{n}": ("10u", c, (VIN, G), x+1, Y-3, 180),
        f"C{n+1}": ("22u", c, (raw, G), x+1, Y+3, 180),
        f"R{n}": ("36k5 1%", r, (cfg, G), x-3.8, Y, 180),
        f"R{n+1}": ("100k", r, (en, G), x-3.8, Y-2, 180),
        f"R{n+2}": ("0R_LINK", r, (raw, out), x+4.6, Y+3.5, 0),
        f"TP{n}": (en, tp, (en,), x-3, Y-4.2, 0),
        f"TP{n+1}": (out, tp, (out,), x+7.2, Y+3, 0),
    })


def place(board, add, pcb, resolve):
    def net(name):
        path = resolve(name)
        item = board.FindNet(path)
        if not item:
            item = pcb.NETINFO_ITEM(board, path)
            board.Add(item)
        return item

    for ref, (value, lib, nets, x, y, rot) in PARTS.items():
        fp = add(board, ref, value, *lib.split(":"), x, y, rotation=rot)
        fp.Reference().SetVisible(False)
        for i, name in enumerate(nets, 1):
            fp.FindPadByNumber(str(i)).SetNet(net(name))

    def via(name, x, y):
        v = pcb.PCB_VIA(board)
        v.SetPosition(pcb.VECTOR2I_MM(x, y))
        v.SetWidth(600000)
        v.SetDrill(300000)
        v.SetNet(net(name))
        board.Add(v)

    def run(name, *points, back=False, w=.35):
        for a, b in zip(points, points[1:]):
            t = pcb.PCB_TRACK(board)
            t.SetStart(pcb.VECTOR2I_MM(*a))
            t.SetEnd(pcb.VECTOR2I_MM(*b))
            t.SetWidth(pcb.FromMM(w))
            t.SetLayer(pcb.B_Cu if back else pcb.F_Cu)
            t.SetNet(net(name))
            board.Add(t)

    for u, x, domain in CELLS:
        en, _, cfg, _, _, raw, ly, _, lx, _, _ = PARTS[f"U{u}"][2]
        def local(name, *points, w=.25):
            run(name, *((x+a, Y+b) for a,b in points), w=w)
        local(en, (-1.2,-1), (-2,-1), (-3,-2), (-3,-4.2), w=.2)
        local(cfg, (-1.2,0), (-3,0), w=.2)
        local(en, (-1.2,-.5), (-1.2,-1), w=.2)
        local(G, (-1.2,.5), (-1.2,1), (0,1), w=.2)
        local(G, (-4.6,-2), (-4.6,0), (-4.6,4.5), (0,4.5))
        local(G, (0,-3), (0,0), (0,4.5), w=.5)
        for offset in (-1.65, 1.65):
            via(G, x, Y+offset)
        local(G, (0,0), (1.2,0))
        for sign, switch, rail in [(-1,lx,VIN), (1,ly,raw)]:
            local(switch, (1.2,.5*sign), (2.3,.5*sign), (3.2,1.4*sign), (4.6,1.4*sign))
            local(rail, (1.2,sign), (1.7,sign), (2,1.3*sign), (2,3*sign))
        local(VIN, (2,-3), (2,-4.4), w=.45)
        via(VIN, x+2, Y-4.4)
        local(raw, (2,3), (3.8,3.5), w=.45)
        local("V_"+domain, (5.4,3.5), (7.2,3), (8.3,3), w=.4)
        via("V_"+domain, x+8.3, Y+3)
    run(G, (49,49.3), (49,73), (47.7,74.3), (46,74.3), back=True, w=.5)
    via(G, 46,74.3)
    run(G, (46,74.3), (46,76.5), w=.5)
    run(G, (30,84), (46,84), (69,84), (69,76.9), w=.6)
    run(VIN, (46.5,48), (50,48), (50,50))
    via(VIN, 50,50)
    run(VIN, (50,50), (50,73.1), (48,75.1), (32,75.1), back=True, w=.5)
    run("V_RADIO", (54.3,82.5), (56,83.5), (62.3,77), (62.3,66.7), (59.5,66.7), back=True)
    via("V_RADIO", 59.5,66.7)
    run("V_RADIO", (59.5,66.7), (59.5,66))
    run("V_CODEC", (38.3,82.5), (40.8,85), (69,85), (70.5,83.5), (70.5,26.5),
        back=True)
    via("V_CODEC", 70.5,26.5)
    run("V_CODEC", (70.5,26.5), (65,26.5))
    via("V_CODEC", 65,26.5)
    run("V_CODEC", (65,26.5), (62,25), back=True)
    via("V_CODEC", 62,25)
    run("V_CODEC", (62,25), (62,24))
