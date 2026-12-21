"""TAC5111 analog routing and local digital fixture access."""
G, V = "GND", "V_CODEC"
C = "Capacitor_SMD:C_0402_1005Metric"
TP = "TestPoint:TestPoint_Pad_D1.0mm"
digital = ("CODEC_BCLK","CODEC_FSYNC","CODEC_DOUT","CODEC_DIN","CODEC_SCL","CODEC_SDA","CODEC_IRQ")
PARTS = {
    "U3": ("TAC5111IRGER","Package_DFN_QFN:Texas_RGE0024C_VQFN-24-1EP_4x4mm_P0.5mm_EP2.1x2.1mm",
           ("DREG", *digital[:4], V, *digital[4:6], None, None, digital[-1], None,
            G,"MICBIAS","IN1P","IN1M",None,None,"DAC_N","DAC_P",None,None,V,"VREF",G),58,42,0),
    "C504": ("100n",C,("DREG",G),53.8,40.8,180),
    "C505": ("10u","Capacitor_SMD:C_0603_1608Metric",("DREG",G),52.15,39.2,0),
    "C506": ("100n",C,("VREF",G),55.4,37.85,0),
    "C507": ("1u",C,("VREF",G),55.8,32.4,0),
    "C508": ("100n",C,(V,G),57.05,38.3,90),
    "C509": ("10u","Capacitor_SMD:C_0603_1608Metric",(V,G),55.65,35.4,90),
    "C510": ("100n",C,(V,G),53.8,44,0),
    "C511": ("10u","Capacitor_SMD:C_0603_1608Metric",(V,G),52.6,45.2,180),
    "C512": ("1u",C,("MICBIAS",G),61.8,43.5,0),
    "TP515": ("MICBIAS",TP,("MICBIAS",),62.7,40.5,0),
}
for i,(name,x,y) in enumerate(zip(digital,(50,50,50,48.5,54,56,59),
                                          (40.8,43,45.2,47,47.6,48,48))):
    PARTS[f"TP{516+i}"] = (name,TP,(name,),x,y,0)
AUDIO = "V_AUDIO"
SAI = ("SAI1_SCK_A","SAI1_FS_A","SAI1_SD_A","SAI1_SD_B")
BUS_PARTS = {
    "U12": ("TXU0304PWR","Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
            (AUDIO,*SAI,None,G,V,None,digital[2],digital[3],digital[1],digital[0],V),
            61.7,50.25,0),
    "C513": ("100n",C,(AUDIO,G),56.8,53.25,0),
    "C514": ("100n",C,(V,G),67.9,49.1,0),
}


def place(board,add,pcb,resolve):
    from reva_escape import Escape
    groups = {}
    for ref,(value,lib,nets,x,y,angle) in PARTS.items():
        fp = board.FindFootprintByReference(ref) if ref == "U3" else add(
            board,ref,value,*lib.split(":"),x,y,rotation=angle)
        fp.Reference().SetVisible(False)
        for pin,name in enumerate(nets,1):
            if not name:
                continue
            path = resolve(name)
            net = board.FindNet(path)
            if not net:
                net = pcb.NETINFO_ITEM(board,path)
                board.Add(net)
            pad = fp.FindPadByNumber(str(pin))
            pad.SetNet(net)
            pos = pad.GetPosition()
            groups.setdefault(name,[]).append((round(pos.x/1e5),round(pos.y/1e5),0))
    route = Escape(board,pcb,codec=True)
    for name, ref in [(V,"TP510"),("IN1P","TP513"),("IN1M","TP514"),("DAC_P","TP506"),("DAC_N","TP508")]:
        pos = board.FindFootprintByReference(ref).GetPosition()
        groups[name].append((round(pos.x/1e5), round(pos.y/1e5), 0))
    point = next(p for p in groups[G] if p[:2] == (559,378))
    groups[G].remove(point)
    route.draw("/GND",[point,(560,376,0),(560,376,1)],.2)
    groups[G].remove((570,378,0))
    route.draw("/GND",[(570,378,0),(571,376,0),(571,376,1)],.2)
    groups[G].remove((543,440,0))
    route.draw("/GND",[(543,440,0),(546,445,0),(546,445,1)],.2)
    for name,via in [(digital[4],(563,460)),(digital[5],(572,452)),(digital[6],(588,459))]:
        start, end = groups[name]
        route.draw(resolve(name),[start,(*via,0),(*via,1)],.16)
        route.connect(resolve(name),[(*via,1),end],.16)
    for name in ("DREG","VREF","MICBIAS","DAC_P","DAC_N","IN1M","IN1P",digital[3],digital[2],*digital[:2],V):
        route.connect(resolve(name),groups[name],.2 if name == V else .16)
    route.returns("/GND", groups[G])


def place_bus(board,add,pcb,resolve):
    from reva_escape import Escape
    groups = {}
    def endpoint(ref, number):
        pad = board.FindFootprintByReference(ref).FindPadByNumber(str(number))
        pos = pad.GetPosition()
        return (round(pos.x/1e5),round(pos.y/1e5),int(pad.IsOnLayer(pcb.B_Cu)))
    for ref,(value,lib,nets,x,y,rot) in BUS_PARTS.items():
        fp = add(board,ref,value,*lib.split(":"),x,y)
        fp.Flip(fp.GetPosition(),pcb.FLIP_DIRECTION_TOP_BOTTOM)
        fp.SetOrientationDegrees(rot)
        fp.Reference().SetVisible(False)
        for pin,name in enumerate(nets,1):
            if name:
                fp.FindPadByNumber(str(pin)).SetNet(board.FindNet(resolve(name)))
                groups.setdefault(name,[]).append(endpoint(ref,pin))
    route = Escape(board,pcb,serial=True)
    launches = [(671,516),(664,509),(662,496),(673,502)]
    for i in range(4):
        name = digital[i]
        start = groups[name][0]
        x,y = launches[i]
        route.draw(resolve(name),[start,(x,y,1),(x,y,2)],.16)
    route.connect(resolve(V),[*groups[V],endpoint("C510",1)],.2)
    for name,ref in zip(reversed(SAI),("TP407","TP410","TP408","TP409")):
        route.connect(resolve(name),[groups[name][0],endpoint(ref,1)],.16)
    for i in (2,3,1,0):
        name = digital[i]
        route.connect(resolve(name),[(*launches[i],2),endpoint(f"TP{516+i}",1)],.16)
    route.connect(resolve(AUDIO),[*groups[AUDIO],(402,532,2)],.2)
    route.connect(resolve(AUDIO),[(368,525,1),(395,530,1)],.2)
    route.returns("/GND",groups[G])
