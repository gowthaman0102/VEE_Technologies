"""Inspect foreground contrast locally. No customer screenshots enter evidence."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome")
    p=b.new_page(viewport=dict(width=1440,height=900))
    p.add_init_script("localStorage.setItem('nova.motion','minimal')")
    p.goto("http://127.0.0.1:3000/",wait_until="domcontentloaded")
    p.wait_for_function("!localStorage.getItem('nova.motion')")
    p.locator(".nova-spotlight").first.wait_for()
    p.wait_for_timeout(1200)
    for label,selector,dx in [("label",".nova-spotlight p",60),("number",".nova-spotlight .metric-digit",18),
                              ("selected",".nova-nav[aria-current]",77),("nav",".nova-nav:not([aria-current])",78)]:
        r=p.locator(selector).first.bounding_box()
        x,y=r["x"]+dx,r["y"]+r["height"]/2
        p.mouse.move(x,y)
        p.wait_for_timeout(350)
        p.screenshot(clip=dict(x=max(0,x-85),y=y-45,width=190,height=90),path=Path(os.environ["TEMP"])/("nova-r-"+label+".png"))
    b.close()
