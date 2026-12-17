"""Check real pointer feedback. Keep customer screenshots in private temp storage."""

import json
import os
import tempfile
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

out = Path(tempfile.mkdtemp(prefix="nova-kpi-"))
print(out, flush=True)
rows = []
base = os.environ.get("AUDIT_BASE_URL", "http://127.0.0.1:3000")
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
    for width in (1440, 1920, 390):
        page = browser.new_page(viewport={"width": width, "height": 990}, has_touch=width == 390)
        page.add_init_script("localStorage.setItem('nova.motion','minimal')")
        for route in (
            ["/"]
            if width == 390
            else ["/", "/analytics", "/intelligence", "/risk", "/companies", "/watchlist"]
        ):
            page.goto(base + route, wait_until="domcontentloaded")
            page.wait_for_function(
                "!localStorage.getItem('nova.motion') && document.documentElement.dataset.motion==='immersive'"
            )
            cards = page.locator(".nova-spotlight:visible")
            if route != "/risk":
                cards.first.wait_for(timeout=30000)
            # Let the initial live snapshot and entrance transitions settle before measuring.
            page.wait_for_timeout(4500 if route == "/intelligence" else 4000)
            assert not page.get_by_label("Motion", exact=True).count()
            if route == "/":
                assert cards.count() >= 5
            count = cards.count()
            print(width, route, count, flush=True)
            if width == 390:
                cards.first.scroll_into_view_if_needed()
                assert not page.evaluate("matchMedia('(pointer:fine)').matches")
                assert cards.first.evaluate("c=>getComputedStyle(c,'::after').content") == "none"
                cards.first.tap()
                assert not cards.first.evaluate("c=>c.hasAttribute('data-lit')")
                continue
            for i in range(count):
                card = cards.nth(i)
                page.mouse.move(1, 1)
                card.evaluate("c=>c.scrollIntoView({block:'center',behavior:'instant'})")
                page.wait_for_timeout(350)
                box = card.bounding_box()

                def snap():
                    return Image.open(BytesIO(page.screenshot(clip=box))).convert("RGB")

                before = snap()
                card.evaluate(
                    """c=>{window.changes=0;window.watch=new MutationObserver(e=>window.changes+=e.length);
                    watch.observe(c,{childList:true,subtree:true,characterData:true})}"""
                )
                frames = [before]
                origins = []
                for t in [0.12, 0.5, 0.88]:
                    x = box["x"] + box["width"] * t
                    y = max(145, min(page.viewport_size["height"] - 40, box["y"] + box["height"] * t))
                    page.mouse.move(x, y, steps=5)
                    card.evaluate("""c=>new Promise((resolve,reject)=>{
                      const started=performance.now();
                      function ready(){
                        if (getComputedStyle(c,'::after').opacity==='1' && getComputedStyle(c).translate==='0px -3px') return resolve(true);
                        if (performance.now()-started>4000) return reject(Error('card did not light'));
                        requestAnimationFrame(ready)
                      } ready()
                    })""")
                    page.wait_for_timeout(150)
                    state = card.evaluate(
                        """(c,[x,y])=>{
                        const p=getComputedStyle(c,'::after'), s=getComputedStyle(c);
                        return [p.opacity,p.pointerEvents,s.translate,s.boxShadow.includes('inset'),
                            c.contains(document.elementFromPoint(x,y)),p.backgroundImage,window.changes,
                            parseFloat(s.getPropertyValue('--pointer-x'))]
                    }""",
                        [x, y],
                    )
                    assert state[:5] == ["1", "none", "0px -3px", True, True], (width, route, i, state)
                    assert abs(state[-1] - box["width"] * t) < 3 and not state[-2], state
                    origins.append(state[5])
                    frames.append(snap())
                assert len(set(origins)) == 3
                diff = ImageChops.difference(frames[1], frames[-1])
                pixels = sum(max(pixel) > 12 for pixel in diff.get_flattened_data())
                assert pixels > 500, pixels
                page.mouse.move(1, 1)
                page.wait_for_timeout(350)
                assert card.evaluate("c=>getComputedStyle(c,'::after').opacity") == "0"
                assert all(abs(v - card.bounding_box()[k]) < 1 for k, v in box.items()), (route, i, box, card.bounding_box())
                card.evaluate("()=>watch.disconnect()")
                frames.append(snap())
                if route == "/":
                    frames[2].save(out / f"{width}-{i}.png")
                    frames[0].save(
                        out / f"{width}-{i}.gif",
                        save_all=True,
                        append_images=frames[1:],
                        duration=420,
                        loop=0,
                    )
                rows.append(dict(width=width, route=route, index=i, changed=pixels))
            if route == "/":
                page.emulate_media(reduced_motion="reduce")
                cards.first.hover()
                assert cards.first.evaluate("c=>getComputedStyle(c,'::after').content") == "none"
                assert cards.first.evaluate("c=>getComputedStyle(c).translate") == "none"
                page.emulate_media(reduced_motion="no-preference")
        page.close()
    browser.close()
Path(os.getenv("SPOTLIGHT_RESULT", Path(__file__).with_name("spotlight.json"))).write_text(json.dumps(rows, indent=2))
print("PASS", len(rows))
