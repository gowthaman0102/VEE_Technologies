"""Chrome captures on real surfaces. Hide customer text without removing targets."""
import json
import sys
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

stage = sys.argv[1]
out = Path(__file__).parent
stats = {}
frames = []

def open_page(route):
    p.goto("http://127.0.0.1:3000/"+route, wait_until="domcontentloaded")
    p.wait_for_function("!localStorage.getItem('nova.motion')")
    p.wait_for_timeout(1300)
    p.add_style_tag(content="""
      body * { -webkit-text-fill-color:transparent!important; text-shadow:none!important; caret-color:transparent!important }
      body :is(svg,img,canvas,video,iframe) {opacity:0!important}
      body .cosmic-hero-image {opacity:1!important}
    """)

def shoot(box):
    return Image.open(BytesIO(p.screenshot(clip=box))).convert("RGB")

def sample(label,x,y,measure=False):
    p.mouse.move(x,y,steps=4)
    p.wait_for_timeout(350)
    clip=dict(x=max(x-180,0),y=max(y-165,0),width=360,height=330)
    lit=shoot(clip)
    lit.save(out/f"{label}-{stage}.png")
    state=p.locator(".nova-cursor").evaluate("""e=>[e.dataset.tone,e.dataset.visible,getComputedStyle(e).backgroundImage]""")
    result=dict(point=[x,y],tone=state[0],owner=state[1],gradient=state[2])
    if measure:
        hidden=p.add_style_tag(content=".nova-cursor,.nova-spotlight::after {visibility:hidden!important}")
        plain=shoot(clip)
        delta=ImageChops.difference(lit,plain)
        hidden.evaluate("e=>e.remove()")
        # A horizontal ray through the pointer, using the maximum RGB difference.
        u,v=x-clip["x"],y-clip["y"]
        ray=[max(delta.getpixel((u+i,v))) for i in range(165)]
        result.update(center=lit.getpixel((u,v)),base=plain.getpixel((u,v)),
                      radius2=max((i for i,n in enumerate(ray) if n>=2),default=0),
                      radius6=max((i for i,n in enumerate(ray) if n>=6),default=0),
                      profile=ray[::5])
    stats[label]=result
    print(label,x,y,state[:2],result.get("radius2"),flush=True)

def center(selector):
    loc=p.locator(selector).first
    loc.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})")
    p.wait_for_timeout(450)
    b=loc.bounding_box()
    return round(b["x"]+b["width"]/2),round(b["y"]+b["height"]/2)

with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome")
    p=b.new_page(viewport={"width":1440,"height":900})
    p.add_init_script("localStorage.setItem('nova.motion','minimal')")
    open_page("")
    card=p.locator(".nova-spotlight").first
    card.wait_for()
    r=card.bounding_box()
    cx,cy=round(r["x"]+r["width"]/2),round(r["y"]+r["height"]/2)
    sample("coverage",cx,cy,True)
    sample("header",512,35,True)
    sample("white",750,40,True)
    sample("lavender",272,366,True)
    sample("sidebar",85,670,True)
    sample("hero",640,215)
    points=[(98,190),(277,75),(480,40),(555,190),(cx,cy),(275,cy),(130,cy)]
    for (x,y),(a,c) in zip(points,points[1:]):
        for i in range(10):
            p.mouse.move(x+(a-x)*i/10,y+(c-y)*i/10)
            p.wait_for_timeout(45)
            frames.append(shoot(dict(x=0,y=0,width=800,height=640)))
    frames[0].save(out/f"movement-{stage}.webp",save_all=True,append_images=frames[1:],duration=100,loop=0,quality=90)
    open_page("risk")
    sample("chart",*center(".risk-chart-enter"))
    open_page("reports")
    sample("button",*center("button.nova-button.bg-primary"))
    for i in range(2):
        p.locator('input[type=checkbox]:enabled').filter(visible=True).nth(i).check()
    sample("table",*center("table"))
    open_page("intelligence")
    p.get_by_role("button",name="View Article").first.click()
    sample("modal",*center(".nova-reader"))
    (out/f"{stage}.json").write_text(json.dumps(stats,indent=2))
    b.close()
