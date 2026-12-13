"""Read-only Chrome acceptance checks. Keep full UI captures outside Git."""
import hashlib
import json
import os
from pathlib import Path
from io import BytesIO
from PIL import Image
from playwright.sync_api import sync_playwright

folder = Path(__file__).parent
private = Path(os.environ["TEMP"]) / "nova-visual-private"
private.mkdir(exist_ok=True)
rows = {}
base = os.environ.get("AUDIT_BASE_URL", "http://127.0.0.1:3000")
frames = []


def open_route(slug):
    page.goto(base + "/" + slug, wait_until="domcontentloaded", timeout=90000)
    page.wait_for_function("document.documentElement.dataset.motion==='immersive' && !localStorage.getItem('nova.motion')")
    page.wait_for_timeout(1500)


def point(selector, scroll=False):
    loc = page.locator(selector).first if isinstance(selector,str) else selector
    loc.wait_for()
    if scroll:
        loc.evaluate("e=>e.scrollIntoView({behavior:'instant',block:'center'})")
        page.wait_for_timeout(450)
    box = loc.bounding_box()
    return round(box['x']+box['width']/2),round(box['y']+box['height']/2)


def sample(name, xy, tone="light"):
    x,y = xy
    page.mouse.move(x,y,steps=5)
    page.wait_for_timeout(450)
    state = page.locator(".nova-cursor").evaluate("""(e,[x,y])=>{
      const rect=e.getBoundingClientRect(), s=getComputedStyle(e), t=document.elementFromPoint(x,y);
      const card=t.closest('.nova-spotlight[data-lit]');
      const local=card && getComputedStyle(card,'::after');
      return {tone:e.dataset.tone,center:Math.hypot(rect.x+155-x,rect.y+155-y),
        gradient:s.backgroundImage,hit:t.tagName,opacity:s.opacity,passive:s.pointerEvents==='none',
        owner:e.dataset.visible, clipped:s.clipPath!=='none',
        local:local?.opacity==='1',layers:document.querySelectorAll('.nova-cursor').length}
    }""", [x,y])
    print(name,xy,state['tone'],state['owner'],state['hit'],flush=True)
    assert state["tone"]==tone and state["center"]<1 and state["passive"],state
    assert state["opacity"]=="1" and state["layers"]==1 and state["local"]==state["clipped"],state
    assert '155px' in state['gradient'] and '52%' in state['gradient'] and '0, 0, 0, 0' in state['gradient']
    rows[name] = state
    page.screenshot(path=private/(name+'.png'))
    (folder/'surfaces.json').write_text(json.dumps(rows,indent=2))


def travel(start,end):
    # Suppress text, external images and vector labels while preserving hit testing.
    mask=page.add_style_tag(content="""
      body * { -webkit-text-fill-color:transparent!important; text-shadow:none!important; caret-color:transparent!important }
      body :is(svg,img,canvas,video,iframe) {opacity:0!important}
    """)
    for i in range(15):
        page.mouse.move(*(a+(b-a)*i/14 for a,b in zip(start,end)))
        page.wait_for_timeout(55)
        frames.append(Image.open(BytesIO(page.screenshot())).resize((720,450)))
    mask.evaluate("e=>e.remove()")
    frames[0].save(folder/'boundaries.webp',save_all=True,append_images=frames[1:],duration=115,loop=0,quality=80)


