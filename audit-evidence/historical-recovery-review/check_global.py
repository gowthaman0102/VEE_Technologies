"""Chrome frame sampling. Only aggregate pixel differences leave the private capture directory."""

import json, os, tempfile
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

base = os.getenv("AUDIT_BASE_URL", "http://127.0.0.1:3000")
out = Path(tempfile.mkdtemp(prefix="nova-global-"))
print(out, flush=True)
rows = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
    p = browser.new_page(viewport=dict(width=1440, height=900))
    p.add_init_script("localStorage.setItem('nova.motion','minimal')")
    for slug in [
        "",
        "analytics",
        "risk",
        "intelligence",
        "reports",
        "search",
        "companies",
        "watchlist",
    ]:
        p.goto(base + "/" + slug, wait_until="domcontentloaded", timeout=90000)
        p.wait_for_function(
            "!localStorage.getItem('nova.motion') && document.documentElement.dataset.motion==='immersive'"
        )
        p.wait_for_timeout(1200)
        layer = p.locator(".nova-cursor")
        frames = []

        def sample(x, y, name):
            p.mouse.move(x, y, steps=6)
            p.wait_for_timeout(280)
            assert layer.evaluate(
                """(e,[x,y])=>{let r=e.getBoundingClientRect(),s=getComputedStyle(e);
              return r.width===310 && r.height===310 && s.backgroundImage.includes('155px') && s.pointerEvents==='none' && +s.opacity>=.5 && Math.abs(r.x+155-x)<1 &&
                Math.abs(r.y+155-y)<1 && document.elementFromPoint(x,y)!==e}""",
                [x, y],
            ), (slug, name)
            clip = dict(x=x - 19, y=y - 19, width=38, height=38)

            def capture():
                return Image.open(BytesIO(p.screenshot(clip=clip))).convert("RGB")

            lit = capture()
            hidden = p.add_style_tag(content=".nova-cursor,.nova-spotlight::after{visibility:hidden!important}")
            plain = capture()
            hidden.evaluate("e=>e.remove()")
            pixels = sum(max(rgb) > 5 for rgb in ImageChops.difference(lit, plain).get_flattened_data())
            assert pixels > 550, (slug, name, pixels)
            rows.append(dict(page=slug or "overview", area=name, pixels=pixels))
            frames.append(Image.open(BytesIO(p.screenshot())).resize((720, 450)))

        for point in [
            (85, 380, "rail"),
            (512, 35, "header"),
            (302, 170, "hero"),
            (273, 365, "gutter"),
            (840, 480, "body"),
        ]:
            sample(*point)
        p.mouse.wheel(0, 650)
        p.wait_for_timeout(550)
        assert layer.evaluate(
            "e=>Math.abs(e.getBoundingClientRect().y+155-480)<1 && !!e.dataset.visible"
        )
        sample(630, 550, "scrolled")
        if slug == "":
            button = p.locator('[aria-controls="monitoring-details"]:visible').first
            button.click()
            panel = p.locator("#monitoring-details:visible").first
            rect = panel.bounding_box()
            sample(round(rect["x"] + 80), round(rect["y"] + 60), "progress")
            p.keyboard.press("Escape")
            assert not panel.is_visible()
            p.emulate_media(reduced_motion="reduce")
            p.mouse.move(50, 400)
            assert not layer.is_visible()
            p.emulate_media(reduced_motion="no-preference")
        p.evaluate("window.dispatchEvent(new Event('blur'))")
        assert layer.get_attribute("data-visible") is None
        frames[0].save(
            out / ((slug or "overview") + ".gif"),
            save_all=True,
            append_images=frames[1:],
            duration=440,
            loop=0,
        )
        print(slug or "overview", "PASS", flush=True)
    browser.close()
Path(os.getenv("GLOBAL_RESULT", Path(__file__).with_name("global.json"))).write_text(json.dumps(rows, indent=2))
