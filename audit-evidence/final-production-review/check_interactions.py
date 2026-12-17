"""Chrome probes. Synthetic write responses stay inside Playwright."""
import json
import os
import re
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out = Path(__file__).parent / os.getenv("TRACE","interaction-trace.json")
rows = {}
base = "http://127.0.0.1:3000"
init = """
window.events = new Set();
window.shifts = 0; window.sources=[];
new PerformanceObserver(list=>{for(const entry of list.getEntries())
 if(!entry.hadRecentInput) {
  shifts+=entry.value;
  if(entry.value>.01)sources.push({score:+entry.value.toFixed(4),ms:Math.round(entry.startTime),
    nodes:entry.sources.map(s=>[s.node?.nodeName,s.node?.classList?.[0],Math.round(s.currentRect.y-s.previousRect.y)])});
 }}).observe({type:'layout-shift',buffered:true});
for(const type of ['animationstart','transitionstart']) document.addEventListener(type,e=>{
 const cls = [...e.target.classList].filter(c=>/^(nova-|metric-|intel-|location-|volume-|cosmic-|category-|threshold-|timeline-|company-|analytics-|lucide-)/.test(c));
 if(e.target.dataset.reportFormat)cls.push(e.target.dataset.reportFormat);
 if(e.target.closest('details')) cls.push('details');
 if(e.target.closest('[data-sonner-toast]'))cls.push('toast');
 if(e.target.title?.startsWith?.('Positive:'))cls.push('positive');
 if(cls.length)events.add(cls.join('.')+' '+(e.animationName||e.propertyName));
},true)
"""


