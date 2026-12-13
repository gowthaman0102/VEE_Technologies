import sys
from io import BytesIO
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

stage = sys.argv[1]
folder = Path(__file__).parent

def save(name, frames, duration):
    frames[0].save(folder / f'{name}-{stage}.webp', save_all=True,
                   append_images=frames[1:], duration=duration, loop=0, quality=81)

def capture(box, width):
    im = Image.open(BytesIO(page.screenshot(clip=box)))
    return im.resize((width,round(im.height*width/im.width)))

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome')
    page = browser.new_page(viewport=dict(width=1440,height=900))
    page.add_init_script("localStorage.setItem('nova.motion','minimal')")
    for route in ('companies',''):
        page.goto('http://127.0.0.1:3000/'+route, wait_until='domcontentloaded')
        page.wait_for_function("!localStorage.getItem('nova.motion')")
        hero = page.locator('.page-hero-frame').first
        hero.wait_for()
        page.wait_for_timeout(1200)
        if route:
            page.add_style_tag(content='.cosmic-page-hero-description,.cosmic-page-hero-controls{visibility:hidden!important}')
            print(page.locator('.cosmic-hero-image').first.evaluate('e=>[e.currentSrc,e.naturalWidth,getComputedStyle(e).objectPosition]'),flush=True)
            box = hero.bounding_box()
            page.screenshot(clip=box,path=folder/f'companies-{stage}.png')
            frames=[]
            for i in range(44):
                if i==18:
                    page.mouse.click(box['x']+box['width']*.72,box['y']+112)
                    page.mouse.move(2,2)
                frames.append(capture(box,840))
                page.wait_for_timeout(85)
            save('network',frames,150)
        else:
            card=page.locator('.nova-spotlight').first
            card.wait_for()
            page.add_style_tag(content='''
              body * {visibility:hidden!important;color:transparent!important}
              body .nova-sidebar,body header,body .nova-spotlight,body .nova-cursor,
              body .page-hero-frame,body .hero-bg-anim,body .page-hero-split {visibility:visible!important}
            ''')
            r=card.bounding_box()
            y=r['y']+60
            clip=dict(x=0,y=0,width=1220,height=int(y+110))
            points=[(100,265),(285,90),(600,42),(690,200),(r['x']+88,y),(283,y),(710,y)]
            frames=[]
            for j,((x,v),(u,w)) in enumerate(zip(points,points[1:])):
                page.mouse.move(x,v)
                page.wait_for_timeout(320)
                print(j,page.locator('.nova-cursor').evaluate('e=>[e.dataset.visible,e.dataset.tone,getComputedStyle(e).backgroundImage,getComputedStyle(e).opacity]'),flush=True)
                if j in (0,2,4,5):
                    page.screenshot(clip=clip,path=folder/f'pointer-{j}-{stage}.png')
                for i in range(8):
                    page.mouse.move(x+(u-x)*i/8,v+(w-v)*i/8)
                    page.wait_for_timeout(35)
                    frames.append(capture(clip,810))
            save('cursor',frames,100)
    browser.close()
