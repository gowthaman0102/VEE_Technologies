"""Collect actual route and globe evidence without writing to the application database."""
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

OUT = Path(__file__).parent
BASE = os.environ.get("AUDIT_BASE_URL", "http://localhost:3000")
ROUTES = ("/", "/intelligence", "/risk", "/analytics", "/search", "/reports", "/companies", "/watchlist")


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        for width, motion in [(1440, "no-preference"), (360, "reduce")]:
            page = browser.new_page(viewport={"width": width, "height": 900}, reduced_motion=motion)
            errors = []
            requests = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda request: requests.append(request.url))
            for route in ROUTES:
                response = page.goto(BASE + route, wait_until="domcontentloaded", timeout=90000)
                assert response.ok, (route, response.status)
                expect(page.locator("main h1").first).to_be_visible(timeout=30000)
                if route != "/companies":
                    assert not page.locator(".globe-root").count()
                if route == "/companies":
                    globe = page.locator(".globe-root")
                    globe.scroll_into_view_if_needed()
                    card = globe.get_by_role("button")
                    expect(card).to_be_visible(timeout=45000)
                    page.wait_for_function("performance.getEntriesByType('resource').some(r => r.name.endsWith('/earth-blue-marble.jpg') && r.responseEnd)")
                    stage = globe.locator("..")
                    stage.screenshot(path=OUT / f"master-globe-{width}.png")
                    card.press("Enter")
                    expect(page.get_by_role("dialog")).to_be_visible()
                    page.get_by_role("button", name="Close dialog").click()
                    if width == 1440:
                        globe.scroll_into_view_if_needed()
                        canvas = globe.locator("canvas").bounding_box()
                        x = canvas["x"] + canvas["width"] / 2
                        y = canvas["y"] + canvas["height"] * .62
                        for _ in range(14):
                            page.mouse.move(x, y)
                            page.mouse.down()
                            page.mouse.move(x + 40, y, steps=6)
                            page.mouse.up()
                            page.wait_for_timeout(150)
                            if not card.is_visible():
                                break
                        expect(card).to_be_hidden()
                        stage.screenshot(path=OUT / "master-globe-behind.png")
                    assert not any("unpkg.com" in url for url in requests)
                print(width, motion, route, response.status, flush=True)
            assert not errors, errors
            page.close()

        for width, motion in [(1440, "reduce"), (360, "no-preference")]:
            page = browser.new_page(viewport={"width":width, "height":900}, reduced_motion=motion)
            for route in ROUTES:
                response = page.goto(BASE + route, wait_until="domcontentloaded", timeout=90000)
                assert response.ok
                expect(page.locator("main h1").first).to_be_visible(timeout=30000)
                art = page.locator(".cosmic-hero-image")
                if art.count():
                    actual = art.evaluate("e => getComputedStyle(e).animationName")
                    assert actual == ("none" if motion == "reduce" else "nova-in"), (route, actual)
            print(width, motion, "all eight routes and shared artwork preference", flush=True)
            page.close()

        # Supply a different active identity to the browser only. The overview GET
        # still reads that company's actual stored location records.
        page = browser.new_page()
        company_id = 2
        def dashboard(route):
            response = route.fetch()
            body = response.json()
            body["items"][0].update(id=company_id, name="VEE Technologies")
            route.fulfill(response=response, json=body)

        page.route("**/dashboard/companies", dashboard)
        page.goto(BASE + "/companies")
        expect(page.get_by_text("Not configured", exact=True).last).to_be_visible()
        expect(page.locator(".globe-root button")).to_have_count(0)
        expect(page.locator(".globe-root canvas")).to_be_visible()
        page.locator(".globe-root").locator("..").screenshot(path=OUT / "master-globe-second-company.png")
        print("PASS second company with empty location records", flush=True)

        location = dict(label="HQ West", city="West", country="Test", location_type="headquarters", latitude=0, longitude=180)
        east = dict(location, label="HQ East", city="East")
        office = dict(location, label="Office", location_type="office", longitude=-180)
        def overlapping(route):
            response = route.fetch()
            body = response.json()
            body["headquarters"] = [location, east]
            body["official_locations"] = [{"country":"Test", "locations":[location, east, office, dict(office, latitude=91)]}]
            route.fulfill(response=response, json=body)

        page.route("**/dashboard/companies/2/overview", overlapping)
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        select = page.get_by_label("Location details", exact=True)
        expect(select.locator("option")).to_have_count(4)
        select.select_option(index=2)
        expect(page.get_by_role("dialog")).to_have_accessible_name("Location details for HQ East")
        page.get_by_role("button", name="Close dialog").press("Enter")
        expect(page.locator(".globe-root button")).to_contain_text("HQ West")
        page.close()
        print("PASS overlapping and duplicated records, two headquarters, zero latitude, antimeridian and invalid latitude", flush=True)

        page = browser.new_page(viewport={"width":360, "height":800})
        page.add_init_script("""const get = HTMLCanvasElement.prototype.getContext;
          HTMLCanvasElement.prototype.getContext = function(kind, ...args) {
            return kind.startsWith('webgl') ? null : get.call(this, kind, ...args);
          };""")
        page.goto(BASE + "/companies")
        globe = page.locator(".globe-root")
        expect(globe.get_by_text("3D visualization unavailable.", exact=False)).to_be_visible()
        globe.locator("..").screenshot(path=OUT / "master-globe-fallback.png")
        select = page.get_by_label("Location details", exact=True)
        select.select_option(index=1)
        expect(page.get_by_role("dialog")).to_be_visible()
        print("PASS no-WebGL location details", flush=True)
        browser.close()


if __name__ == "__main__":
    main()
