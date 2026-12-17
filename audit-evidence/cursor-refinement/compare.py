"""Use the live shared token to compare alternative sizes at identical points."""
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(__file__).parent
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    page = browser.new_page(viewport=dict(width=1440,height=900))
    page.add_init_script("localStorage.setItem('nova.motion','minimal')")
    page.goto("http://127.0.0.1:3000/",wait_until="domcontentloaded")
    page.wait_for_function("!localStorage.getItem('nova.motion')")
    page.locator(".nova-spotlight").first.wait_for()
    page.wait_for_timeout(1400)
    page.add_style_tag(content="body *{-webkit-text-fill-color:transparent!important}body svg{opacity:0!important}")
    for r in [35,45,50]:
        page.evaluate("r=>document.documentElement.style.setProperty('--nova-radius',r+'px')",r)
        for name,x,y in [("light",512,35),("dark",125,680),("kpi",394,497)]:
            page.mouse.move(x,y)
            page.wait_for_timeout(300)
            page.screenshot(clip=dict(x=x-125,y=max(0,y-85),width=250,height=170),
                            path=out/f"{name}-{r}.png")
    browser.close()
