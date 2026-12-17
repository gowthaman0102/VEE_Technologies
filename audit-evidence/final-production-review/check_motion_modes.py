"""Local Chrome checks for motion preferences, focus and rail controls."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

base = os.environ.get("AUDIT_BASE_URL", "http://localhost:3000")
output = Path(os.environ.get("MOTION_RESULT",Path(__file__).with_name("motion-modes.json")))
records = []
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
    for width in (1440,360):
        page = browser.new_page(viewport={"width":width,"height":900}, has_touch=width==360)
        page.add_init_script("localStorage.setItem('nova.motion','balanced')")
        page.route("**/live/refresh",lambda route:route.abort())
        for route in ("/","/intelligence","/analytics","/companies","/risk","/search","/reports","/watchlist"):
            page.goto(base+route,wait_until="domcontentloaded",timeout=60000)
            page.wait_for_function("document.documentElement.dataset.motion === 'immersive' && !localStorage.getItem('nova.motion')")
            hero = page.locator(".signal-trace").first
            hero.wait_for(state="attached")
            record = {"route":route,"width":width}
            if route == "/":
                if width == 1440:
                    button = page.get_by_role("button",name="Collapse navigation")
                    button.focus()
                    page.keyboard.press("Enter")
                    expect(page.get_by_role("button",name="Expand navigation")).to_be_visible()
                    page.keyboard.press("Enter")
                    expect(button).to_be_visible()
                    record["railKeyboard"] = True
                else:
                    opener=page.get_by_label("Open navigation")
                    opener.focus()
                    page.keyboard.press("Enter")
                    expect(page.get_by_label("Close navigation")).to_be_focused()
                    page.keyboard.press("Escape")
                    expect(opener).to_be_focused()
                    record["drawerFocusRestored"] = True
            for mode in ["immersive","reduce"]:
                if mode == "reduce":
                    page.emulate_media(reduced_motion="reduce")
                else:
                    expect(page.get_by_label("Motion",exact=True)).to_have_count(0)
                    expect(page.locator("html")).to_have_attribute("data-motion",mode)
                page.wait_for_timeout(150)
                stats=hero.evaluate("""async node=>{
                  const style=getComputedStyle(node), before=style.strokeDashoffset;
                  const times=[]; let previous=performance.now();
                  for(let i=0;i<12;i++) {
                    await new Promise(resolve=>requestAnimationFrame(resolve));
                    const now=performance.now();times.push(now-previous);previous=now;
                  }
                  return {changed:before!==style.strokeDashoffset,animation:style.animationName,
                          frameMedianMs:Math.round(times.sort((a,b)=>a-b)[6]*10)/10};
                }""")
                record[mode]=stats
            page.emulate_media(reduced_motion="no-preference")
            records.append(record)
            output.write_text(json.dumps(records,indent=2))
        page.close()
    browser.close()
