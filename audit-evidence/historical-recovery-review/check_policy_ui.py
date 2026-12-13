"""Replay real aggregate snapshots through Chrome. Block all writes to the local API."""

import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out = Path(__file__).parent


def sample(name):
    return json.loads((out / f"policy-{name}.json").read_text())["dashboard/overview"]


before, after = sample("before"), sample("restart")
assert before["high_risk_items"] < after["high_risk_items"]
assert before["critical_risk_items"] == after["critical_risk_items"]
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    page = browser.new_page(viewport={"width": 1440, "height": 900})

    def readonly(route):
        if route.request.method in ("GET", "HEAD", "OPTIONS"):
            return route.continue_()
        route.fulfill(status=503, json={"detail": "Controlled save failure"})

    page.route("**/*", readonly)
    current = before
    page.route("**/dashboard/overview*", lambda r: r.fulfill(json=current))
    page.goto("http://127.0.0.1:3000/", wait_until="domcontentloaded")
    high = page.get_by_role("button", name="High Risk").first
    critical = page.get_by_role("button", name="Critical Risk").first

    def refresh():
        with page.expect_response("**/dashboard/overview*", timeout=25000):
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")

    high.wait_for()
    page.wait_for_timeout(1700)
    refresh()
    expect(high.locator(".metric-digit")).to_have_text(str(before["high_risk_items"]))
    page.wait_for_timeout(1200)
    for name, node in (("high", high), ("critical", critical)):
        node.evaluate(
            """(e,k)=>{window[k+'Events']=0;
          new MutationObserver(changes=>{for(const c of changes) if(c.oldValue===null && c.target.hasAttribute("data-arrived"))
            window[k+'Events']++}).observe(e.querySelector('.nova-tint'),{attributes:true,attributeOldValue:true,attributeFilter:['data-arrived']})}""",
            name,
        )
    current = after
    refresh()
    expect(high.locator(".metric-digit")).to_have_text(str(after["high_risk_items"]))
    expect(critical.locator(".metric-digit")).to_have_text(str(after["critical_risk_items"]))
    page.wait_for_timeout(800)
    refresh()
    page.wait_for_timeout(800)
    events = page.evaluate("[window.highEvents,window.criticalEvents]")
    assert events == [1, 0], events
    print("PASS High changes once and Critical stays unchanged", events, flush=True)

    page.goto("http://127.0.0.1:3000/risk", wait_until="domcontentloaded")
    sliders = page.locator(".nova-range")
    expect(sliders).to_have_count(3, timeout=30000)
    assert [s.input_value() for s in sliders.all()] == ["85", "65", "40"]
    assert sliders.first.get_attribute("max") == "92" and sliders.last.get_attribute("min") == "18"
    sliders.nth(1).press("ArrowRight")
    assert [s.input_value() for s in sliders.all()] == ["85", "66", "40"]
    page.get_by_role("button", name="Save thresholds").click()
    page.get_by_text("Save failed", exact=True).wait_for()
    page.reload(wait_until="domcontentloaded")
    expect(sliders.nth(1)).to_have_value("65", timeout=30000)
    print("PASS slider limits, independence and failed save")
    browser.close()
