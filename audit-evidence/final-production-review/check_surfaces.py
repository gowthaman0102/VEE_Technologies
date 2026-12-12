"""Read-only route screenshots, preference persistence and viewport geometry."""
import json
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("AUDIT_BASE_URL", "http://localhost:3000")
OUT = Path(__file__).parent
routes = ["", "intelligence", "analytics", "companies", "risk", "search", "reports", "watchlist"]
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
    stats = []
    for width in [360, 390, 768, 1024, 1440, 1920]:
        page = browser.new_page(viewport={"width":width,"height":900}, has_touch=width==360)
        page.route("**/live/refresh", lambda route: route.abort())
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        for slug in routes:
            response = page.goto(f"{BASE}/{slug}", wait_until="domcontentloaded", timeout=90000)
            assert response.ok
            if slug == "":
                expect(page.locator("html")).to_have_attribute("data-motion", "balanced", timeout=30000)
                for mode in ["immersive", "minimal", "balanced"]:
                    page.get_by_label("Motion", exact=True).select_option(mode)
                    expect(page.locator("html")).to_have_attribute("data-motion", mode)
                page.reload(wait_until="domcontentloaded")
                expect(page.get_by_label("Motion", exact=True)).to_have_value("balanced")
                if width == 360:
                    page.emulate_media(reduced_motion="reduce")
            expect(page.locator("main h1").first).to_be_visible()
            page.wait_for_timeout(500)
            overflow = page.evaluate("document.documentElement.scrollWidth - innerWidth")
            assert overflow <= 1, (slug, width, overflow)
            page.screenshot(path=OUT / f"{slug or 'overview'}-{width}.png", animations="disabled",timeout=60000)
            stats.append(dict(route=slug or "/",width=width,document_overflow=overflow))
        page.close()
        assert not errors, errors
    browser.close()
    (OUT/"surfaces.json").write_text(json.dumps(stats,indent=2))