def probe(page, width, mode, slug):
    key=f"{width}/{mode}/{slug}"
    summary={}
    page.set_default_timeout(15000)
    page.add_init_script(init+f"localStorage.setItem('nova.motion','{mode if mode!='reduce' else 'immersive'}')")
    def intercept(route):
        req=route.request
        if '/live/refresh' in req.url:
            return route.abort()
        if req.method in ('GET','HEAD','OPTIONS'):
            return route.continue_()
        return route.fulfill(status=503,json={"detail":"fixture"})
    page.route("**/*",intercept)
    loc=lambda css:page.locator(css).first
    btn=lambda name:page.get_by_role("button",name=name,exact=True).first
    def act(node):
        if width==360:
            node.tap()
        else:
            node.press("Enter")
    def css(node,prop,pseudo=None):
        return node.evaluate("(e,p)=>getComputedStyle(e,p[1])[p[0]]",[prop,pseudo])
    def trapped():
        for keypress in ["Shift+Tab","Tab"]:
            page.keyboard.press(keypress)
            assert page.evaluate("!!document.activeElement.closest('[role=dialog]')")
        summary["focusTrapped"]=True
    try:
        if slug=="watchlist":
            page.route("**/article-settings/categories?*",lambda r:r.fulfill(json={"items":[
                dict(id=i+1,name=f"Item {i}",priority="high",is_active=True) for i in range(7)]}))
        if slug=="analytics":
            def seed(route):
                data=route.fetch().json()
                data["business_impact"]={"financial":8,"legal":2}
                data["sentiment"].update(positive=7,neutral=2,negative=1)
                route.fulfill(json=data)
            page.route("**/analytics/overview?*",seed)
        page.goto(base+"/"+slug,wait_until="domcontentloaded",timeout=60000)
        page.wait_for_function("document.documentElement.dataset.motion === 'immersive' && !localStorage.getItem('nova.motion')")
        # Chrome can remember a top-left Next dev badge over the drawer trigger.
        # Hide only the development badge, leaving error overlays and app UI intact.
        page.locator("nextjs-portal #devtools-indicator").evaluate_all(
            "nodes=>nodes.forEach(node=>node.style.display='none')"
        )
        page.wait_for_timeout(350)
        if width==1440 and slug=="intelligence":
            nav=loc(".nova-nav")
            nav.hover()
            page.wait_for_timeout(220)
            summary["icon"]=css(nav.locator("svg").first,"scale")
            hero=loc(".cosmic-page-hero")
            hero.hover()
            page.wait_for_timeout(250)
            summary["zoom"]=css(loc(".cosmic-hero-image"),"scale")
        if slug=="":
            if width==1440:
                act(btn("Collapse navigation"))
                page.wait_for_timeout(250)
                summary["collapsedWidth"]=loc(".nova-sidebar").bounding_box()["width"]
                act(btn("Expand navigation"))
                page.wait_for_timeout(250)
                summary["expandedWidth"]=loc(".nova-sidebar").bounding_box()["width"]
            else:
                act(btn("Open navigation"))
                loc('[role=dialog] .nova-nav[aria-current=page]').wait_for()
                page.wait_for_timeout(250)
                trapped()
                page.keyboard.press("Escape")
                expect(btn("Open navigation")).to_be_focused()
                summary["drawer"]=True
            target=page.get_by_role("button",name="Total Articles").first
            target.focus()
            if width==1440:
                target.hover(position={"x":25,"y":30})
                summary["spotlight"]=css(target,"backgroundImage","::after")!="none"
            held=[]
            page.route("**/dashboard/articles?*",lambda r:held.append(r))
            act(target)
            loc(".nova-skeleton").wait_for()
            trapped()
            page.wait_for_timeout(350)
            held.pop().fulfill(status=503,json={})
            loc(".nova-empty-icon").wait_for()
            page.keyboard.press("Escape")
            expect(target).to_be_focused()
            summary["restored"]=True
            point=loc("circle[tabindex]")
            point.scroll_into_view_if_needed()
            point.focus()
            loc('g[pointer-events="none"] text').wait_for()
            summary["crosshair"]=True
            current=page.request.get("http://127.0.0.1:8000/api/v1/dashboard/overview").json()
            current["total_articles"]+=7
            refresh=[]
            page.route("**/dashboard/overview",lambda r:refresh.append(r))
            target.focus()
            with page.expect_request("**/dashboard/overview",timeout=12000):
                page.evaluate("window.timer=setInterval(()=>document.dispatchEvent(new Event('visibilitychange')),200)")
            page.evaluate("clearInterval(timer)")
            page.wait_for_timeout(300)
            summary["updating"]="Updating" in loc(".nova-status").inner_text()
            refresh.pop().fulfill(json=current)
            page.wait_for_timeout(400)
            summary["updated"]="Updating" not in loc(".nova-status").inner_text()
            expect(target.locator(".nova-tint[data-arrived]")).to_have_count(1)
            summary["delays"]=page.locator(".nova-reveal[data-arrived]").evaluate_all("els=>els.map(e=>getComputedStyle(e).animationDelay)")
            summary["changed"]=target.locator(".metric-digit").inner_text().replace(",","")==str(current["total_articles"])
        elif slug=="intelligence":
            def insert(route):
                data=route.fetch(timeout=30000).json()
                item=dict(data["items"][0],article_id=987654321,published_at="2099-01-01T00:00:00Z")
                data["items"]=[item,item]+data["items"]
                route.fulfill(json=data)
            detail=loc(".intel-feature summary")
            act(detail)
            act(detail)
            expect(loc("details p")).to_be_visible()
            row=btn("View Article")
            row.focus()
            card=loc(".intel-feature")
            summary["gradient"]="linear-gradient" in css(card,"backgroundImage")
            if width==1440:
                row.hover()
                page.wait_for_timeout(230)
                summary["arrow"]=css(row.locator("svg").first,"transform")
                summary["elevation"]=css(card,"boxShadow")
            before=loc(".intel-feature").bounding_box()
            act(row)
            modal=loc(".nova-reader")
            modal.wait_for()
            summary["depth"]=css(modal,"boxShadow")!="none"
            trapped()
            page.keyboard.press("Escape")
            expect(row).to_be_focused()
            summary["restored"]=True
            # Introduce the duplicate fixture after focus restoration, not during initial hydration.
            page.route("**/dashboard/intelligence?*",insert)
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            expect(page.locator(".nova-article[data-new]")).to_have_count(1,timeout=30000)
            summary["insertedOnce"]=True
            summary["featureHeightDelta"]=round(loc(".intel-feature").bounding_box()["height"]-before["height"],2)
        elif slug=="risk":
            loc(".nova-range").wait_for()
            page.route("**/analytics/risk/trend?*",lambda r:r.fulfill(json={"series":[{"average_risk_score":0},{"average_risk_score":100}]}))
            act(btn("7D"))
            loc(".threshold-crossing").wait_for()
            loc(".nova-series polygon").wait_for()
            summary["crossed"]=True
            slider=page.locator(".nova-range").last
            slider.press("Home" if slider.input_value()!="0" else "End")
            page.get_by_text("Unsaved thresholds",exact=True).wait_for()
            summary["draft"]=True
            def save(route):
                cfg=page.request.get(route.request.url).json()
                cfg.update(route.request.post_data_json)
                route.fulfill(json=cfg)
            page.route("**/companies/*/configuration",save)
            act(btn("Save thresholds"))
            page.get_by_text("Saved thresholds",exact=True).wait_for()
            summary["saved"]=True
        elif slug=="reports":
            held=[]
            page.route("**/reports/generate",lambda r:held.append(r))
            for code in [503,200]:
                generate=btn("Generate report")
                expect(generate).to_be_enabled()
                act(generate)
                pending=loc("button[data-generating]")
                pending.wait_for()
                page.wait_for_timeout(250)
                summary["pending"]=css(pending,"animationName","::after")
                held.pop().fulfill(status=code,json={"detail":"fixture"} if code==503 else {"status":"success"})
                loc("main .nova-detail[role="+("alert" if code==503 else "status")+"]").wait_for()
                expect(generate).to_be_enabled()
                summary[str(code)]=True
            loc("[data-sonner-toast][data-type=success]").wait_for()
            checks=page.locator('input[aria-label*="comparison"]:enabled:not(:checked)')
            checks.first.check()
            checks.first.check()
            loc(".nova-comparison").wait_for()
            summary["compared"]=True
        elif slug=="companies":
            loc(".company-profile").wait_for()
            select=loc('select[aria-label="Location details"]')
            select.scroll_into_view_if_needed()
            loc("canvas").wait_for(timeout=15000)
            page.wait_for_timeout(900)
            if mode=="immersive" and os.getenv("TEMP"):
                loc(".globe-root canvas").screenshot(path=str(Path(os.environ["TEMP"])/f"limb-{width}.png"),style=".globe-root button,.globe-root svg{visibility:hidden!important}")
            select.focus()
            select.select_option(index=1)
            loc(".location-ripple").wait_for(timeout=10000)
            summary["marker"]=css(loc(".location-tether"),"visibility")
            trapped()
            page.keyboard.press("Escape")
            expect(select).to_be_focused()
            summary["restored"]=True
            api="http://127.0.0.1:8000/api/v1/dashboard/companies"
            data=page.request.get(api).json()
            info=page.request.get(api+"/"+str(data["items"][0]["id"])+"/overview").json()
            data["items"][0].update(id=999999,name="Profile fixture")
            info["company"].update(id=999999,name="Profile fixture")
            page.route("**/dashboard/companies",lambda r:r.fulfill(json=data))
            page.route("**/dashboard/companies/999999/overview",lambda r:r.fulfill(json=info))
            page.evaluate("events.delete('company-profile nova-in');window.switchTimer=setInterval(()=>document.dispatchEvent(new Event('visibilitychange')),500)")
            page.get_by_text(re.compile("Real-time analysis from Profile fixture")).first.wait_for()
            page.evaluate("clearInterval(switchTimer)")
            summary["switched"]=True
        elif slug=="analytics":
            bar=loc('[title^="Positive:"]')
            bar.wait_for()
            old=css(bar,"width")
            oldImpact=css(loc(".analytics-impact-bar"),"width")
            def change(route):
                data=route.fetch().json()
                data["business_impact"]={"financial":6,"legal":4}
                data["sentiment"].update(positive=1,neutral=2,negative=7)
                route.fulfill(json=data)
            page.route("**/analytics/overview?*",change)
            with page.expect_response("**/analytics/overview?*"):
                act(page.get_by_role("tab",name="30d"))
            page.wait_for_timeout(850)
            summary["impactChanged"]=oldImpact!=css(loc(".analytics-impact-bar"),"width")
            summary["segmentChanged"]=old!=css(bar,"width")
            act(page.get_by_role("tab",name="Custom"))
            loc(".nova-empty-icon").wait_for()
        elif slug=="watchlist":
            switch=page.get_by_role("switch").first
            before=switch.get_attribute("aria-checked")
            held=[]
            page.route("**/article-settings/categories/*",lambda r:held.append(r))
            act(switch)
            page.wait_for_timeout(300)
            assert before!=switch.get_attribute("aria-checked")
            held.pop().fulfill(status=503,json={})
            expect(switch).to_have_attribute("aria-checked",before)
            summary["rollback"]=True
            if width==1440:
                target=btn("Add Category")
                target.hover()
                page.mouse.down()
                page.wait_for_timeout(180)
                summary["press"]=css(target,"transform")
                page.mouse.up()
            else:
                act(btn("Add Category"))
            trapped()
            field=loc('input[placeholder="e.g. AI Safety"]')
            field.focus()
            field.fill("Local fixture")
            page.wait_for_timeout(250)
            summary["focusRing"]=css(field,"boxShadow")!="none"
            page.keyboard.press("Escape")
            expect(btn("Add Category")).to_be_focused()
            summary["restored"]=True
            more=page.get_by_role("button",name=re.compile("^View all .* categories")).first
            act(more)
            loc(".category-detail").wait_for()
            page.wait_for_timeout(300)
            page.keyboard.press("Escape")
            expect(more).to_be_focused()
            summary["group"]=True
            page.route("**/article-settings/categories",lambda r:r.fulfill(json=dict(r.request.post_data_json,id=999999,is_active=True)))
            act(btn("Add Category"))
            field.fill("Local fixture")
            page.locator("dialog button[type=submit], [role=dialog] button[type=submit]").press("Enter")
            expect(loc('[aria-labelledby="add-category-title"]')).to_have_count(0)
            if not page.get_by_text("Local fixture",exact=True).count():
                act(more)
            page.get_by_text("Local fixture",exact=True).first.wait_for()
            summary["inserted"]=True
            page.route("**/article-settings/categories/999999",lambda r:r.fulfill(status=204))
            act(page.get_by_role("button",name=re.compile("Delete .*Local fixture")).first)
            page.wait_for_timeout(250)
            act(btn("Delete"))
            expect(page.get_by_text("Local fixture",exact=True)).to_have_count(0)
            summary["removed"]=True
        elif slug=="search":
            act(btn("keyword"))
            field=page.get_by_placeholder("Search article titles and content...")
            field.fill("zzfixturewithoutresults123456")
            field.press("Enter")
            loc(".nova-empty-icon").wait_for(timeout=15000)
            toggle=page.get_by_role("button",name="Advanced Filters")
            act(toggle)
            loc(".nova-filter").wait_for()
            act(toggle)
            expect(loc(".nova-filter")).to_have_count(0)
            summary["filters"]=True
    except Exception as error:
        import traceback
        summary["failedLine"]=traceback.extract_tb(error.__traceback__)[0].lineno
        print(key,summary["failedLine"],type(error).__name__,str(error).splitlines()[0][:90],flush=True)
    page.wait_for_timeout(350)
    summary.update(page.evaluate("({events:[...events].sort(),sources,cls:Number(shifts.toFixed(4)),overflow:document.documentElement.scrollWidth-innerWidth})"))
    rows[key]=summary

    page.close()


with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome",args=["--enable-unsafe-swiftshader"])
    for mode in os.getenv("MODES","immersive reduce").split():
        for width in (1440,360):
            for slug in os.getenv("ROUTES","overview intelligence risk reports watchlist analytics search companies").split():
                page=browser.new_page(viewport={"width":width,"height":900},has_touch=width==360,
                                      reduced_motion="reduce" if mode=="reduce" else "no-preference")
                probe(page,width,mode,"" if slug=="overview" else slug)
    browser.close()
    assert all("failedLine" not in row and row["overflow"]==0 for row in rows.values())
    if not os.getenv("TRACE"):
        assert len(rows)==32, "Set TRACE for a partial run"
    out.write_text(json.dumps(rows,indent=2))
