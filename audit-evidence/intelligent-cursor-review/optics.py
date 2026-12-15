"""Test the mounted app layer on controlled, nested, text-free backgrounds."""
from io import BytesIO
from pathlib import Path
import json
from PIL import Image
from playwright.sync_api import sync_playwright

out=Path(__file__).parent
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome")
    p=b.new_page(viewport=dict(width=1440,height=900))
    p.add_init_script("localStorage.setItem('nova.motion','minimal')")
    p.goto("http://127.0.0.1:3000/",wait_until="domcontentloaded")
    p.wait_for_function("!localStorage.getItem('nova.motion')")
    p.evaluate("""()=>{
      const container=document.createElement('div')
      container.style.cssText="position:fixed;left:400px;top:400px;width:600px;height:200px;z-index:999999;background:white"
      const dark=document.createElement('div')
      dark.style.cssText="margin-left:200px;background:#171039;height:100%"
      const white=document.createElement('div')
      white.style.cssText="margin-left:200px;background:white;height:100%"
      dark.append(white);container.append(dark);document.body.append(container)
    }""")
    l=p.locator(".nova-cursor")
    values=[]
    for x,tone,base,hue in [(500,"light",[255]*3,[115,60,215]),(700,"dark",[23,16,57],[235,220,255]),(900,"light",[255]*3,[115,60,215])]:
        p.mouse.move(x,500)
        p.wait_for_timeout(310)
        assert l.get_attribute("data-tone")==tone
        assert l.evaluate("e=>getComputedStyle(e).getPropertyValue('--nova-hue')")=="rgb("+", ".join(map(str,hue))+")"
        im=Image.open(BytesIO(p.screenshot(clip=dict(x=x-90,y=410,width=180,height=180)))).convert("RGB")
        im.save(out/(tone+"-peak.png"))
        for offset,alpha in [(0,.15),(16,.09),(33,.035),(67,0),(80,0)]:
            actual=im.getpixel((90+offset,90))
            expected=[round(v*(1-alpha)+h*alpha) for v,h in zip(base,hue)]
            assert max(abs(a-e) for a,e in zip(actual,expected))<=2,(tone,offset,actual,expected)
            values.append(dict(x=x,tone=tone,offset=offset,actual=actual,expected=expected))
    # Persist observed state across actual document replacement.
    p.evaluate("""()=>{
      const layer=document.querySelector('.nova-cursor')
      document.addEventListener('visibilitychange',()=>{
        if(document.hidden)sessionStorage.setItem('probe',JSON.stringify(
          {hidden:document.hidden,lit:layer.hasAttribute('data-visible')}))
      })
    }""")
    p.goto("http://127.0.0.1:3000/analytics",wait_until="domcontentloaded")
    states=p.evaluate("JSON.parse(sessionStorage.getItem('probe'))")
    print(states,flush=True)
    assert states==dict(hidden=True,lit=False)
    (out/"optics.json").write_text(json.dumps(dict(samples=values,states=states),indent=2))
    b.close()
