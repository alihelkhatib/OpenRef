"""H563 LDO digital bring-up subset. Package numbers per DS14258 Fig 10."""
if __package__:
    from .reva_codec import SAI, CTRL, PG
    from .reva_radio import B as BUS
else:
    from reva_radio import B as BUS
    from reva_codec import SAI, CTRL, PG

G, V, VC = "GND", "V_AUDIO", "VCAP"
TP = "TestPoint:TestPoint_Pad_D1.0mm"
R = "Resistor_SMD:R_0402_1005Metric"
C = "Capacitor_SMD:C_0402_1005Metric"
signals = dict(zip((41,135,125,25,124,65,66), (s+"_A" for s in BUS)))
signals.update({70:VC,142:VC,138:"BOOT0",105:"SWDIO",109:"SWCLK",
                77:"AUDIO_UART_TX",78:"AUDIO_UART_RX",32:"VREF_PLUS",27:PG})
signals.update(dict(enumerate(("SAI1_MCLK_A","SAI1_SD_B","SAI1_FS_A","SAI1_SCK_A","SAI1_SD_A"),1)))
signals.update({139:"CODEC_I2C_SCL",140:"CODEC_I2C_SDA",46:"CODEC_IRQ_N",
                114:"CODEC_RESET_N",115:"CODEC_MUTE_REQUEST_N",26:"MIC_BIAS_SENSE",
                47:"POWER_FAULT_N",68:"GAUGE_I2C_SCL",69:"GAUGE_I2C_SDA",
                48:"GAUGE_ALERT_N",57:"AUDIO_CAPTURE_READY",58:"PLAYBACK_COMMIT"})
signals.update(dict.fromkeys((6,17,30,33,39,52,61,72,84,95,106,108,121,131,144),V))
signals.update(dict.fromkeys((16,31,38,51,60,71,83,94,107,120,130,143),G))
PARTS = {"U1": ("STM32H563ZIT6", "Package_QFP:LQFP-144_20x20mm_P0.5mm",
                tuple(signals.get(i) for i in range(1,145)), 38.25,62,0)}

# Coordinates are board-view centres. All parts except U1 are on the back.
for i,(x,y,rot) in enumerate([
    (28,56.3,180),(29,61.25,0),(28,67.75,180),(28,69.25,180),
    (30.5,71,90),(37,71,90),(41.5,71,90),(47,71,90),
    (47.5,65.25,180),(47.5,59.75,180),(47.5,54.25,180),(47.5,52.75,0),
    (41,53,-90),(36,53,-90),(29.5,53,-90)]):
    PARTS[f"C{401+i}"] = ("100n", C, (V,G), x,y,rot)
for i,(value,net,x,y,rot) in enumerate([
    ("2u2",VC,45.2,71,90),("2u2",VC,30.9,53,-90),
    ("4u7",V,39,71.65,90),("1u",V,28,71,0),
    ("100n","VREF_PLUS",31.4,69.3,0),("100n","AUD_RESET_N_A",28.4,65.25,0)]):
    PARTS[f"C{416+i}"] = (value,"Capacitor_SMD:C_0603_1608Metric",(net,G),x,y,rot)
for i,(value,net,ref,x,y) in enumerate([
    ("47R",V,"VREF_PLUS",31.3,67.5),("10k","BOOT0",G,33,53),
    ("47k","AUD_CSN_A",V,39,53),("47k","AUD_REQ_N_A",V,43,69),
    ("47k","RADIO_RESET_REQ_N_A",V,43,67.6),("47k","AUDIO_UART_RX",V,47,68.5),
    ("1k","AUD_RESET_N_A",G,28,63.6)]):
    PARTS[f"R{401+i}"] = (value,R,(net,ref),x,y,0)
fixture = [
    (105,43,55),(109,45,55),(25,31.2,65.6),(77,45,67),(78,47,67),
    (1,31,55.5),(2,31,57.5),(3,31,59.5),(4,31,61.5),(5,31,63.5),
    (139,34,55.5),(140,36,55.5),(46,34,67),(114,41,55.5),(115,39,55.5),
    (26,33.4,65),(47,36,67),(68,38,67),(69,40,67),(48,34,69),
    (57,37.75,69),(58,40.25,69),(17,43,58),(16,45,58)]
for i,(pin,x,y) in enumerate(fixture):
    name = signals[pin]
    PARTS[f"TP{401+i}"] = (name, TP, (name,), x,y,0)


