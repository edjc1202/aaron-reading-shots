"""Mechanical check of a passage bank. usage: python3 src/passage_check.py bank_s6.json [ID ...]
Prints problems only, then totals. It does not judge meaning: the expert reading in the guide still has to be done."""
import json,re,sys
TR={1:(220,270,9.4,12.6),2:(250,300,11.4,14.6),3:(280,330,13.4,17.6)}
d=json.load(open(sys.argv[1])); d=d if isinstance(d,list) else d['passages']; want=set(sys.argv[2:])
pos=[0]*4; longest=total=bad=0
def no(p,q,m):
    global bad; bad+=1; print('PROBLEM',p['id'],q,m)
for p in d:
    if want and p['id'] not in want: continue
    P=[x if isinstance(x,list) else re.split(r'(?<=[.!?]) ',x) for x in p['paragraphs']]
    S=[s for x in P for s in x]; pr=[i+1 for i,x in enumerate(P) for _ in x]; t=' '.join(S); w=len(t.split()); m=w/len(S); lo,hi,a,b=TR[p['level']]
    if not lo<=w<=hi: no(p,'-','words %d'%w)
    if not a<=m<=b: no(p,'-','sentence length %.1f'%m)
    for g in p['glossary']:
        if not any(f in t for f in g['forms']): no(p,'gloss',g['word'])
    if len(p['questions'])!=5: no(p,'-','questions %d'%len(p['questions']))
    for q in p['questions']:
        c,k=q['choices'],q['answer']; total+=1; pos[k]+=1; L=[len(x) for x in c]
        if L[k]==max(L) and L.count(max(L))==1: longest+=1
        if len(c)!=4 or len({x.strip().lower() for x in c})!=4: no(p,q['qid'],'choices')
        if not q['evidence'] and q['type']!='main': no(p,q['qid'],'no evidence')
        if any(not 1<=e<=len(S) for e in q['evidence']): no(p,q['qid'],'evidence out of range'); continue
        # proof step is played only for one-sentence-provable types; more than 4 accepted sentences means the question is not that kind
        if q['type'] not in ('main','summary','role','view','change','proof') and not q.get('noProof') and len(q['evidence'])>4: no(p,q['qid'],'proof step with %d accepted sentences: narrow it or set noProof'%len(q['evidence']))
        for n in re.findall(r'[Pp]aragraph (\d)',q['explain']):
            if q['evidence'] and int(n) not in [pr[e-1] for e in q['evidence']]: no(p,q['qid'],'explain names paragraph '+n)
        v=re.search(r'"(.+)" in paragraph (\d)',q['prompt'])
        if v and v.group(1) not in ' '.join(P[int(v.group(2))-1]): no(p,q['qid'],'word not in paragraph '+v.group(2))
print('questions',total,'answer longest %d%%'%round(100*longest/max(total,1)),'(limit 40%) positions',pos,'problems',bad)
