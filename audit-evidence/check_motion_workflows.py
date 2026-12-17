"""Verify the existing workflows and their motion triggers on application routes."""
import os
import re
from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("AUDIT_BASE_URL", "http://localhost:3000")


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.set_default_timeout(30000)
        page.add_init_script("""window.starts = []; document.addEventListener('animationstart',
            e => window.starts.push(e.animationName))""")

        def visit(path):
            page.goto(BASE + path, wait_until="domcontentloaded", timeout=90000)

            page.wait_for_function("Array.from(document.querySelectorAll('main button')).some(b => Object.keys(b).some(k => k.startsWith('__reactProps')))")

        def style(locator, name="animationName", pseudo=None):
            return locator.evaluate("(e, [p,k]) => getComputedStyle(e,p)[k]", [pseudo, name])

        visit("/")
        total = page.get_by_role("button",name="Total Articles")
        total.focus()
        original = page.request.get("http://127.0.0.1:8000/api/v1/dashboard/overview").json()
        current = dict(original)
        totals = page.locator(".nova-tint")
        expect(totals).to_have_count(5)
        overview_url = re.compile(r"/dashboard/overview(?:\?company_id=\d+)?$")
        def refresh():
            with page.expect_response(overview_url):
                page.evaluate("""window.refreshTimer = setInterval(() =>
                    document.dispatchEvent(new Event('visibilitychange')), 150)""")
            page.evaluate("clearInterval(window.refreshTimer)")
            page.wait_for_timeout(800)
        page.route(overview_url, lambda r: r.fulfill(json=current))
        page.wait_for_timeout(800)
        current["total_articles"] += 7
        refresh()
        expect(total.locator("[data-arrived]")).to_have_count(1)
        assert page.locator(".nova-tint[data-arrived]").count() == 1
        expect(total).to_be_focused()
        def tints():
            return page.evaluate("window.starts.filter(n => n === 'nova-tint').length")
        count = tints()
        refresh()
        assert tints() == count
        current["total_articles"] += 1
        refresh()
        assert tints() == count + 1
        page.route(overview_url, lambda r: r.fulfill(status=503, json={}))
        refresh()
        assert tints() == count + 1
        print("PASS mixed, unchanged, repeated and failed Overview refresh with focus retained", flush=True)

        visit("/intelligence")
        row = page.get_by_role("button", name="View Article", exact=True).first
        for close in ("Escape", "button", "backdrop"):
            row.press("Enter")
            reader = page.get_by_role("dialog", name=re.compile("."))
            expect(reader).to_be_visible()
            assert style(page.locator(".nova-reader")) == "nova-in"
            if close == "Escape":
                page.keyboard.press("Escape")
            elif close == "button":
                page.get_by_label("Close reader").click()
            else:
                page.locator(".nova-reader-backdrop").click(position={"x":2,"y":2})
            expect(reader).to_have_count(0)
        print("PASS reader keyboard, close button and backdrop", flush=True)

        visit("/risk")
        expect(page.locator("svg polygon").last).to_be_visible()
        page.wait_for_timeout(1200)
        # A seven-day window can be empty on a local installation.
        def seven_days(route):
            response = route.fetch()
            assert response.ok
            trend = response.json()
            if len(trend["series"]) < 2:
                trend["series"] = [{"average_risk_score":4},{"average_risk_score":9}]
            route.fulfill(response=response,json=trend)
        page.route("**/analytics/risk/trend?*",seven_days,times=1)
        with page.expect_response(lambda r: "/analytics/risk/trend?" in r.url):
            page.get_by_role("button", name="7D", exact=True).click()
        expect(page.locator("g.nova-series")).to_have_count(1)
        expect(page.locator("g.nova-series polygon")).to_have_count(1)
        queued = []
        page.route("**/analytics/risk/trend?*", lambda r: queued.append(r))
        page.get_by_role("button",name="30D",exact=True).click()
        page.get_by_role("button",name="90D",exact=True).click()
        page.wait_for_timeout(200)
        old, latest = queued[-2:]
        latest.fulfill(json={"series":[{"average_risk_score":4},{"average_risk_score":9}]})
        expect(page.locator("g.nova-series")).to_have_count(1)
        accepted = page.locator("g.nova-series polyline").get_attribute("points")
        old.fulfill(json={"series":[{"average_risk_score":8},{"average_risk_score":2}]})
        expect(page.locator("g.nova-series polyline")).to_have_attribute("points", accepted)
        page.get_by_role("button",name="7D",exact=True).click()
        page.wait_for_timeout(150)
        queued[-1].fulfill(json={"series":[]})
        expect(page.locator("g.nova-series")).to_have_count(0)
        page.get_by_role("button",name="90D",exact=True).click()
        page.wait_for_timeout(150)
        queued[-1].fulfill(status=503,json={})
        expect(page.get_by_text("Failed to load",exact=True).first).to_be_visible()
        page.unroute("**/analytics/risk/trend?*")
        page.locator('section[aria-label="Risk analytics charts"] button[aria-haspopup="dialog"]').first.click()
        expect(page.locator(".nova-drilldown")).to_be_visible()
        assert style(page.locator(".nova-drilldown")) == "nova-in"
        page.keyboard.press("Escape")
        print("PASS risk range and drilldown", flush=True)

        visit("/search")
        page.get_by_role("button",name="keyword",exact=True).click()
        field = page.get_by_placeholder("Search article titles and content...")
        # Use the local archive when there are no recent keyword matches.
        def archive(route):
            from urllib.parse import parse_qsl, urlencode, urlsplit
            response=route.fetch()
            assert response.ok
            if not response.json()["results"]:
                url=urlsplit(route.request.url)
                params=[(k,v) for k,v in parse_qsl(url.query) if k not in ("start","end")]
                response=route.fetch(url=url._replace(query=urlencode(params)).geturl())
                assert response.ok
            route.fulfill(response=response)
        page.route("**/search/keyword?*",archive,times=1)
        field.fill("the")
        field.press("Enter")
        expect(page.locator(".nova-results[data-arrived]")).to_be_visible(timeout=30000)
        page.get_by_role("button",name="Advanced Filters").click()
        expect(page.locator(".nova-filter")).to_be_visible()
        assert style(page.locator(".nova-filter")) == "nova-in"
        page.get_by_label("Close search results").click()
        field.fill("nova-no-matching-words-313356")
        field.press("Enter")
        expect(page.get_by_text("No articles matched the current search and filters.")).to_be_visible()
        expect(page.locator(".nova-results")).to_have_count(0)
        page.get_by_label("Close search results").click()
        action = page.locator(".nova-history-actions button").first
        action.focus()
        expect(page.locator(".nova-history-actions").first).to_have_css("opacity","1")
        print("PASS search arrival, empty response, filters and keyboard history actions", flush=True)

        visit("/reports")
        held = []
        page.route("**/reports/generate", lambda route: held.append(route))
        generate = page.get_by_role("button",name="Generate report",exact=True)
        generate.click()
        pending = page.locator("button[data-generating]")
        expect(pending).to_be_visible()
        assert style(pending, pseudo="::after") == "nova-sweep"
        page.emulate_media(reduced_motion="reduce")
        assert style(pending, pseudo="::after") == "none"
        assert style(pending, "height", "::after") == "4px"
        held.pop().fulfill(status=503, json={"detail":"test failure"})
        expect(generate).to_be_enabled()
        page.emulate_media(reduced_motion="no-preference")
        checks = page.locator('input[type=checkbox][aria-label*="comparison"]:enabled')
        if checks.count() >= 2:
            checks.first.check()
            page.locator('input[type=checkbox][aria-label*="comparison"]:enabled:not(:checked)').first.check()
            expect(page.locator(".nova-comparison")).to_be_visible()
            print("PASS report comparison", flush=True)
        else:
            print("SKIP comparison: fewer than two eligible stored report batches", flush=True)
        print("PASS pending report accent, reduced motion and failed generation", flush=True)

        visit("/watchlist")
        switches = page.get_by_role("switch")
        switch = switches.first
        before = switch.get_attribute("aria-checked")
        page.route("**/article-settings/categories/*", lambda route: held.append(route))
        switch.click()
        expect(switch).to_have_attribute("aria-checked", "false" if before == "true" else "true")
        held.pop().fulfill(status=503, json={"detail":"test failure"})
        expect(switch).to_have_attribute("aria-checked", before)
        page.get_by_role("button", name=re.compile("^Delete ")).first.click()
        expect(page.locator(".nova-confirm")).to_be_visible()
        expect(page.get_by_role("button",name="Delete",exact=True)).to_be_focused()
        page.keyboard.press("Escape")
        expect(page.locator(".nova-confirm")).to_have_count(0)
        print("PASS watchlist optimistic state, rollback and confirmation focus", flush=True)
        browser.close()


if __name__ == "__main__":
    main()
