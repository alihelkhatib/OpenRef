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
                  (en, G, cfg, G, domain+"_CFG3", raw, ly, G, lx, VIN, G), x, Y, 0),
        f"L{n}": ("2u2", "Inductor_SMD:L_1210_3225Metric", (lx, ly), x+4.6, Y, -90),
        f"C{n}": ("10u", c, (VIN, G), x+1, Y-3, 180),
        f"C{n+1}": ("22u", c, (raw, G), x+1, Y+3, 180),
        f"R{n}": ("36k5 1%", r, (cfg, G), x-3.8, Y, 180),
        f"R{n+1}": ("100k", r, (en, G), x-3.8, Y-2, 180),
        f"R{n+2}": ("0R_LINK", r, (raw, out), x+4.6, Y+3.5, 0),
        f"R{n+3}": ("16k2 1%", r, (domain+"_CFG3", G), x-2.7, Y+2.7, 180),
        f"TP{n}": (en, tp, (en,), x-3, Y-4.2, 0),
        f"TP{n+1}": (out, tp, (out,), x+7.2, Y+3, 0),
    })


EN, PG, VA, FB, RAW, OUT = "AUDIO_EN", "AUDIO_PG", "AUDIO_AUX", "AUDIO_FB", "AUDIO_RAW", "V_AUDIO"
LX, LY = "AUDIO_L1", "AUDIO_L2"
tiny = "Resistor_SMD:R_0402_1005Metric"
small = "Capacitor_SMD:C_0603_1608Metric"
PARTS.update({
    "U8": ("TPS63070RNMR", "OpenRef:TI_RNM0015A",
           (G, PG, VA, G, FB, None, RAW, RAW, LY, G, LX, VIN, VIN, EN, G), 59, 80, 0),
    "L280": ("1u5", "Inductor_SMD:L_Vishay_IFSC-1515AH_4x4x1.8mm", (LX, LY), 63, 80, -90),
    "C280": ("100n", "Capacitor_SMD:C_0402_1005Metric", (VA, G), 56, 80.35, 180),
    "C281": ("10u", small, (VIN, G), 59, 77.2, 180),
    "C282": ("10u", c, (VIN, G), 62.5, 76.2, 0),
    "C283": ("10u", c, (VIN, G), 67, 79.5, 0),
    "C284": ("10u", small, (RAW, G), 59, 82.8, 180),
    "R280": ("470k 1%", tiny, (RAW, FB), 56.2, 82.95, 180),
    "R281": ("150k 1%", tiny, (FB, G), 56, 81.6, 180),
    "R282": ("100k", tiny, (EN, G), 56.2, 77.45, 180),
    "R283": ("0R_LINK", r, (RAW, OUT), 61, 84.4, 180),
    "TP280": (EN, tp, (EN,), 56.7, 75.75, 0),
    "TP281": (OUT, tp, (OUT,), 57, 84.45, 0),
    "TP282": (PG, tp, (PG,), 53.95, 79.75, 0),
})
for i in range(3):
    PARTS[f"C{285+i}"] = ("22u", c, (RAW, G), 66.5+2*i, 83, -90)

ENABLE_PARTS = {
    "R274": ("10k", tiny, (VIN,"RADIO_EN"), 41,75.7,0),
    "R284": ("10k", tiny, (VIN,"AUDIO_EN"), 57,73.9,0),
}