def net_path(name):
    return ("/" if name in (G,V,PG,"CODEC_MUTE_REQUEST_N",*SAI,*CTRL) or name.endswith("_A") and name[:-2] in BUS
            else "/04_audio_processor/") + name


def place(board,add,p):
    from reva_escape import Escape
    groups = {}
    for ref,(value,lib,names,x,y,rot) in PARTS.items():
        if ref == "U1":
            fp = board.FindFootprintByReference(ref)
        else:
            fp = add(board, ref, value, *lib.split(":"), x,y)
            fp.Flip(fp.GetPosition(),p.FLIP_DIRECTION_TOP_BOTTOM)
            fp.SetOrientationDegrees(rot)
        fp.Reference().SetVisible(False)
        for pin,name in enumerate(names,1):
            if not name or name == PG:
                continue
            path = net_path(name)
            net = board.FindNet(path)
            if not net:
                net = p.NETINFO_ITEM(board,path)
                board.Add(net)
            pad = fp.FindPadByNumber(str(pin))
            pad.SetNet(net)
            pos = pad.GetPosition()
            groups.setdefault(name, []).append((round(pos.x/100000),round(pos.y/100000),int(fp.IsFlipped())))
    # Replace the former outer U4-to-U5 supply detour with a plane tap.
    for t in list(board.GetTracks()):
        if t.GetNetname()=="/V_AUDIO" and (50700000 in (t.GetStart().x, t.GetEnd().x) or t.GetEnd().y == 61100000 or t.GetStart().y == 61100000):
            board.Remove(t)
    route = Escape(board,p,mcu=True)
    route.draw("/V_AUDIO", [(523,535,0),(523,535,2)],.25)
    route.connect(net_path(VC),groups.pop(VC),.22)
    supplies = {}
    for name in (V,G):
        supplies[name] = groups.pop(name)

    for i,name in enumerate(BUS):
        y = 543+20*i if i<4 else 683+20*(i-4)
        start = (515,y,0)
        goal = (507,y-10,2)
        route.draw("/"+name+"_A",[start,(507,y,0),(507,y-10,0),goal],.16)
        groups[name+"_A"].insert(0,goal)
    for name in supplies:
        route.returns(net_path(name), [t for t in supplies[name] if t[2]==0])
    for name in ("AUD_REQ_N_A","RADIO_RESET_REQ_N_A"):
        route.connect(net_path(name),groups[name][1:],.16)
        groups[name].pop()
    for i in (68,69):
        route.connect(net_path(signals[i]),groups.pop(signals[i]),.16)
    for name in ("AUD_REQ_N_A","RADIO_RESET_REQ_N_A"):
        route.connect(net_path(name),groups.pop(name),.16)
    for i in (109,105,78,77,114,115,5,4,3,2,1,58,57):
        route.connect(net_path(signals[i]),groups.pop(signals[i]),.16)
    for name in ("AUD_COPI_A","AUD_SCLK_A","AUD_CSN_A","AUD_CIPO_A" ):
        route.connect(net_path(name),groups.pop(name),.16)
    for name in sorted(groups, key=lambda n: (n in {s+"_A" for s in BUS},n!=VC)):
        route.connect(net_path(name),groups[name],.25 if name==VC else .16)
    for name in supplies:
        route.returns(net_path(name),[t for t in supplies[name] if t[2]==1])
    # Join the plane regions across the dense via field with rear copper.
    for a,b in [((523,535,1),(528,650,1)),((528,650,1),(477,645,1))]:
        route.connect("/V_AUDIO",[a,b],.22)
    for track in list(board.GetTracks()):
        if (isinstance(track,p.PCB_VIA) and track.GetNetname() in
            ("/AUD_SCLK_A","/AUD_REQ_N_A","/RADIO_RESET_REQ_N_A") and
            track.GetPosition().x == 50700000):
            board.Remove(track)
    power = p.ZONE(board)
    power.SetLayer(p.In2_Cu)
    power.SetNet(board.FindNet("/V_AUDIO"))
    power.SetLocalClearance(p.FromMM(.15))
    power.SetPadConnection(p.ZONE_CONNECTION_FULL)
    outline = power.Outline()
    outline.NewOutline()
    for x,y in [(26,49.6),(53.5,49.6),(53.5,67),(50.2,67),(50.2,74.3),(26,74.3)]:
        outline.Append(p.VECTOR2I_MM(x,y))
    board.Add(power)
