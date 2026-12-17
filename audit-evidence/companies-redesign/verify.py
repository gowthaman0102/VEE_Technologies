"""Real Chrome geometry, playback, reduced motion and local frame timing."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(__file__).parent
rows = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width":1440,"height":900})
    page.add_init_script("""localStorage.setItem('nova.motion','minimal');
      window.entered = false;
      document.addEventListener('animationstart',e=>{
        if (e.target.matches('.cosmic-hero-visual-companies') && e.animationName==='nova-in') window.entered=true;
      })""")
    page.goto("http://127.0.0.1:3000/companies",wait_until="domcontentloaded")
    page.wait_for_function("window.entered && !localStorage.getItem('nova.motion')")
    hero = page.locator(".cosmic-page-hero")
    art = hero.locator(".hero-art")
    page.wait_for_function("document.querySelector('.company-network')?.dataset.play==='true'")
    assert hero.locator("img").first.evaluate("e=>e.currentSrc.endsWith('/companies-network.webp') && e.naturalWidth===2172")
    page.add_style_tag(content=".cosmic-page-hero-description,.cosmic-page-hero-controls{visibility:hidden!important}")
    for width in (360,390,768,1024,1440,1920):
        page.set_viewport_size({"width":width,"height":900})
        page.wait_for_timeout(650)
        box = hero.bounding_box()
        assert box["height"]==(280 if width<768 else 236)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.screenshot(clip=box,path=out/f"hero-{width}.png")
        row = hero.evaluate("""async h=>{
          const a=h.querySelector('.hero-art'), b=h.getBoundingClientRect();
          const fg=[...h.querySelectorAll('.cosmic-page-hero-copy *')];
          const pos=()=>fg.map(el=>{let r=el.getBoundingClientRect();return [r.x,r.y,r.width,r.height]}).flat().join();
          const start=pos(), anims=a.getAnimations({subtree:true});
          const playing=anims.map(anim=>[anim.animationName,anim.currentTime]);
          await new Promise(r=>setTimeout(r,450));
          const bounds=a.getBoundingClientRect();
          return {width:innerWidth, stable:pos()===start, covers:bounds.left<=b.left+1 &&
            bounds.right>=b.right-1 && bounds.height>=b.height-2,
            active:[...new Set(playing.filter(([,t],i)=>anims[i].currentTime>t).map(([name])=>name))]}
        }""")
        print(row,flush=True)
        assert row["stable"] and row["covers"]
        assert set(row["active"])=={"signal-travel","company-travel","company-float","company-glint","company-depth","company-light"}
        for _ in range(2):
            page.mouse.click(box["x"]+box["width"]*.85,box["y"]+100)
            zoom=hero.evaluate("""async h=>{
              const art=h.querySelector('.hero-art'), copy=h.querySelector('.cosmic-page-hero-copy');
              const before=copy.getBoundingClientRect();
              const anim=art.getAnimations().find(a=>a.effect.getKeyframes().some(k=>k.scale==='1.065'));
              if(!anim) return false;
              let max=1;
              while(anim.playState==='running'){
                const p=copy.getBoundingClientRect();
                if(before.x!==p.x || before.y!==p.y) return false;
                max=Math.max(max,parseFloat(getComputedStyle(art).scale)||1);
                await new Promise(requestAnimationFrame);
              }
              return max>1 && max<=1.066 && getComputedStyle(art).scale==='none';
            }""")
            assert zoom
        page.mouse.move(0,0)
        rows.append(row)
    page.mouse.wheel(0,1150)
    page.wait_for_function("document.querySelector('.company-network').dataset.play==='false'")
    assert art.evaluate("e=>e.getAnimations({subtree:true}).every(a=>a.playState==='paused')")
    page.evaluate("scrollTo({top:0,behavior:'instant'})")
    page.wait_for_function("document.querySelector('.company-network').dataset.play==='true'")
    page.emulate_media(reduced_motion="reduce")
    page.wait_for_timeout(300)
    hero.click(position=dict(x=100,y=100))
    assert art.evaluate("e=>e.getAnimations({subtree:true}).length===0")
    page.emulate_media(reduced_motion="no-preference")
    page.wait_for_timeout(450)
    timings=art.evaluate("""async e=>{
      const animations=e.getAnimations({subtree:true}), results=[];
      for (const active of [true,false,false,true]) {
        animations.forEach(a=>active?a.play():a.pause());
        let last=performance.now();const times=[];
        for(let i=0;i<100;i++) {
          await new Promise(requestAnimationFrame);
          const now=performance.now();if(i>9) times.push(now-last);last=now;
        }
        times.sort((a,b)=>a-b);
        results.push({active,medianMs:+times[45].toFixed(2),p95Ms:+times[85].toFixed(2)});
      }
      return results
    }""")
    print(timings,flush=True)
    (out/"playback.json").write_text(json.dumps(dict(viewports=rows,timings=timings),indent=2))
    browser.close()
