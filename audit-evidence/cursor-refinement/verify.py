"""Isolate hover shadow spread and check the loaded cursor in Chrome."""
import json
from pathlib import Path
from statistics import median
from io import BytesIO
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

out = Path(__file__).parent
results = {}
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    p = browser.new_page(viewport=dict(width=1440,height=900))
    p.add_init_script("localStorage.setItem('nova.motion','minimal')")
    p.goto("http://127.0.0.1:3000/",wait_until="domcontentloaded")
    p.wait_for_function("!localStorage.getItem('nova.motion')")
    card = p.locator(".nova-spotlight").first
    card.wait_for()
    p.wait_for_timeout(1300)
    p.mouse.move(394,497)
    p.wait_for_timeout(450)
    layer = p.locator(".nova-cursor")
    assert layer.count()==1 and layer.bounding_box()["width"]==90
    assert card.evaluate("e=>getComputedStyle(e,'::after').backgroundImage.includes('45px')")
    assert layer.evaluate("e=>getComputedStyle(e).clipPath!=='none'")
    # Hold the raised card stationary and isolate the two CSS shadow rules.
    rect = card.bounding_box()
    clip = dict(x=round(rect["x"]+rect["width"]/2)-45,y=round(rect["y"]+rect["height"]),width=90,height=59)
    p.add_style_tag(content=".nova-cursor,.nova-spotlight::after{visibility:hidden!important}html body .nova-spotlight[data-lit]:hover{transition:none!important}")
    def strip():
        p.wait_for_timeout(160)
        return Image.open(BytesIO(p.screenshot(clip=clip))).convert("RGB")
    final = strip()
    override=p.add_style_tag(content="html body .nova-spotlight[data-lit]:hover{box-shadow:0 9px 23px rgb(78 49 156 / .17),inset 0 0 0 1px rgb(123 92 255 / .52)!important}")
    original = strip()
    override.evaluate("e=>e.textContent='html body .nova-spotlight[data-lit]:hover{box-shadow:none!important}'")
    baseline = strip()
    for name,im in (("before",original),("after",final)):
        delta=ImageChops.difference(im,baseline)
        profile=[median(max(delta.getpixel((x,y))) for x in range(90)) for y in range(59)]
        results[name]=dict(shadowBelowPx=max(i+1 for i,n in enumerate(profile) if n>=2),profile=profile)
    assert results["after"]["shadowBelowPx"]<10
    p.reload(wait_until="domcontentloaded")
    p.wait_for_function("!localStorage.getItem('nova.motion')")
    card.wait_for()
    p.wait_for_timeout(1200)
    p.mouse.move(540,40)
    p.wait_for_timeout(300)
    assert layer.evaluate("e=>getComputedStyle(e).getPropertyValue('--nova-radius')==='45px'")
    results["tracking"]=p.evaluate("""async ()=>{
      const layer=document.querySelector('.nova-cursor');
      const times=[]; let last=performance.now();
      for(let i=0;i<140;i++){
        const x=Math.round(440+345*Math.sin(i/18)),y=35;
        document.elementFromPoint(x,y).dispatchEvent(new PointerEvent("pointermove",
          {clientX:x,clientY:y,bubbles:true,pointerType:'mouse'}));
        await new Promise(requestAnimationFrame);
        const now=performance.now();if(i>9) times.push(now-last);last=now;
      }
      times.sort((a,b)=>a-b);
      return {medianMs:+times[65].toFixed(2),p95Ms:+times[123].toFixed(2)};
    }""")
    p.mouse.move(50,430)
    p.wait_for_timeout(200)
    assert layer.get_attribute("data-tone")=="dark"
    p.mouse.move(-1,-1)
    p.wait_for_timeout(120)
    assert layer.evaluate("e=>!e.dataset.visible && getComputedStyle(e).opacity==='0'")
    p.mouse.move(580,42)
    p.wait_for_timeout(200)
    p.evaluate("window.dispatchEvent(new Event('blur'))")
    assert not layer.get_attribute("data-visible")
    p.emulate_media(reduced_motion="reduce")
    assert not layer.is_visible()
    browser.close()
print(results["before"]["shadowBelowPx"],results["after"]["shadowBelowPx"],results["tracking"])
(out/"measurements.json").write_text(json.dumps(results,indent=2))
