"""Capture redacted movement on real routes and check the composited viewport layer."""
from io import BytesIO
from pathlib import Path
import json, sys
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

out = Path(__file__).resolve().parent
routes = ["overview", "intelligence", "risk", "analytics", "search", "reports", "companies", "watchlist"]
redact = """
body *,body *::before,body *::after {-webkit-text-fill-color:transparent!important;text-shadow:none!important}
body img:not(.cosmic-hero-image),body canvas,body svg:not(.lucide,.nova-kpi-icon),body video,body iframe {opacity:0!important}
"""
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome",args=["--enable-unsafe-swiftshader"])
    p = browser.new_page(viewport={"width":1440,"height":900})
    p.set_default_timeout(60000)
    p.add_init_script("localStorage.setItem('nova.motion','minimal')")
    for slug in sys.argv[1:] or routes:
        print(slug,flush=True)
        p.goto("http://127.0.0.1:3000/"+("" if slug=="overview" else slug),wait_until="domcontentloaded")
        p.locator(".page-hero-frame").first.wait_for()
        p.wait_for_function("!localStorage.getItem('nova.motion')")
        p.add_style_tag(content=redact)
        p.wait_for_timeout(1800)
        layer=p.locator(".nova-cursor")
        assert layer.count()==1 and layer.get_attribute("aria-hidden")=="true"
        frames=[]
        rows=[]
        def check(label,x,y,tone=None):
            x,y=round(x),round(y)
            p.mouse.move(x,y,steps=3)
            p.wait_for_timeout(320)
            state=layer.evaluate("""(l,[x,y])=>{
              const s=getComputedStyle(l), r=l.getBoundingClientRect(), t=document.elementFromPoint(x,y);
              const a=document.querySelector('[data-lit]'),i=document.querySelector('[data-nova-icon]');
              const edge=a&&getComputedStyle(a,'::after');
              return {tone:l.dataset.tone,hue:s.getPropertyValue('--nova-hue'),gradient:s.backgroundImage,
                centered:r.width===134&&r.height===134&&Math.abs(r.left+67-x)<1&&Math.abs(r.top+67-y)<1,
                visible:s.opacity==='1'&&s.pointerEvents==='none'&&getComputedStyle(t).cursor!=='none',
                owners:document.querySelectorAll('[data-lit]').length,
                edge:a?.dataset.novaEdge,mask:edge?.maskComposite,alpha:edge?.opacity,
                icon:i&&getComputedStyle(i).scale, lift:a&&getComputedStyle(a).translate}
            }""",[x,y])
            assert state["centered"] and state["visible"] and state["owners"]<=1,state
            assert not tone or state["tone"]==tone,(label,state)
            assert "67px" in state["gradient"] and "0.15" in state["gradient"],state
            frame=Image.open(BytesIO(p.screenshot(style=redact,caret="initial"))).convert("RGB")
            frames.append(frame.resize((960,600)))
            if label in ("header","sidebar","modal","dropdown","gutter","hero"):
                clip=dict(x=x-25,y=y-25,width=50,height=50)
                hidden=p.add_style_tag(content=".nova-cursor{visibility:hidden!important}")
                plain=Image.open(BytesIO(p.screenshot(clip=clip,caret="initial"))).convert("RGB")
                hidden.evaluate("e=>e.remove()")
                delta=ImageChops.difference(plain,frame.crop((x-25,y-25,x+25,y+25)))
                state["changed"]=sum(max(c)>4 for c in delta.get_flattened_data())
                assert state["changed"]>500,(label,state)
            rows.append(dict(label=label,x=x,y=y,**state))
            print(label,state.get("edge"),state["icon"],flush=True)
            return state

        def hit(label,selector,rx=.5,ry=.5):
            e=p.locator(selector).first
            if not e.count(): return
            e.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})")
            p.wait_for_timeout(400)
            b=e.bounding_box()
            if not b:return
            x=b["x"]+rx*b["width"]
            y=b["y"]+ry*b["height"]
            if 0<x<1440 and 70<y<900:return check(label,x,y)

        check("sidebar",100,805,"dark")
        nav=hit("navigation",".nova-nav:visible",.34)
        assert nav["icon"]=="1.06" and nav["edge"]=="trace" and nav["alpha"]=="1",nav
        check("header",640,36,"light")
        check("hero",385,168,"dark")
        check("art",1130,190,"dark")
        check("gutter",273,365,"light")
        if slug=="overview":
            p.locator('[aria-controls="monitoring-details"]:visible').first.click()
            hit("dropdown","#monitoring-details:visible",.25,.29)
            p.keyboard.press("Escape")
            assert not p.locator("#monitoring-details:visible").count()
        if slug=="watchlist":
            trigger=p.get_by_role("button",name="Add Category").first
            trigger.click()
            hit("modal","[role=dialog]",.02,.3)
            p.keyboard.press("Escape")
            p.wait_for_timeout(350)
            assert not p.locator("[role=dialog]").count()
            print("focus restored",trigger.evaluate("e=>e===document.activeElement"),flush=True)
        for name,sel in [
          ("panel",".nova-spotlight:visible,main section.border:visible,main article.border:visible"),
          ("metric",".nova-spotlight:visible"),("icon","main button:visible:enabled .lucide,main .nova-spotlight .lucide"),
          ("search","main input[placeholder]:visible"),("slider","input[type=range]:visible"),
          ("topic",".companies-topic-card:visible"),("article",".nova-article:visible,.nova-results li:visible"),
          ("report","article.bg-surface-raised:visible"),("category",".category-card:visible"),
          ("plot",".recharts-wrapper:visible,main canvas:visible"),("table","main table:visible"),
          ("empty",".nova-empty-icon:visible"),("footer","footer:visible")]:
            hit(name,sel,.25 if name!="icon" else .5,.37)
        if slug=="overview":
            metrics=p.locator(".nova-kpi-icon")
            assert metrics.count()==5
            metrics.first.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})")
            p.mouse.move(8,8)
            p.wait_for_timeout(350)
            for j,metric in enumerate(metrics.all()):
                color=metric.evaluate("e=>getComputedStyle(e).color")
                b=metric.bounding_box()
                result=check("metric-"+str(j),b["x"]+14,b["y"]+14)
                assert result["icon"]=="1.06" and result["lift"]=="0px -3px"
                if j>=3:assert metric.evaluate("e=>getComputedStyle(e).color")==color
            for pos in range(0,100,12):
                p.evaluate("""n=>{const a=[...document.querySelectorAll('main,main *,body *'),document.scrollingElement]
                  .filter(e=>e.clientWidth>700&&e.scrollHeight>e.clientHeight+10&&getComputedStyle(e).overflowY!=='hidden');
                  for (const e of a)e.scrollTop=(e.scrollHeight-e.clientHeight)*n/96}""",pos)
                check("scroll",320+pos*10,480)
        p.emulate_media(reduced_motion="reduce")
        p.mouse.move(65,255)
        p.wait_for_timeout(220)
        assert not layer.is_visible() and not p.locator("[data-lit]").count()
        frames.append(Image.open(BytesIO(p.screenshot(style=redact,caret="initial"))).resize((960,600)))
        p.emulate_media(reduced_motion="no-preference",forced_colors="active")
        p.mouse.move(90,405)
        assert not layer.is_visible()
        p.emulate_media(forced_colors="none")
        frames[0].save(out/(slug+"-cursor.webp"),save_all=True,append_images=frames[1:],duration=410,loop=0,quality=93)
        (out/(slug+"-cursor.json")).write_text(json.dumps(rows,indent=2))
    browser.close()
