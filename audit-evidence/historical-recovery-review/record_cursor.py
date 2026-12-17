"""Record Chrome movement after suppressing all client content before capture."""
from pathlib import Path
from io import BytesIO
from PIL import Image
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome")
    p=b.new_page(viewport={"width":1440,"height":900})
    p.goto("http://127.0.0.1:3000/",wait_until="domcontentloaded")
    p.locator(".nova-spotlight").first.wait_for()
    p.wait_for_timeout(1000)
    # Only empty structural backgrounds and the shipped light layers are visible.
    p.add_style_tag(content="""
      body * {visibility:hidden!important;color:transparent!important}
      body .nova-sidebar, body header, body .nova-spotlight, body .nova-cursor {visibility:visible!important}
    """)
    assert p.evaluate("getComputedStyle(document.querySelector('.nova-cursor')).pointerEvents==='none'")
    r=p.locator(".nova-spotlight").first.bounding_box()
    frames=[]
    points=[(90,270),(350,45),(680,135),(275,r['y']+60),(r['x']+60,r['y']+60),(760,r['y']+60)]
    for (x,y),(u,v) in zip(points,points[1:]):
        for t in (.2,.4,.6,.8,1):
            p.mouse.move(x+(u-x)*t,y+(v-y)*t)
            p.wait_for_timeout(55)
            frames.append(Image.open(BytesIO(p.screenshot(clip=dict(x=0,y=0,width=1200,height=650)))).resize((600,325)))
    frames[0].save(Path(__file__).with_name("cursor.gif"),save_all=True,append_images=frames[1:],duration=100,loop=0)
    b.close()
