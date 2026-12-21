"""Small-grid fanout for the Rev A digital fixture. Keep In1 solid."""
from heapq import heappop, heappush
from math import ceil, floor
import numpy as np


class Escape:
    def __init__(self, board, pcb, mcu=False, codec=False, haptic=False, serial=False):
        self.board, self.pcb = board, pcb
        self.mcu = mcu
        self.codec = codec
        self.haptic = haptic
        self.serial = serial
        min_y = 220 if codec or haptic or serial else 470 if mcu else 510
        self.layers = [pcb.F_Cu, pcb.B_Cu, pcb.In2_Cu]
        self.fixed = np.zeros((3, 720, 1020), dtype=bool)
        self.via = np.zeros(self.fixed.shape[1:], dtype=bool)
        if not (mcu or codec or haptic or serial):
            # Leave translator A-side escape channels and MCU pin field free.
            self.fixed[0,260:525,500:741] = True
            self.via[260:525,500:741] = True
            for y in (533,553,573,593,673,693,713):
                self.fixed[1:,501:515,y-6:y+7] = True
        self.copper = {}
        self.taps = {}
        for fp in board.GetFootprints():
            for p in fp.Pads():
                if not p.GetNumber():
                    continue
                box = p.GetBoundingBox()
                pos = p.GetPosition()
                x, y = pos.x/1e5, pos.y/1e5
                if y < min_y:
                    continue
                w, h = box.GetWidth()/2e5, box.GetHeight()/2e5
                self.mark(p.GetNetname(), x,y,w,h,int(fp.IsFlipped()))
        for t in board.GetTracks():
            if max(t.GetStart().y,t.GetEnd().y) < min_y*100000:
                continue
            if isinstance(t, pcb.PCB_VIA):
                point = t.GetPosition()
                self.mark(t.GetNetname(),point.x/1e5,point.y/1e5,t.GetWidth(pcb.F_Cu)/2e5,t.GetWidth(pcb.F_Cu)/2e5,None)
            else:
                a,b = t.GetStart(),t.GetEnd()
                self.segment(t.GetNetname(),a.x/1e5,a.y/1e5,b.x/1e5,b.y/1e5,
                             self.layers.index(t.GetLayer()), t.GetWidth()/2e5)

    def mark(self, name, x,y,w,h,z):
        def region(margin):
            return (slice(max(0,ceil(x-w-margin)),floor(x+w+margin)+1),
                    slice(max(0,ceil(y-h-margin)),floor(y+h+margin)+1))
        self.via[region(3.99)] = True
        key = (slice(None) if z is None else z, *region(2.25 if name != "/V_RADIO" else 2))
        self.copper.setdefault(name, []).append(key)

    def segment(self,name,x,y,u,v,z,r):
        n = max(1,ceil(min(abs(x-u),abs(y-v))))
        for i in range(n):
            k = (i+.5)/n
            self.mark(name,x+(u-x)*k,y+(v-y)*k,r+abs(u-x)/(2*n),r+abs(v-y)/(2*n),z)

    def draw(self,name,path,width):
        p = self.pcb
        for (x,y,z),(u,v,l) in zip(path,path[1:]):
            if z != l:
                item = p.PCB_VIA(self.board)
                item.SetPosition(p.VECTOR2I_MM(x/10,y/10))
                item.SetWidth(600000)
                item.SetDrill(300000)
                self.mark(name,x,y,3,3,None)
            else:
                item = p.PCB_TRACK(self.board)
                item.SetStart(p.VECTOR2I_MM(x/10,y/10))
                item.SetEnd(p.VECTOR2I_MM(u/10,v/10))
                item.SetLayer(self.layers[z])
                item.SetWidth(p.FromMM(width))
                self.segment(name,x,y,u,v,z,width*5)
            item.SetNet(self.board.FindNet(name))
            self.board.Add(item)

    def blocked(self,name):
        mask = self.fixed.copy()
        for net, items in self.copper.items():
            if name != net:
                for item in items:
                    mask[item] = True
        return mask

    def returns(self,name,points):
        mask = self.blocked(name)
        taps = self.taps.setdefault(name,[])
        offsets = sorted((dx*dx+dy*dy,dx,dy) for dx in range(-27,28) for dy in range(-27,28))
        for point in points:
            x,y,z = point
            for _,dx,dy in offsets:
                u,v = x+dx,y+dy
                if not (0 <= u < self.via.shape[0] and 0 <= v < self.via.shape[1]):
                    continue
                if self.via[u,v] or (name == "/V_AUDIO" and not (268<u<496 and 505<v<736)):
                    continue
                goal = u,v,z
                path = self.search(name,point,goal,mask,local=True)
                if path:
                    self.draw(name,[*path,(u,v,2)],.2)
                    taps.append((u,v))
                    break
            else:
                for u,v in sorted(taps,key=lambda t:abs(t[0]-x)+abs(t[1]-y)):
                    if abs(u-x)+abs(v-y)>65:
                        break
                    path = self.search(name,point,(u,v,z),mask,local=True)
                    if path:
                        self.draw(name,path,.2)
                        break
                else:
                    raise ValueError(f"No plane escape {name} {point}")
                if not path:
                    raise ValueError(f"No tap {name} {point}")

    def connect(self,name,points,width):
        mask = self.blocked(name)
        connected = [points.pop(0)]
        while points:
            _,start,goal = min((abs(x-u)+abs(y-v),(x,y,z),(u,v,l))
                               for x,y,z in connected for u,v,l in points)
            path = self.search(name,start,goal,mask)
            self.draw(name,path,width)
            connected.append(goal)
            points.remove(goal)

    def search(self,name,start,goal,mask,local=False):
        gx,gy,gz = goal
        if mask[gz,gx,gy] or mask[start[2],start[0],start[1]]:
            if local:
                return None
            raise ValueError(f"blocked endpoint {name} {start} to {goal} goal={mask[gz,gx,gy]}")
        queue = [(0,0,start)]
        prev, cost = {}, {start:0}
        starts = {start}
        if self.mcu and start[0] == 507 and start[2] == 2:
            for z in (0,1):
                point = (*start[:2], z)
                if not mask[z,point[0],point[1]]:
                    heappush(queue,(0,0,point))
                    cost[point] = 0
                    starts.add(point)
        moves = [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
        while queue:
            _,d,a = heappop(queue)
            if d != cost[a]:
                continue
            if a == goal:
                path = [a]
                step = None
                while a not in starts:
                    b = prev[a]
                    delta = tuple(i-j for i,j in zip(a,b))
                    if step and delta != step:
                        path.append(a)
                    a,step = b,delta
                return [a,*reversed(path)]
            x,y,z = a
            choices = [(x+dx,y+dy,z) for dx,dy in moves]
            if not local and not self.via[x,y] and not mask[0,x,y] and not mask[1,x,y] and not mask[2,x,y]:
                choices.extend((x,y,l) for l in range(3) if l!=z)
            for b in choices:
                u,v,l = b
                if local and d > 480:
                    continue
                if self.serial:
                    if not (208<=u<=712 and 307<=v<=849):
                        continue
                elif self.haptic:
                    if not (275<=u<=707 and 480<=v<=1010) or v>850 and u>483:
                        continue
                elif self.codec:
                    if not (475<=u<=698 and 225<=v<=495):
                        continue
                elif self.mcu:
                    if not (248<=u<=605 and 470<=v<=770):
                        continue
                elif not (275 <= u <= 677 and 520 <= v <= 1010) or (v>855 and u>475):
                    continue
                if mask[l,u,v]:
                    continue
                diag = x!=u and y!=v
                if diag and (mask[l,x,v] or mask[l,u,y]):
                    continue
                nd = d + (380 if l!=z else 14 if diag else 10)
                if nd >= cost.get(b,10**8):
                    continue
                prev[b], cost[b] = a,nd
                dx,dy = abs(u-gx),abs(v-gy)
                heappush(queue,(nd+12*max(dx,dy)+5*min(dx,dy),nd,b))
        if not local:
            raise ValueError(f"No escape {len(cost)} nodes for {name} {start} to {goal}")
