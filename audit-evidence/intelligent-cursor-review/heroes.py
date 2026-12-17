import sys,json,time
from pathlib import Path
from io import BytesIO
from PIL import Image
from playwright.sync_api import sync_playwright

stage=sys.argv[1]
out=Path(__file__).parent
rows={}
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome")
    p=browser.new_page(viewport=dict(width=1440,height=900))
    p.add_init_script("localStorage.setItem('nova.motion','minimal')")
    for slug in ["","companies","analytics","risk","intelligence","reports","search","watchlist"]:
        name=slug or "overview"
        p.mouse.move(1,1)
        p.goto("http://127.0.0.1:3000/"+slug,wait_until="domcontentloaded")
        p.wait_for_function("!localStorage.getItem('nova.motion')")
        hero=p.locator(".page-hero-frame").first
        hero.wait_for()
        p.add_style_tag(content=""".cosmic-page-hero-description,.cosmic-page-hero-controls,
          .page-hero-frame .max-w-2xl > :not(h1), .page-hero-frame .shrink-0,
          .cosmic-page-hero h1{visibility:hidden!important}""")
        p.wait_for_timeout(1050)
        box=hero.bounding_box()
        art=hero.locator(".hero-art")
        def state():
            return hero.evaluate("""h=>{
              const a=h.querySelector('.hero-art'), i=h.querySelector('img.cosmic-hero-image')||a,
              c=h.querySelector('h1').getBoundingClientRect(), f=h.getBoundingClientRect();
              return [getComputedStyle(a).scale,getComputedStyle(i).scale,getComputedStyle(a).transformOrigin,c.x,c.y,f.height]
            }""")
        frames=[]
        def take():
            if stage=="after" or slug in ["","companies","analytics"]:
                im=Image.open(BytesIO(p.screenshot(clip=box)))
                frames.append(im.resize((780,round(im.height*780/im.width))))
        values=[state()]
        take()
        x,y,w=box["x"],box["y"]+100,box["width"]
        for j in range(8):
            p.mouse.move(x+w*.25,y)
            take()
            p.wait_for_timeout(70)
        values.append(state())
        for j in range(10):
            p.mouse.move(x+w*(.25+.06*j),y+4*j)
            take()
        p.wait_for_timeout(240)
        values.append(state())
        p.mouse.click(x+w*.8,y)
        values.append(state())
        for j in range(6):
            take()
            p.wait_for_timeout(60)
        p.mouse.move(1,1)
        for j in range(8):
            take()
            p.wait_for_timeout(80)
        values.append(state())
        if frames:
            frames[0].save(out/f"{name}-{stage}.webp",save_all=True,append_images=frames[1:],duration=125,loop=0,quality=84)
        print(name,values,flush=True)
        if stage=="after":
            assert values[0][0]==values[-1][0]=="none",values
            assert values[1][0]==values[2][0]=="1.06" and values[1][2]!=values[2][2],values
            assert len({tuple(v[3:]) for v in values})==1,values
            assert 1.06<float(values[3][0])<=1.08,values
            p.mouse.move(x+w*.72,y)
            p.wait_for_timeout(560)
            p.mouse.click(x+w*.72,y)
            p.mouse.click(x+w*.72,y)
            p.wait_for_timeout(620)
            assert state()[0]=="1.06",state()
            p.mouse.move(1,1)
            p.wait_for_timeout(700)
            assert state()[0]=="none"
            p.emulate_media(reduced_motion="reduce")
            p.mouse.click(x+w*.7,y)
            p.wait_for_timeout(100)
            assert state()[0]=="none"
            p.emulate_media(reduced_motion="no-preference")
        rows[name]=values
        (out/f"{stage}.json").write_text(json.dumps(rows,indent=2))
    browser.close()
