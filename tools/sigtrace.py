"""One-off: trace pen strokes of img/signature.svg -> img/signature-strokes.json
(needs numpy, pillow, scikit-image, playwright; the site build itself does not)."""
import json, math, sys
import numpy as np
from PIL import Image
from skimage.morphology import skeletonize
from skimage.measure import approximate_polygon
PNG = sys.argv[1]            # signature rendered on white, K pixels per viewBox unit
K = float(sys.argv[2]); OUT = sys.argv[3]
ink = np.array(Image.open(PNG).convert('L')) < 128
sk = skeletonize(ink)
H, W = sk.shape
F = W/808.0                    # group rules / start points are written for the 808px-wide render
pts = set(zip(*np.nonzero(sk)))
N8 = [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
def nb(p): return [(p[0]+a,p[1]+b) for a,b in N8 if (p[0]+a,p[1]+b) in pts]
deg = {p: len(nb(p)) for p in pts}
nodepx = {p for p in pts if deg[p] != 2}
# cluster node pixels
cid = {}; clusters = []
for p in nodepx:
    if p in cid: continue
    st=[p]; cid[p]=len(clusters); cl=[p]
    while st:
        q=st.pop()
        for r in nb(q):
            if r in nodepx and r not in cid: cid[r]=len(clusters); cl.append(r); st.append(r)
    clusters.append(cl)
cent = [tuple(np.mean(c,axis=0)) for c in clusters]
used=set(); edges=[]
for p in nodepx:
    for q in nb(p):
        if q in nodepx or q in used: continue
        path=[p,q]; used.add(q); cur=q; prev=p
        while True:
            nxt=[r for r in nb(cur) if r!=prev and r not in path[-3:]]
            if not nxt: break
            r=nxt[0]
            path.append(r)
            if r in nodepx: break
            used.add(r); prev,cur=cur,r
        a=cid[p]; b=cid.get(path[-1])
        edges.append({'a':a,'b':b,'pts':path})
# also direct node-node adjacency ignored (same cluster). Prune short spurs.
def elen(e): return sum(math.dist(e['pts'][i],e['pts'][i+1]) for i in range(len(e['pts'])-1))
cnt={}
for e in edges:
    for n in (e['a'],e['b']):
        if n is not None: cnt[n]=cnt.get(n,0)+1
keep=[]
for e in edges:
    L=elen(e)
    ends=[e['a'],e['b']]
    spur=any(n is None or len(clusters[n])==1 and deg[clusters[n][0]]==1 for n in ends)
    if spur and L<14*F and not (e['a']==e['b']): continue
    keep.append(e)
edges=keep
# orient + order: greedy pen walk, one group (= one "symbol") at a time, in the order a person signs it
def ends_xy(e): return [cent[e['a']], e['pts'][-1] if e['b'] is None else cent[e['b']]]
def ang(p,q): return math.atan2(q[0]-p[0],q[1]-p[1])
def centroid(e):
    a=np.mean(e['pts'],axis=0); return a[1],a[0]          # (x, y) in 8x pixels
def group(e):
    x,y=centroid(e); x/=F; y*=616.0/H
    if 540<x<670 and 255<y<450: return 4                   # little "JP" symbol
    if x>=475 and y>140: return 3                          # hook + big loop with the arrow
    if x<235 or (x<300 and y>180): return 1                # left symbol (loop, long diagonals, squiggle, curl)
    return 2                                               # star / "A"
STARTS={1:(165,15),2:(350,338),3:(185,452),4:(310,565)}    # (y,x) where the pen touches down
order=[]
for g in (1,2,3,4):
    todo={i for i,e in enumerate(edges) if group(e)==g}
    sy,sx=STARTS[g]; sy*=F; sx*=F
    cur=None
    while todo:
        if cur is None:   # touch down at the start point
            best=None
            for i in todo:
                for r in (False,True):
                    pp=edges[i]['pts'][::-1] if r else edges[i]['pts']
                    d=math.dist(pp[0],(sy,sx))
                    if best is None or d<best[0]: best=(d,i,r)
            _,i,rev=best; lift=True
        else:
            cands=[]
            for i in todo:
                e=edges[i]
                if e['a']==cur_node: cands.append((i,False))
                if e['b']==cur_node and e['a']!=e['b']: cands.append((i,True))
            if cands:
                def turn(c):
                    i,r=c; pp=edges[i]['pts']; pp=pp[::-1] if r else pp
                    a=ang(pp[0],pp[min(8,len(pp)-1)]); return abs((a-curdir+math.pi)%(2*math.pi)-math.pi)
                i,rev=min(cands,key=turn); lift=False
            else:  # pen lift: next closest start; group 1 is signed top to bottom
                best=None
                for i in todo:
                    for r in (False,True):
                        s=(edges[i]['pts'][::-1] if r else edges[i]['pts'])[0]
                        d=math.dist(s,cur)+(0.35*max(0,cur[0]-s[0]) if g==1 else 0.5*max(0,cur[1]-s[1]))
                        if best is None or d<best[0]: best=(d,i,r)
                _,i,rev=best; lift=True
        e=edges[i]; pp=e['pts'][::-1] if rev else e['pts']; todo.discard(i)
        order.append({'pts':pp,'lift':lift,'gap':cur is None and g>1 and len(order)>0 and order[-1].get('g')!=g,'g':g})
        cur=pp[-1]; cur_node=e['a'] if rev else e['b']
        if cur_node is None: cur_node=-1
        curdir=ang(pp[max(0,len(pp)-9)],pp[-1])
# leftover pixels (closed loops without nodes) are ignored; coverage is checked by the caller
out=[]
for o in order:
    poly=approximate_polygon(np.array(o['pts'],float),1.2*F)
    poly=[(round(float(x)/K,2),round(float(y)/K,2)) for y,x in poly]
    d='M'+' L'.join(f'{x} {y}' for x,y in poly)
    L=sum(math.dist(poly[i],poly[i+1]) for i in range(len(poly)-1))
    out.append({'d':d,'len':round(L,2),'lift':o['lift'],'gap':bool(o.get('gap'))})
w=round(1.9*ink.sum()/sk.sum()/K,2)
json.dump({'w':w,'strokes':out},open(OUT,'w'))
print(len(out),'strokes, total length',round(sum(o['len'] for o in out),1))
