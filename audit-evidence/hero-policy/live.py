"""Read-only post-restart checks on the local application."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json
out=Path(__file__).parent
rows={}
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome",args=["--enable-unsafe-swiftshader"])
    p=b.new_page(viewport=dict(width=1440,height=900))
    p.goto("http://127.0.0.1:3000/",wait_until="domcontentloaded")
    for slug in ["","risk","companies","analytics","search","intelligence","reports","watchlist"]:
        if slug:
            p.locator(".nova-sidebar a[href='/"+slug+"']").first.click()
            p.wait_for_url("**/"+slug)
        h=p.locator(".page-hero-frame").first
        h.wait_for()
        p.wait_for_function("document.querySelector('.hero-signal')?.dataset.play==='true'")
        p.wait_for_timeout(850)
        if slug=="risk":
            p.locator(".nova-range").first.wait_for()
            assert p.locator(".nova-range").evaluate_all("els=>els.every(e=>e.min==='18' && e.max==='92')")
        r=h.bounding_box()
        print(slug,r,flush=True)
        p.mouse.move(r["x"]+r["width"]*.8,r["y"]+90)
        p.wait_for_timeout(600)
        data=h.evaluate("""async h=>{
            const a=h.querySelector('.hero-art'), delays=[];
            let last=performance.now();
            for(let i=0;i<40;i++){
              await new Promise(requestAnimationFrame);
              const now=performance.now();delays.push(now-last);last=now;
            }
            delays.sort((a,b)=>a-b);
            return [getComputedStyle(a).scale, +delays[20].toFixed(1),+delays[37].toFixed(1)]
        }""")
        print(slug,data,flush=True)
        assert data[0]=="1.06"
        rows[slug or "overview"]=data
        p.mouse.move(1,1)
    (out/"live.json").write_text(json.dumps(rows,indent=2))
    b.close()
