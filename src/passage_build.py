import json,re,os
OUT=os.environ.get('RS_OUT','./items'); os.makedirs(OUT,exist_ok=True)  # set season, dateAdded, source with extra={...}
TR={1:(230,260,10,12),2:(260,290,12,14),3:(290,320,14,17)}
def Q(qid,typ,diff,prompt,choices,ans,ev,explain,target=None):
    d={"qid":qid,"type":typ,"difficulty":diff,"prompt":prompt,"choices":choices,"answer":ans,"evidence":ev,"explain":explain}
    if target: d["target"]=target
    return d
def G(word,en,ko,pos="noun",forms=None): return {"word":word,"forms":forms or [word],"pos":pos,"en":en,"ko":ko}
def SL(sub,chunks,core,easy,ko,tip,choices,ans): return dict(sub=sub,chunks=chunks,core=core,easy=easy,ko=ko,tip=tip,choices=choices,answer=ans)
def build(id,title,short,topic,level,pool,P,qs,gl,summary,facts,sl=None,extra=None):
    S=[s for p in P for s in p]
    def idx(sub):
        m=[i+1 for i,s in enumerate(S) if sub in s]
        assert len(m)>=1,(id,sub); return m[0]
    for q in qs: q['evidence']=[idx(e) if isinstance(e,str) else e for e in q['evidence']]
    item={"id":id,"title":title,"short":short,"topic":topic,"level":level,"season":6,"league":"Rookie League","pool":pool,"dateAdded":"2026-12-28","status":"approved",
          "lexileEst":{1:"약 600~700L (추정)",2:"약 700~800L (추정)",3:"약 800~900L (추정)"}[level],"source":"Claude 작성 (S6 초안 2026-12-28)",
          "paragraphs":P,"questions":qs,"glossary":gl,"summary":summary,"factNotes":facts}
    if sl:
        item['sentenceLab']=[]
        for x in sl:
            i=idx(x['sub']); d={k:v for k,v in x.items() if k!='sub'}; d['sid']=i; d['text']=S[i-1]; item['sentenceLab'].append(d)
    if extra: item.update(extra)
    w=len(' '.join(S).split()); msl=round(w/len(S),1); lo,hi,ml,mh=TR[level]
    flag=('' if lo-10<=w<=hi+10 else ' WORDS!')+('' if ml-0.6<=msl<=mh+0.6 else ' MSL!')
    vt=[q for q in qs if q['type']=='vocab']
    for q in vt:
        for t in q.get('target',[]): assert any(t in s for s in S),(id,t)
    print(f"{id} L{level} {w}w msl{msl} ans{[q['answer'] for q in qs]}{flag}")
    json.dump(item,open(f"{OUT}/{id}.json",'w'),ensure_ascii=False,indent=1)
