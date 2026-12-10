"""One-off: trace pen strokes of img/signature.svg -> img/signature-strokes.json
(needs numpy, pillow, scikit-image, playwright; the site build itself does not)."""
import json, math, sys
import numpy as np
from PIL import Image
from skimage.morphology import skeletonize
from skimage.measure import approximate_polygon
PNG = sys.argv[1]            # signature rendered at 8x on white
K = 8.0
ink = np.array(Image.open(PNG).convert('L')) < 128
sk = skeletonize(ink)
H, W = sk.shape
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
    if spur and L<14 and not (e['a']==e['b']): continue
    keep.append(e)
edges=keep
# orient + order: greedy pen walk
def ends_xy(e): return [cent[e['a']], e['pts'][-1] if e['b'] is None else cent[e['b']]]
left=min(range(len(edges)), key=lambda i: min(p[1]+0.6*p[0] for p in ends_xy(edges[i])))  # upper-left start, like a pen
todo=set(range(len(edges))); order=[]
def start_point(e,rev): return (e['pts'][-1] if rev else e['pts'][0])
def ang(p,q): return math.atan2(q[0]-p[0],q[1]-p[1])
cur=None; curdir=None
first=left
e=edges[first]; xs=[e['pts'][0][1], e['pts'][-1][1]]
rev = xs[1] < xs[0]
while todo:
    if cur is None:
        i=first; e=edges[i]; rev= (e['pts'][-1][1]+0.6*e['pts'][-1][0]) < (e['pts'][0][1]+0.6*e['pts'][0][0])
    else:
        # candidates touching current node
        cands=[]
        for i in todo:
            e=edges[i]
            if e['a']==cur_node: cands.append((i,False))
            if e['b']==cur_node: cands.append((i,True))
        if cands:
            def turn(c):
                i,r=c; pp=edges[i]['pts']; pp=pp[::-1] if r else pp
                a=ang(pp[0],pp[min(8,len(pp)-1)]); d=abs((a-curdir+math.pi)%(2*math.pi)-math.pi); return d
            i,rev=min(cands,key=turn)
        else:  # pen lift: nearest start, bias to the right of current x
            best=None
            for i in todo:
                e=edges[i]
                for r in (False,True):
                    s=start_point(e,r); d=math.dist(s,cur)+ (0.5*max(0,cur[1]-s[1]))
                    if best is None or d<best[0]: best=(d,i,r)
            _,i,rev=best
    e=edges[i]; pp=e['pts'][::-1] if rev else e['pts']
    todo.discard(i)
    order.append({'pts':pp,'lift':cur is None or math.dist(pp[0],cur)>3})
    cur=pp[-1]; end_node = e['a'] if rev else e['b']
    cur_node=end_node
    curdir=ang(pp[max(0,len(pp)-9)],pp[-1]); 
    if end_node is None: cur_node=-1
    if cur is None: break
# leftover pixels (closed loops without nodes) are ignored; coverage is checked by the caller
out=[]
for o in order:
    poly=approximate_polygon(np.array(o['pts'],float),1.2)
    poly=[(round(float(x)/K,2),round(float(y)/K,2)) for y,x in poly]
    d='M'+' L'.join(f'{x} {y}' for x,y in poly)
    L=sum(math.dist(poly[i],poly[i+1]) for i in range(len(poly)-1))
    out.append({'d':d,'len':round(L,2),'lift':o['lift']})
json.dump(out,open('img/signature-strokes.json','w'))
print(len(out),'strokes, total length',round(sum(o['len'] for o in out),1))
