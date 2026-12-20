"""Small-grid fanout for the Rev A digital fixture. Keep In1 solid."""
from heapq import heappop, heappush
from math import ceil, floor
import numpy as np


class Escape:
    def __init__(self, board, pcb):
        self.board, self.pcb = board, pcb
        self.layers = [pcb.F_Cu, pcb.B_Cu, pcb.In2_Cu]
        self.fixed = np.zeros((3, 720, 1020), dtype=bool)
        self.via = np.zeros(self.fixed.shape[1:], dtype=bool)
        self.copper = {}
        for fp in board.GetFootprints():
            for p in fp.Pads():
                if not p.GetNumber():
                    continue
                box = p.GetBoundingBox()
                pos = p.GetPosition()
                x, y = pos.x/1e5, pos.y/1e5
                if y < 510:
                    continue
                w, h = box.GetWidth()/2e5, box.GetHeight()/2e5
                self.mark(p.GetNetname(), x,y,w,h,0)
        for t in board.GetTracks():
            if max(t.GetStart().y,t.GetEnd().y) < 51000000:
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

    def connect(self,name,points,width):

        mask = self.fixed.copy()
        for net, items in self.copper.items():
            if name != net:
                for item in items:
                    mask[item] = True
        connected = [points.pop(0)]
        while points:
            _,start,goal = min((abs(x-u)+abs(y-v),(x,y,z),(u,v,l))
                               for x,y,z in connected for u,v,l in points)
            path = self.search(name,start,goal,mask)
            self.draw(name,path,width)
            connected.append(goal)
            points.remove(goal)

    def search(self,name,start,goal,mask):
        gx,gy,gz = goal
        if mask[gz,gx,gy] or mask[start[2],start[0],start[1]]:
            raise ValueError(f"blocked endpoint {name} goal={mask[gz,gx,gy]}")
        queue = [(0,0,start)]
        prev, cost = {}, {start:0}
        moves = [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
        while queue:
            _,d,a = heappop(queue)
            if d != cost[a]:
                continue
            if a == goal:
                path = [a]
                step = None
                while a != start:
                    b = prev[a]
                    delta = tuple(i-j for i,j in zip(a,b))
                    if step and delta != step:
                        path.append(a)
                    a,step = b,delta
                return [start,*reversed(path)]
            x,y,z = a
            choices = [(x+dx,y+dy,z) for dx,dy in moves]
            if not self.via[x,y] and not mask[0,x,y] and not mask[1,x,y] and not mask[2,x,y]:
                choices.extend((x,y,l) for l in range(3) if l!=z)
            for b in choices:
                u,v,l = b
                if not (275 <= u <= 677 and 520 <= v <= 1010) or (v>855 and u>475):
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
        raise ValueError(f"No escape {len(cost)} nodes for {name} {start} to {goal}")
