from pathlib import Path
from playwright.sync_api import sync_playwright
import json

out=Path(__file__).parent
rows={}
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome",args=["--enable-unsafe-swiftshader"])
    p=b.new_page(viewport=dict(width=1280,height=900))
    p.add_init_script("localStorage.setItem('nova.motion','minimal')")
    for slug in ["","analytics","risk","intelligence","reports","companies","search","watchlist"]:
        p.set_viewport_size(dict(width=1280,height=900))
        p.mouse.move(0,0)
        p.goto("http://127.0.0.1:3000/"+slug,wait_until="domcontentloaded",timeout=90000)
        p.wait_for_function("!localStorage.getItem('nova.motion')")
        h=p.locator(".page-hero-frame").first
        h.wait_for()
        if slug=="risk":
            p.locator(".nova-range").first.wait_for()
        p.wait_for_timeout(850)
        overflow=p.evaluate("document.documentElement.scrollWidth-innerWidth")
        result=dict(overflow=overflow)
        print(slug,overflow,flush=True)
        if overflow>1:
            print(p.evaluate("""()=>Array.from(document.querySelectorAll('main *')).filter(e=>e.getBoundingClientRect().right>1282).slice(0,4).map(e=>[e.tagName,e.className?.toString()?.slice(0,75)])"""),flush=True)
        p.set_viewport_size(dict(width=1024,height=900))
        p.wait_for_timeout(400)
        box=h.bounding_box()
        p.mouse.move(box["x"]+box["width"]*.65,box["y"]+90)
        p.wait_for_timeout(600)
        result["resized"]=h.evaluate("e=>getComputedStyle(e.querySelector('.hero-art')).scale")
        result["cursor"]=p.locator(".nova-cursor").evaluate("e=>[e.dataset.tone,e.getBoundingClientRect().width]")
        p.mouse.wheel(0,760)
        p.wait_for_timeout(550)
        result["scroll"]=h.evaluate("e=>getComputedStyle(e.querySelector('.signal-trace')).animationPlayState")
        p.evaluate("window.scrollTo({top:0,behavior:'instant'})")
        p.mouse.move(0,0)
        p.wait_for_timeout(750)
        p.mouse.move(box["x"]+box["width"]*.45,box["y"]+110)
        p.wait_for_timeout(600)
        result["returned"]=h.evaluate("e=>getComputedStyle(e.querySelector('.hero-art')).scale")
        rows[slug or "overview"]=result
        (out/"responsive.json").write_text(json.dumps(rows,indent=2))
    b.close()
assert all(r['overflow']<=1 and r['cursor']==['dark',134] and r['resized']==r['returned']=='1.06' for r in rows.values())
