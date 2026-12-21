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
CTRL = ("CODEC_I2C_SCL", "CODEC_I2C_SDA", "CODEC_IRQ_N")
R = "Resistor_SMD:R_0402_1005Metric"
SC70 = "Package_TO_SOT_SMD:SOT-363_SC-70-6"
CONTROL_PARTS = {
    "U13": ("TCA9800DGKR","Package_SO:VSSOP-8_3x3mm_P0.65mm",
            (AUDIO,*CTRL[:2],G,None,digital[5],digital[4],V),24.55,74.2,0),
    "U14": ("TXU0101DCKR",SC70,(V,G,digital[6],CTRL[2],AUDIO,AUDIO),24,80.4,0),
    "C515": ("100n",C,(AUDIO,G),21.5,71.45,90),
    "C516": ("100n",C,(V,G),25.1,71.4,0),
    "C517": ("100n",C,(V,G),21.7,80.7,90),
    "C518": ("100n",C,(AUDIO,G),26.6,80.45,90),
    "R506": ("4k7",R,(CTRL[0],AUDIO),34,59.6,0),
    "R507": ("4k7",R,(CTRL[1],AUDIO),37.5,59.2,0),
    "R508": ("47k",R,(CTRL[2],AUDIO),26.5,78.4,90),
}
PG, MREQ, MUTE = "CODEC_PG", "CODEC_MUTE_REQUEST_N", "CODEC_MUTE_N"
LOCAL_PG, LOCAL_REQ = "CODEC_PG_LOCAL", "CODEC_MUTE_LOCAL"
SAFETY_PARTS = {
    "U15": ("TPS3840DL30DBVR","Package_TO_SOT_SMD:SOT-23-5",
            (LOCAL_PG,V,G,None,None),65.25,35.35,0),
    "U16": ("TXU0202DCUR","Package_SO:VSSOP-8_2.3x2mm_P0.5mm",
            (LOCAL_PG,G,AUDIO,PG,MREQ,V,V,LOCAL_REQ),65.4,38.65,0),
    "U17": ("SN74LVC1G08DCKR","Package_TO_SOT_SMD:SOT-353_SC-70-5",
            (LOCAL_REQ,LOCAL_PG,G,MUTE,V),60.9,35.7,180),
    "C519": ("100n",C,(V,G),64.3,31.8,0),
    "C520": ("100n",C,(AUDIO,G),65.8,41.25,0),
    "C521": ("100n",C,(V,G),68.6,40.95,0),
    "C522": ("100n",C,(V,G),60.7,38.4,0),
    "R509": ("47k",R,(LOCAL_PG,V),61.9,33.4,0),
    "R510": ("47k",R,(MREQ,G),68.5,36.55,0),
    "R511": ("47k",R,(PG,G),24.4,68.7,0),
    "TP523": (PG,TP,(PG,),24.6,65.8,0),
}


def safety_path(name):
    return ("/" if name in (PG,MREQ,MUTE,V,AUDIO,G) else "/02_power_sequence/") + name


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


def rear_parts(board,add,pcb,resolve,parts):
    def endpoint(ref, number=1):
        pad = board.FindFootprintByReference(ref).FindPadByNumber(str(number))
        pos = pad.GetPosition()
        return (round(pos.x/1e5),round(pos.y/1e5),int(pad.IsOnLayer(pcb.B_Cu)))
    groups = {}
    for ref,(value,lib,nets,x,y,rot) in parts.items():
        fp = add(board,ref,value,*lib.split(":"),x,y)
        fp.Flip(fp.GetPosition(),pcb.FLIP_DIRECTION_TOP_BOTTOM)
        fp.SetOrientationDegrees(rot)
        fp.Reference().SetVisible(False)
        for pin,name in enumerate(nets,1):
            if name:
                net = board.FindNet(resolve(name))
                if not net:
                    net = pcb.NETINFO_ITEM(board,resolve(name))
                    board.Add(net)
                fp.FindPadByNumber(str(pin)).SetNet(net)
                groups.setdefault(name,[]).append(endpoint(ref,pin))
    return groups,endpoint


def place_bus(board,add,pcb,resolve):
    from reva_escape import Escape
    groups,endpoint = rear_parts(board,add,pcb,resolve,BUS_PARTS)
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


