"""Inspect the served chunks and capture repeated Overview clicks in Chrome."""
from io import BytesIO
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    page = browser.new_page(viewport=dict(width=1440, height=900))
    page.add_init_script("localStorage.setItem('nova.motion','minimal')")
    for slug in ["companies", ""]:
        page.goto("http://127.0.0.1:3000/"+slug, wait_until="domcontentloaded")
        page.wait_for_function("!localStorage.getItem('nova.motion')")
        page.wait_for_timeout(1500)
        if slug:
            chunks = page.evaluate("""async () => {
              const urls = performance.getEntriesByType('resource').map(r=>r.name)
                .filter(u=>u.startsWith(location.origin+'/_next/static/') && /[.](js|css)($|[?])/.test(u));
              const found = {};
              for(const u of new Set(urls)){
                const code=await (await fetch(u)).text();
                for(const key of ['companies-earth-v2.webp','earth-network','--nova-core','polygon(evenodd','earth-breathe']){
                  if(code.includes(key))found[key]=new URL(u).pathname.split('/').pop();
                }
              }
              return found;
            }""")
            print(chunks,flush=True)
            assert len(chunks)==5
            page.mouse.wheel(0,1200)
            page.wait_for_function("document.querySelector('.earth-network').dataset.play==='false'")
            assert page.locator('.earth-pulse').first.evaluate("e=>getComputedStyle(e).animationPlayState==='paused'")
            continue
        hero = page.locator(".page-hero-frame").first
        page.add_style_tag(content="""
          .page-hero-frame .max-w-2xl > :not(h1),
          .page-hero-frame .shrink-0 {visibility:hidden!important}
        """)
        rect = hero.bounding_box()
        def positions():
            return hero.evaluate("""e=>[...e.querySelectorAll('h1,h3,.nova-status,.shrink-0,.max-w-2xl')]
              .map(n=>{const r=n.getBoundingClientRect();return [r.left,r.top]})""")
        before = positions()
        frames=[]
        for index in range(25):
            if index in (4,15):
                page.mouse.click(rect['x']+rect['width']*.76,rect['y']+120)
                page.mouse.move(1,1)
            frames.append(Image.open(BytesIO(page.screenshot(clip=rect))).resize((840,177)))
            assert positions()==before
            page.wait_for_timeout(40)
        frames[0].save(Path(__file__).with_name("overview.webp"),save_all=True,append_images=frames[1:],duration=110,loop=0,quality=86)
    browser.close()
