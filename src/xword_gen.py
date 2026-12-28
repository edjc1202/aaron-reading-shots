import json,random,re,sys

import collections
BK={'S1':'bank.json','S2':'bank_s2.json','S3':'bank_s3.json'}
EX=set("""celsius electrum abalone kelp grooming plague fluoride enamel strangest suckers gills squirts escapes jars flames nailed bounced tied sealed intervals canceled sketched confessed atomic
shifting coated coating injured polder patina latitude mate felt fungus polio lattice unveil raider aspect exclaim tilted siege poison massage detector termite official labor chief delta native bridge center retire
grocery overheard convinced lavender lagoon depot physics chunk""".split())
S,pool,W,H,N=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5])
try: BOARDS=json.load(open('boards.json'))
except Exception: BOARDS={}
used={w['w'].lower() for k,b in BOARDS.items() for w in b['words']} | {w['w'].lower() for w in json.load(open('board_s3g.json'))['words']}
P=json.load(open('/home/claude/aaron-reading-shots/'+BK[S])); G=[p for p in P if p['pool']==pool]
def cands(p):
    o=[]
    for g in p['glossary']:
        w=g['word'].lower()
        if not re.fullmatch(r'[a-z]{4,8}',w) or w in EX: continue
        o.append(dict(w=w.upper(),en=g['en'],forms=g.get('forms',[]),ko=g['ko'].split(':')[0],pid=p['id'],short=p['short'],dup=w in used))
    f=[c for c in o if not c['dup']]
    return f or o
C=[cands(p) for p in G]
print([len(c) for c in C],file=sys.stderr); assert all(C),[G[i]['id'] for i,c in enumerate(C) if not c]
def try_build(rng):
    grid={}; placed=[]
    order=list(range(len(C))); rng.shuffle(order)
    def can(w,x,y,d):
        dx,dy=(1,0) if d=='A' else (0,1); cross=0
        if (x-dx,y-dy) in grid or (x+dx*len(w),y+dy*len(w)) in grid: return -1
        for i,ch in enumerate(w):
            c=(x+dx*i,y+dy*i)
            if c in grid:
                if grid[c][0]!=ch or grid[c][1]==d or grid[c][1]=='X': return -1
                cross+=1
            else:
                for s in (-1,1):
                    if (c[0]+dy*s,c[1]+dx*s) in grid: return -1
        return cross
    def put(c,x,y,d):
        dx,dy=(1,0) if d=='A' else (0,1)
        for i,ch in enumerate(c['w']):
            k=(x+dx*i,y+dy*i); grid[k]=(ch,'X' if k in grid else d)
        placed.append(dict(c,x=x,y=y,d=d))
    def bbox(extra=[]):
        xs=[k[0] for k in grid]+[e[0] for e in extra]; ys=[k[1] for k in grid]+[e[1] for e in extra]
        return max(xs)-min(xs)+1,max(ys)-min(ys)+1
    first=order.pop(0); c=max(C[first],key=lambda c:len(c['w'])+rng.random()); put(c,0,0,'A')
    pending=order; stuck=0
    while pending and stuck<=len(pending):
        pi=pending.pop(0); best=None
        have={q['w'] for q in placed}
        for c in C[pi]:
            w=c['w']
            if w in have: continue
            for (gx,gy),(ch,gd) in list(grid.items()):
                if gd=='X': continue
                d='D' if gd=='A' else 'A'
                for i,l in enumerate(w):
                    if l!=ch: continue
                    x,y=(gx-i,gy) if d=='A' else (gx,gy-i)
                    cr=can(w,x,y,d)
                    if cr<1: continue
                    dx,dy=(1,0) if d=='A' else (0,1)
                    bw,bh=bbox([(x,y),(x+dx*(len(w)-1),y+dy*(len(w)-1))])
                    if bw>W or bh>H: continue
                    sc=cr*10-(bw*bh)*0.15+rng.random()*3
                    if not best or sc>best[0]: best=(sc,c,x,y,d)
        if best: put(best[1],best[2],best[3],best[4]); stuck=0
        else: pending.append(pi); stuck+=1
    return grid,placed
best=None
for seed in range(N):
    rng=random.Random(seed); g,p=try_build(rng)
    mxp=max(globals().get("mxp",0),len(p))
    if len(p)<len(C): continue
    xs=[k[0] for k in g]; ys=[k[1] for k in g]; a=(max(xs)-min(xs)+1)*(max(ys)-min(ys)+1)
    cross=sum(1 for v in g.values() if v[1]=='X'); sc=cross*8-a
    if not best or sc>best[0]: best=(sc,g,p,seed,a,cross)
if not best: sys.exit("no layout, max placed %d"%mxp)
sc,g,p,seed,a,cross=best
mx=min(k[0] for k in g); my=min(k[1] for k in g)
for w in p: w['x']-=mx; w['y']-=my
cols=max(k[0] for k in g)-mx+1; rows=max(k[1] for k in g)-my+1
# numbering
starts=sorted({(w['y'],w['x']) for w in p}); num={s:i+1 for i,s in enumerate(starts)}
for w in p: w['n']=num[(w['y'],w['x'])]
print('seed',seed,'cols',cols,'rows',rows,'cross',cross,file=sys.stderr)
gg=[['.']*cols for _ in range(rows)]
for (x,y),(ch,_) in g.items(): gg[y-my][x-mx]=ch
print('\n'.join(' '.join(r) for r in gg),file=sys.stderr)
BOARDS[S+('-G' if pool=='game' else '-P')]=dict(cols=cols,rows=rows,words=p)
json.dump(BOARDS,open('boards.json','w'),ensure_ascii=False,indent=1)
for w in sorted(p,key=lambda w:w['n']): print(w['n'],w['d'],w['w'],'*' if w['dup'] else '','|',w['pid'],w['short'],'|',w['en'],'|',w['ko'])
