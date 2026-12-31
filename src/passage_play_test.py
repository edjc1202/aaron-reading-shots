import asyncio
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1920,'height':1080})
    errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
    await pg.goto('http://127.0.0.1:8767/index.html'); await pg.wait_for_timeout(2500)
    n=await pg.evaluate("fetch('bank_s6.json').then(r=>r.json()).then(L=>{window.LL=L;return L.length})"); ok=0; bad=[]
    for i in range(n):
      for k in range(5):
        r=await pg.evaluate("""([i,k])=>{startPlay(LL[i]);P.qi=k;P.phase='q';beginQ();const q=P.qs[k];P.choice=q.answer;if(q.evidence.length)P.proof=q.evidence[q.evidence.length-1];onShoot();const a=P.answers[k];return [LL[i].id,q.type,a.correct,q.evidence.length?a.proofOk:true]}""",[i,k])
        if r[2] and r[3]: ok+=1
        else: bad.append(r)
    print(n,ok,bad,errs[:3]); await b.close()
asyncio.run(main())
