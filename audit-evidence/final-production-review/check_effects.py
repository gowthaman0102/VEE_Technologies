"""Record real CSS animation starts, computed motion and backend format availability."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(__file__).parent
BASE = os.environ.get("AUDIT_BASE_URL", "http://localhost:3000")
API = os.environ.get("AUDIT_API_URL", "http://127.0.0.1:8000/api/v1")
routes = ["", "intelligence", "analytics", "companies", "risk", "search", "reports", "watchlist"]
observations = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
    for width in [1440, 360]:
        page = browser.new_page(viewport={"width": width, "height": 900}, has_touch=width == 360)
        # This separate loopback origin uses the local read API. Never enqueue ingestion in an audit.
        def forward(route):
            if route.request.url.endswith("/live/refresh") or route.request.url.endswith("/live/stream"):
                route.abort()
                return
            if route.request.method == "OPTIONS":
                route.fulfill(status=204, headers={"Access-Control-Allow-Origin": BASE, "Access-Control-Allow-Headers": "content-type", "Access-Control-Allow-Methods":"GET, POST"})
                return
            response = route.fetch(timeout=60000)
            route.fulfill(response=response, headers={**response.headers, "access-control-allow-origin":BASE})
        page.route(API + "/**", forward)
        page.add_init_script("""window.observedMotion = []; document.addEventListener('animationstart', e => {
          const t=e.target;
          if(t.matches('[data-report-format],.match-score,.nova-results li,[data-scan]'))
            window.observedMotion.push({name:e.animationName,format:t.dataset.reportFormat || null, delay:getComputedStyle(t).animationDelay});
        });""")
        for route in routes:
            row = {"width": width, "route":route or "/"}
            try:
                page.goto(BASE + "/" + route, timeout=90000, wait_until="domcontentloaded")
                hero = page.locator(".hero-signal .signal-trace").first
                hero.wait_for(state="attached", timeout=20000)
                page.wait_for_function("document.documentElement.dataset.motion !== undefined", timeout=20000)
                if hero.is_visible():
                    hero.scroll_into_view_if_needed()
                    page.wait_for_timeout(650)
                row["hero"] = hero.evaluate("""async el => {
                  const first=getComputedStyle(el).strokeDashoffset;
                  await new Promise(r=>setTimeout(r,220));
                  return {first,second:getComputedStyle(el).strokeDashoffset,play:getComputedStyle(el).animationPlayState,
                  visible:!!el.getClientRects().length && !!el.getBoundingClientRect().width};
                }""")
                if route == "reports":
                    page.wait_for_timeout(1800)
                    row["publishedFormats"] = page.locator("[data-report-format]").evaluate_all("els=>els.map(e=>e.dataset.reportFormat)")
                    row["events"] = page.evaluate("window.observedMotion")
                if route == "search":
                    page.get_by_role("button",name="semantic",exact=True).click()
                    page.get_by_placeholder("Describe the news or topic you want to find...").fill("company announcements")
                    with page.expect_response(lambda resp: "semantic-search?" in resp.url, timeout=75000) as result:
                        page.get_by_role("button",name="Search",exact=True).click(timeout=12000)
                    row["semanticHttpStatus"] = result.value.status
                    if result.value.ok:
                        actual = result.value.json()["results"]
                        row["returnedCount"] = len(actual)
                        page.wait_for_timeout(600)
                        row["scoreLabelsMatch"] = [f"Similarity {v['similarity']:.3f}" for v in actual] == page.locator(".match-score").all_text_contents()
                    row["events"] = page.evaluate("window.observedMotion")
                page.emulate_media(reduced_motion="reduce")
                row["reducedHero"] = hero.evaluate("e=>getComputedStyle(e).animationName")
                page.emulate_media(reduced_motion="no-preference")
            except Exception as exc:
                row["incomplete"] = type(exc).__name__
            observations.append(row)
            (OUT/"effect-observations.json").write_text(json.dumps(observations,indent=2))
        page.close()
    browser.close()
