"""Switched haptic fixture supply with radio-domain isolation."""
G, VIN, VR = "GND", "VSYS_SWITCHED", "V_RADIO"
EN, OUT = "HAPTIC_EN", "V_HAPTIC"
ON, RAW = "HAP_ON", "HAP_RAW"
SC70 = "Package_TO_SOT_SMD:SOT-363_SC-70-6"
R = "Resistor_SMD:R_0603_1608Metric"
C = "Capacitor_SMD:C_0402_1005Metric"
TP = "TestPoint:TestPoint_Pad_D1.0mm"
PARTS = {
    "U10": ("TPS22919DCKR", SC70, (VIN,G,ON,None,None,RAW), 65.1,58.8,0),
    "U11": ("TXU0101DCKR", SC70, (VR,G,EN,ON,VR,VIN), 66.2,53.6,0),
    "C601": ("100n", C, (VR,G), 64.1,51.45,180),
    "C602": ("100n", C, (VIN,G), 68.5,52.2,0),
    "C603": ("1u", C, (VIN,G), 63.5,56.6,0),
    "R601": ("100k", "Resistor_SMD:R_0402_1005Metric", (ON,G), 66.45,55.85,0),
    "R602": ("100k", "Resistor_SMD:R_0402_1005Metric", (EN,G), 63.7,54.9,180),
    "R603": ("0R_LINK", R, (RAW,OUT), 69.35,57.3,0),
    "D601": ("PMEG2010ER", "Diode_SMD:Nexperia_CFP3_SOD-123W", (OUT,G), 68.4,60.6,90),
    "TP602": (OUT,TP,(OUT,), 69.4,64.5,0),
    "TP603": (G,TP,(G,), 66.8,63.8,0),
}


def net_path(name):
    shared = (G,VIN,VR,EN)
    return ("/" if name in shared else "/06_controls_status/") + name


def place(board,add,pcb):
    from reva_escape import Escape
    groups = {}
    for ref,(value,lib,nets,x,y,rot) in PARTS.items():
        fp = add(board,ref,value,*lib.split(":"),x,y,rotation=rot)
        fp.Reference().SetVisible(False)
        for pin,name in enumerate(nets,1):
            if not name:
                continue
            path = net_path(name)
            net = board.FindNet(path)
            if not net:
                net = pcb.NETINFO_ITEM(board,path)
                board.Add(net)
            pad = fp.FindPadByNumber(str(pin))
            pad.SetNet(net)
            pos = pad.GetPosition()
            groups.setdefault(name,[]).append((round(pos.x/1e5),round(pos.y/1e5),0))
    route = Escape(board,pcb,haptic=True)
    cap_ground = (636,514,0)
    groups[G].remove(cap_ground)
    route.draw("/GND",[cap_ground,(636,533,0),(636,533,2)],.2)
    for name in (VR,RAW,ON,OUT,EN,VIN):
        route.connect(net_path(name),groups[name].copy(),.25 if name in (OUT,VIN,RAW) else .16)
    route.returns("/GND",groups[G])
    route.connect(net_path(EN),[(360,1000,0),groups[EN][0]],.16)
    route.connect(net_path(VR),[(595,667,1),groups[VR][0]],.2)
    route.connect(net_path(VIN),[(500,500,2),groups[VIN][0]],.25)
