"""Exercise the mounted provider through client navigation without recording application data."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome",args=["--enable-unsafe-swiftshader"])
    p=b.new_page(viewport=dict(width=1440,height=900))
    p.add_init_script("localStorage.setItem('nova.motion','minimal')")
    p.goto("http://127.0.0.1:3000/",wait_until="domcontentloaded",timeout=90000)
    p.wait_for_function("!localStorage.getItem('nova.motion')")
    layer=p.locator(".nova-cursor")
    c=p.context.new_cdp_session(p)
    c.send("Performance.enable")
    c.send("Runtime.enable")
    doc=c.send("Runtime.evaluate",dict(expression="document"))["result"]["objectId"]
    def sample():
        c.send("HeapProfiler.collectGarbage")
        listeners=c.send("DOMDebugger.getEventListeners",dict(objectId=doc))["listeners"]
        metrics=c.send("Performance.getMetrics")["metrics"]
        return dict(moves=sum(i["type"]=="pointermove" for i in listeners),heap=next(i["value"] for i in metrics if i["name"]=="JSHeapUsedSize"))
    def active():
        assert layer.count()==1
        assert layer.get_attribute("data-visible") and p.locator("[data-lit]").count()<=1
    results=[sample()]
    for _ in range(2):
        for route in ["analytics","search","risk",""]:
            p.locator('.nova-nav[href="/'+route+'"]:visible').first.click()
            p.wait_for_url("http://127.0.0.1:3000/"+route)
            p.locator(".page-hero-frame").first.wait_for()
            for i in range(24):
                p.mouse.move(35+(i*241)%1320,130+(i*103)%650)
                if i%6==0:p.mouse.wheel(0,120)
            p.wait_for_timeout(350)
            active()
            p.evaluate("scrollTo({top:0,behavior:'instant'})")
        results.append(sample())
        print(results[-1],flush=True)
    assert len({m["moves"] for m in results})==1
    # The development-only Next toolbar overlaps the navigation button.
    p.locator("nextjs-portal #devtools-indicator").evaluate_all("nodes=>nodes.forEach(node=>node.style.display='none')")
    for action in ("Collapse","Expand"):
        p.get_by_role("button",name=action+" navigation").first.click()
        p.mouse.move(365,186,steps=9)
        p.wait_for_timeout(300)
        active()
    p.mouse.move(-10,-10)
    p.wait_for_timeout(120)
    assert not layer.get_attribute("data-visible")
    p.mouse.move(200,340)
    p.wait_for_timeout(240)
    active()
    p.evaluate("window.dispatchEvent(new Event('blur'))")
    assert not layer.get_attribute("data-visible")
    p.mouse.move(220,400)
    p.wait_for_timeout(150)
    p.evaluate("document.dispatchEvent(new PointerEvent('pointercancel'))")
    assert not layer.get_attribute("data-visible")
    p.evaluate("""()=>{
      const r=document.createRange();r.selectNodeContents(document.querySelector('main h1'));
      getSelection().removeAllRanges();getSelection().addRange(r)
    }""")
    p.mouse.move(475,185)
    assert p.evaluate("getSelection().toString().length>0")
    p.evaluate("document.documentElement.style.fontSize='125%'")
    p.set_viewport_size(dict(width=1152,height=720))
    p.wait_for_timeout(400)
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    Path(__file__).with_name("stress.json").write_text(json.dumps(results,indent=2))
    surfaces=[]
    p.set_viewport_size(dict(width=1440,height=900))
    def visit(route):
        p.goto("http://127.0.0.1:3000/"+route,wait_until="domcontentloaded",timeout=90000)
        p.wait_for_function("!localStorage.getItem('nova.motion')")
        p.locator("nextjs-portal #devtools-indicator").evaluate_all("nodes=>nodes.forEach(node=>node.style.display='none')")
    def hover(label,node):
        node.first.hover(timeout=45000)
        p.wait_for_timeout(300)
        active()
        assert layer.evaluate("e=>getComputedStyle(e).pointerEvents==='none'")
        surfaces.append([label,layer.get_attribute("data-tone")])
        print(surfaces[-1],flush=True)
    visit("risk")
    hover("risk bars",p.locator(".risk-chart-enter g.cursor-pointer"))
    visit("reports")
    boxes=p.locator('input[type=checkbox][aria-label*="comparison"]:enabled:not(:checked)')
    boxes.first.check()
    boxes.first.check()
    hover("comparison table",p.locator(".nova-comparison table"))
    for fmt in ("pdf","xlsx","csv"):
        link=p.locator("[data-report-format="+fmt+"]")
        hover(fmt,link)
        assert link.first.locator("[data-nova-icon]").count()==1
    visit("search")
    p.get_by_role("button",name="keyword",exact=True).click()
    field=p.get_by_placeholder("Search article titles and content...")
    field.fill("nomatchqzyxnv7291508")
    p.locator('form button[type=submit]:enabled').first.wait_for()
    field.press("Enter")
    hover("empty",p.get_by_text("No articles matched the current search and filters."))
    hover("filters",p.get_by_role("button",name="Advanced Filters"))
    visit("companies")
    root=p.locator(".globe-root")
    root.scroll_into_view_if_needed()
    marker=root.get_by_role("button").first
    marker.wait_for(timeout=60000)
    hover("location",marker)
    marker.press("Enter")
    hover("location popup",p.locator("[role=dialog]"))
    p.keyboard.press("Escape")
    marker.wait_for()
    canvas=root.locator("canvas").first
    hover("globe",canvas)
    assert surfaces[-1][1]=="dark"
    box=canvas.bounding_box()
    p.mouse.down()
    p.mouse.move(box["x"]+box["width"]*.59,box["y"]+box["height"]*.53,steps=9)
    p.mouse.up()
    active()
    Path(__file__).with_name("extra.json").write_text(json.dumps(surfaces,indent=2))
    b.close()
