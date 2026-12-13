"""Capture only the decorative banner, hiding tenant-specific copy before sampling."""
import sys
from io import BytesIO
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

out = Path(__file__).parent
stage = sys.argv[1]
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    page = browser.new_page(viewport=dict(width=1440, height=900))
    page.add_init_script("localStorage.setItem('nova.motion','minimal')")
    for route in (["companies"] if stage == "before" else ["companies","analytics","search","watchlist"]):
        page.goto("http://127.0.0.1:3000/"+route, wait_until="domcontentloaded")
        page.wait_for_function("!localStorage.getItem('nova.motion')")
        hero = page.locator(".cosmic-page-hero").first
        hero.wait_for()
        page.add_style_tag(content="""
          .cosmic-page-hero-description,.cosmic-page-hero-controls {visibility:hidden!important}
        """ + (".cosmic-page-hero h1 {visibility:hidden!important}" if route!="companies" else ""))
        page.wait_for_timeout(1200)
        img = hero.locator(".cosmic-hero-image")
        print(route, img.evaluate("e=>[e.currentSrc,e.naturalWidth]"), flush=True)
        box = hero.bounding_box()
        name = stage if route=="companies" else route
        page.screenshot(clip=box, path=out/(name+".png"))
        if route!="companies":
            continue
        frames=[]
        for i in range(65):
            if i==34:
                page.mouse.click(box["x"]+.8*box["width"],box["y"]+80)
                page.mouse.move(0,0)
            frame=Image.open(BytesIO(page.screenshot(clip=box)))
            frames.append(frame.resize((900,round(900*frame.height/frame.width))))
            page.wait_for_timeout(68)
        frames[0].save(out/(stage+".webp"),save_all=True,append_images=frames[1:],loop=0,duration=125,quality=88)
    browser.close()