def place_control(board,add,pcb,resolve):
    from reva_escape import Escape
    groups,endpoint = rear_parts(board,add,pcb,resolve,CONTROL_PARTS)
    route = Escape(board,pcb,serial=True)
    gnd = endpoint("U13",4)
    route.draw("/GND",[gnd,(214,731,1),(214,731,2)],.2)
    groups[G].remove(gnd)
    point = endpoint("C516",2)
    groups[G].remove(point)
    route.draw("/GND",[point,(256,706,1),(256,706,2)],.2)
    for name,xy in [(digital[4],(255,746)),(digital[5],(247,738))]:
        route.draw(resolve(name),[groups[name][0],(*xy,1),(*xy,2)],.16)
        groups[name][0] = (*xy,2)
    for i,name in reversed(list(enumerate(digital[4:],520))):
        route.connect(resolve(name),[*groups[name],endpoint(f"TP{i}")],.16)
    for i,name in enumerate(CTRL,411):
        route.connect(resolve(name),[*groups[name],endpoint(f"TP{i}")],.16)
    route.connect(resolve(V),[*groups[V],endpoint("C514")],.2)
    pullups = [endpoint("R506",2),endpoint("R507",2)]
    route.returns(resolve(AUDIO),pullups)
    route.connect(resolve(AUDIO),[p for p in groups[AUDIO] if p not in pullups]+[(272,719,1)],.2)
    route.connect(resolve(AUDIO),[(272,719,1),(293,692,1)],.2)
    route.connect(resolve(AUDIO),[(292,620,1),(288,685,1)],.2)
    route.returns("/GND",groups[G])


def place_safety(board,add,pcb):
    from reva_escape import Escape
    groups,endpoint = rear_parts(board,add,pcb,safety_path,SAFETY_PARTS)
    feedback = board.FindFootprintByReference("U1").FindPadByNumber("27")
    feedback.SetNet(board.FindNet(safety_path(PG)))
    groups[PG].append(endpoint("U1",27))
    route = Escape(board,pcb,serial=True)
    gnd = endpoint("U15",3)
    route.draw("/GND",[gnd,(642,330,1),(642,330,2)],.2)
    groups[G].remove(gnd)
    gnd = endpoint("U16",2)
    route.draw("/GND",[gnd,(630,390,1),(630,390,2)],.2)
    groups[G].remove(gnd)
    gnd = endpoint("U17",3)
    route.draw("/GND",[gnd,(619,373,1),(619,373,2)],.2)
    groups[G].remove(gnd)
    for name,pin,xy in [(LOCAL_REQ,1,(628,347)),(LOCAL_PG,2,(626,360))]:
        gate = endpoint("U17",pin)
        route.draw(safety_path(name),[gate,(*xy,1),(*xy,2)],.16)
        groups[name].remove(gate)
        groups[name].append((*xy,2))
    monitor = endpoint("U15",1)
    route.draw(safety_path(LOCAL_PG),[monitor,(626,360,1)],.16)
    groups[LOCAL_PG].remove(monitor)
    audio_in = endpoint("U16",3)
    route.draw(safety_path(AUDIO),[audio_in,(650,384,1),(650,384,2)],.2)
    groups[AUDIO].remove(audio_in)
    groups[AUDIO].insert(0,(650,384,2))
    local_in = endpoint("U16",1)
    route.draw(safety_path(LOCAL_PG),[local_in,(648,398,1),(648,398,2)],.16)
    groups[LOCAL_PG].remove(local_in)
    groups[LOCAL_PG].append((648,398,2))
    status = endpoint("U16",4)
    route.draw(safety_path(PG),[status,(630,379,1),(630,379,2)],.16)
    groups[PG].remove(status)
    groups[PG].insert(0,(630,379,2))
    request = endpoint("U16",8)
    route.draw(safety_path(LOCAL_REQ),[request,(678,395,1),(678,395,2)],.16)
    groups[LOCAL_REQ].remove(request)
    groups[LOCAL_REQ].insert(0,(678,395,2))
    route.connect(safety_path(V),[*groups[V],(705,384,1)],.2)
    for name in (MUTE,LOCAL_REQ,LOCAL_PG,MREQ,PG):
        points = groups[name]
        if name == MUTE:
            points.append(endpoint("TP511"))
        if name == MREQ:
            points.append(endpoint("TP415"))
        route.connect(safety_path(name),points,.16)

    route.connect(safety_path(AUDIO),[*groups[AUDIO],endpoint("C513")],.2)
    route.connect(safety_path(AUDIO),[(297,715,1),(313,711,1)],.2)
    route.returns("/GND",groups[G])