def place_enables(board,add,pcb,resolve):
    from reva_escape import Escape
    endpoints = []
    for ref,(value,lib,nets,x,y,angle) in ENABLE_PARTS.items():
        fp = add(board,ref,value,*lib.split(":"),x,y,rotation=angle)
        fp.Reference().SetVisible(False)
        pads = []
        for i,signal in enumerate(nets,1):
            pad = fp.FindPadByNumber(str(i))
            pad.SetNet(board.FindNet(resolve(signal)))
            pos = pad.GetPosition()
            pads.append((round(pos.x/1e5),round(pos.y/1e5),0))
        endpoints.append(pads)
    route = Escape(board,pcb,serial=True)
    for pads,signal,tp in zip(endpoints,("RADIO_EN","AUDIO_EN"),[(430,753,0),(567,758,0)]):
        route.connect(resolve(signal),[pads[1],tp],.16)
    route.connect(resolve(VIN),[endpoints[0][0],(480,751,1)],.2)
    route.connect(resolve(VIN),[endpoints[1][0],(604,766,2)],.2)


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
            if name:
                fp.FindPadByNumber(str(i)).SetNet(net(name))

    def via(name, x, y):
        v = pcb.PCB_VIA(board)
        v.SetPosition(pcb.VECTOR2I_MM(x, y))
        v.SetWidth(600000)
        v.SetDrill(300000)
        v.SetNet(net(name))
        board.Add(v)

    def run(name, *points, back=False, inner=False, w=.35):
        for a, b in zip(points, points[1:]):
            t = pcb.PCB_TRACK(board)
            t.SetStart(pcb.VECTOR2I_MM(*a))
            t.SetEnd(pcb.VECTOR2I_MM(*b))
            t.SetWidth(pcb.FromMM(w))
            t.SetLayer(pcb.In2_Cu if inner else pcb.B_Cu if back else pcb.F_Cu)
            t.SetNet(net(name))
            board.Add(t)

    for u, x, domain in CELLS:
        en, _, cfg, _, _, raw, ly, _, lx, _, _ = PARTS[f"U{u}"][2]
        def local(name, *points, w=.25):
            run(name, *((x+a, Y+b) for a,b in points), w=w)
        local(en, (-1.2,-1), (-2,-1), (-3,-2), (-3,-4.2), w=.2)
        local(cfg, (-1.2,0), (-3,0), w=.2)
        local(G, (-1.2,-.5), (0,-.5), w=.2)
        local(G, (-1.2,.5), (0,.5), w=.2)
        local(domain+"_CFG3", (-1.2,1), (-1.875,1.8), (-1.875,2.7), w=.2)
        local(G, (-3.525,2.7), (-4.6,2.7), w=.2)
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
    run(G, (30,84), (46,84), w=.6)
    run(VIN, (46.5,48), (50,48), (50,50))
    via(VIN, 50,50)
    run(VIN, (50,50), (50,73.1), (48,75.1), (32,75.1), back=True, w=.5)
    run("V_RADIO", (54.3,82.5), (56,83), (61.2,83), (62.3,81.9), (62.3,66.7), (59.5,66.7), back=True)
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
    # U8, fixed PWM. Take switching paths straight out to the inductor.
    for sign, name, rail in [(-1, LX, VIN), (1, LY, RAW)]:
        run(name, (60.2,80+sign*.5), (61,80+sign*.5), (62,80+sign*1.5), (63,80+sign*1.5))
        run(rail, (59.3,80+sign*1.4), (59.75,80+sign*1.4), (59.8,80+sign*2.8), w=.4)
        run(G, (58.2,80+sign*2.8), (58.2,80+sign*3.6))
        via(G,58.2,80+sign*3.6)
    run(G, (60,80), (61.35,80))
    via(G,61.35,80)
    run(G, (57.85,79.25), (56.9,79.25), w=.2)
    via(G,56.9,79.25)
    run(G, (57.85,80.75), (57.1,80.85), w=.2)
    via(G,57.1,80.85)
    run(G, (58.275,78.6), (57.6,78.6), w=.2)
    via(G,57.6,78.6)
    run(VA, (57.85,80.25), (56.5,80.35), w=.2)
    run(PG, (57.85,79.75), (55.7,79.75), (53.95,79.75), w=.18)
    run(G, (55.5,80.35), (55.5,81.6), (54.7,81.6), w=.2)
    via(G,54.7,81.6)
    run(FB, (58.275,81.4), (56.5,81.6), (55.7,82.95), w=.2)
    run(RAW, (56.7,82.95), (57.3,82.35), w=.2)
    via(RAW,57.3,82.35)
    run(RAW, (57.3,82.35), (60.6,82.15), back=True, w=.2)
    via(RAW,60.6,82.15)
    run(RAW, (60.6,82.15), (60.6,82.8), w=.2)
    run(EN, (58.775,78.6), (58.775,77.95), (57,77.95), (56.7,77.45), (56.7,75.75), w=.18)
    run(G, (55.7,77.45), (55,77.45))
    via(G,55,77.45)
    run(VIN, (59.8,77.2), (60.4,76.6), (61.55,76.2), (62.2,77.35), (64.9,77.35), (66,79.5), w=.5)
    via(VIN,60.4,76.6)
    run(VIN, (50,50), (50,73), (52,75), (60.4,75), (60.4,76.6), inner=True, w=.6)
    for x,y in [(63.5,76.2), (68,79.5)]:
        run(G, (x,y), (x,y-.95))
        via(G,x,y-.95)
    run(RAW, (59.8,82.8), (61.8,82.8), (65,82.8), (66.5,82), (70.5,82), w=.5)
    run(RAW, (61.8,82.8), (61.8,84.4), w=.5)
    run(G, (66.5,84), (70.5,84), w=.5)
    via(G,67.5,84)
    via(G,69.5,83.35)
    run(G, (69.5,83.35), (69.5,84))
    run(OUT, (60.2,84.4), (57,84.45), (55.9,84.4), w=.45)
    via(OUT,55.9,84.4)
    run(OUT, (55.9,84.4), (60,84.4), (62.1,82.3), (62.1,74), (53,66), inner=True, w=.4)
    via(OUT,53,66)
    run(OUT, (53,66), (53.5,66))