def zoom(slug):
    frame = page.locator(".page-hero-frame").first
    anchor = frame.locator("h1").first
    before = anchor.bounding_box()
    box = frame.bounding_box()
    for _ in range(2):
        page.mouse.click(box["x"]+box["width"]*.75,box["y"]+105)
        series=frame.evaluate("""async h=>{
          const art=h.querySelector('.hero-art'), a=art.getAnimations().find(a=>a.effect.getKeyframes().some(k=>k.scale==='1.065'));
          if(!a) return [];
          const r=h.getBoundingClientRect(), points=[];
          while(a.playState==='running'){
            const b=art.getBoundingClientRect();
            points.push([parseFloat(getComputedStyle(art).scale)||1,b.width>=r.width-2,b.height>=r.height-2,h.querySelector('h1').getBoundingClientRect().y]);
            await new Promise(requestAnimationFrame);
          }
          return points
        }""")
        assert len(series)>1 and series[0][0]>series[-1][0] and max(s[0] for s in series)<=1.066,series[:2]
        assert all(w and h and abs(y-before["y"])<1 for _,w,h,y in series)
        assert anchor.bounding_box()==before
        print(slug,"zoom",len(series),series[0][0],series[-1][0],flush=True)
    page.emulate_media(reduced_motion="reduce")
    page.mouse.click(box["x"]+box["width"]*.75,box["y"]+105)
    page.wait_for_timeout(250)
    print("reduced",frame.evaluate("h=>[getComputedStyle(h.querySelector('.hero-art')).scale,getComputedStyle(h.querySelector('.signal-trace')).animationName,h.querySelector('.signal-trace').getAnimations().length]"),flush=True)
    assert frame.evaluate("h=>getComputedStyle(h.querySelector('.hero-art')).scale==='none' && !h.querySelector('.signal-trace').getAnimations().length")
    page.emulate_media(reduced_motion="no-preference")
    page.wait_for_timeout(350)


with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome",args=["--enable-unsafe-swiftshader"])
    page=browser.new_page(viewport=dict(width=1440,height=900))
    page.set_default_timeout(15000)
    page.add_init_script("localStorage.setItem('nova.motion','minimal')")
    assets=[]
    page.on("response",lambda res:assets.append(res) if res.url.endswith("companies-earth-v2.webp") else None)
    open_route("")
    zoom("overview")
    sample("coverage",point(".nova-spotlight"))
    sample("white-header",(512,35))
    sample("white-space",(655,44))
    sample("lavender-gap",(273,365))
    sample("sidebar",(92,704),"dark")
    sample("selected",point(".nova-sidebar a[aria-current=page]"),"dark")
    sample("unselected",point(".nova-sidebar a:not([aria-current])"),"dark")
    sample("hero",(888,208),"dark")
    page.locator('[aria-controls="monitoring-details"]:visible').first.click()
    sample("popover",point("#monitoring-details:visible"))
    page.keyboard.press("Escape")
    open_route("companies")
    digest=hashlib.sha256(assets[-1].body()).hexdigest()
    assert digest==hashlib.sha256((folder.parents[1]/"frontend/public/companies-earth-v2.webp").read_bytes()).hexdigest()
    print("asset",digest,flush=True)
    zoom("companies")
    assert page.locator(".earth-network").evaluate("""e=>e.dataset.play==='true' && e.querySelectorAll('.earth-pulse').length===7 &&
        [...e.querySelectorAll('.signal-trace,.earth-pulse,.earth-dawn')].every(n=>getComputedStyle(n).animationPlayState==='running')""")
    for i in range(3):
        xy=point(page.locator(".companies-topic-card").nth(i),True)
        sample("priority-"+str(i),xy)
    travel(xy,(1416,xy[1]))
    open_route("risk")
    sample("chart",point(".risk-chart-enter",True))
    sample("configuration",point("input[type=range]",True))
    open_route("search")
    sample("search",point('input[placeholder*="Search article"]',True))
    open_route("intelligence")
    sample("article",point(".intel-feature",True))
    page.get_by_role("button",name="View Article").first.click()
    modal=point(".nova-reader")
    sample("modal",modal)
    sample("scroll",(modal[0],modal[1]+95))
    travel(modal,(70,450))
    page.keyboard.press("Escape")
    open_route("reports")
    purple=point("button.nova-button.bg-primary")
    white=point("button.nova-button.bg-surface")
    sample("report",point("main section"))
    sample("white-button",white)
    sample("purple-button",purple,"dark")
    travel(white,purple)
    choices=page.locator('input[type=checkbox]:enabled').filter(visible=True)
    print("choices",choices.count(),flush=True)
    for i in range(2):
        choices.nth(i).check()
    table=point("table",True)
    sample("table",table)
    travel(table,(270,table[1]))
    browser.close()
