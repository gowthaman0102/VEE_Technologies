"""Run axe on the local application. Save counts and selectors without article text."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(__file__).parent
rows = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
    for width in [1440,360]:
        page = browser.new_page(viewport={"width":width,"height":900},has_touch=width==360)
        page.route("**/live/refresh",lambda route:route.abort())
        for route in ["/","/intelligence","/analytics","/companies","/risk","/search","/reports","/watchlist"]:
            page.goto("http://127.0.0.1:3000"+route,wait_until="domcontentloaded",timeout=90000)
            page.wait_for_function("document.documentElement.dataset.motion !== undefined")
            page.wait_for_timeout(900)
            page.add_script_tag(path=os.environ["AXE_PATH"])
            row=page.evaluate("""async () => {
              const result=await axe.run({exclude:[['nextjs-portal']]},{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}});
              return {version:axe.version,passes:result.passes.length,manual:result.incomplete.length,
                issues:result.violations.map(v=>({id:v.id,impact:v.impact,count:v.nodes.length,
                  examples:v.nodes.slice(0,4).map(n=>n.html.split('>')[0].match(/class="([^"]*)"/)?.[1]?.slice(0,125) || n.html.split(' ')[0].slice(0,20))}))}
            }""")
            page.keyboard.press("Tab")
            row["keyboardFocus"]=page.evaluate("""()=>{
              const node=document.activeElement, s=getComputedStyle(node);
              return {element:node.tagName,focusVisible:node.matches(':focus-visible'),
                indicator:s.outlineStyle!=='none'||s.boxShadow!=='none'}
            }""")
            if width==1440:
                page.set_viewport_size({"width":720,"height":450})
                page.wait_for_timeout(250)
                row["doubleZoomEquivalentOverflow"]=page.evaluate("document.documentElement.scrollWidth-innerWidth")
                page.set_viewport_size({"width":1440,"height":900})
            page.add_style_tag(content="html {font-size:200%!important}")
            row["scaledOverflow"]=page.evaluate("document.documentElement.scrollWidth-innerWidth")
            rows.append(dict(width=width,route=route,**row))
            (out/os.getenv("AXE_RESULT","axe-results.json")).write_text(json.dumps(rows,indent=2))
        page.close()
    browser.close()
