"""Exercise /risk in Chrome with an isolated configuration transport."""
import os
from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("AUDIT_BASE_URL", "http://localhost:3000")
KEYS = ["critical_threshold", "high_threshold", "medium_threshold"]


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page()
        risk = dict(zip(KEYS, [51, 49, 0]))
        writes = []
        fail = True

        def configuration(route):
            nonlocal fail
            if route.request.method == "PUT":
                payload = route.request.post_data_json
                writes.append(payload)
                if fail:
                    fail = False
                    return route.fulfill(status=503, json={"detail": "test failure"})
                risk.update(payload["risk"])
            route.fulfill(json={"company_id": int(route.request.url.split("/")[-2]), "risk": risk})

        page.route("**/companies/*/configuration", configuration)
        page.goto(BASE + "/risk")
        sliders = [page.get_by_role("slider", name=name + " alert at") for name in ("Critical", "High", "Medium")]

        def check(values):
            for slider, value in zip(sliders, values):
                expect(slider).to_have_value(str(value))
                assert (slider.get_attribute("min"), slider.get_attribute("max"), slider.get_attribute("step")) == ("0", "100", "1")

        check([51, 49, 0])
        sliders[0].fill("40")
        check([50, 49, 0])
        sliders[0].press("ArrowRight")
        sliders[1].fill("70")
        check([51, 50, 0])
        sliders[2].press("End")
        check([51, 50, 49])
        expect(page.get_by_text("High-risk threshold (49)", exact=True)).to_be_visible()
        page.get_by_role("button", name="Save thresholds").click()
        expect(page.get_by_role("button", name="Save failed")).to_be_visible()
        check([51, 50, 49])
        page.get_by_role("button", name="Save failed").press("Enter")
        expect(page.get_by_text("High-risk threshold (50)", exact=True)).to_be_visible()
        assert writes == [{"risk": dict(zip(KEYS, [51, 50, 49]))}] * 2
        page.reload()
        check([51, 50, 49])
        for index, expected in [(2, [51,50,0]), (1, [51,1,0]), (0, [2,1,0])]:
            sliders[index].press("Home")
            check(expected)
        for index in (0, 1, 2):
            sliders[index].press("Home")
            check([2,1,0])
        for index, expected in [(0, [100,1,0]), (1, [100,99,0]), (2, [100,99,98])]:
            sliders[index].press("End")
            check(expected)
        for index in (0, 1, 2):
            sliders[index].press("End")
            check([100,99,98])
        for value in (64, 88, 1, 55, 98):
            sliders[2].fill(str(value))
            check([100,99,value])
        page.emulate_media(forced_colors="active")
        sliders[0].focus()
        expect(sliders[0]).to_be_focused()
        assert sliders[0].evaluate("e => getComputedStyle(e).outlineStyle") != "none"

        # A late success from the previous page must leave the next company's draft intact.
        held = []
        page.route("**/companies/*/configuration", lambda r: held.append(r) if r.request.method == "PUT" else configuration(r))
        page.get_by_role("button", name="Save thresholds").click()
        expect(page.get_by_role("button", name="Saving...")).to_be_disabled()
        page.get_by_role("navigation",name="Primary navigation").get_by_role("link",name="Search",exact=True).click()
        page.wait_for_url("**/search")
        expect(page.get_by_placeholder("Search article titles and content...")).to_be_visible()
        page.route("**/companies/active", lambda r: r.fulfill(json={"id":2,"name":"VEE Technologies"}))
        risk.update(dict(zip(KEYS,[80,60,40])))
        page.get_by_role("navigation",name="Primary navigation").get_by_role("link",name="Risk Analytics").click()
        page.wait_for_url("**/risk")
        check([80,60,40])
        held.pop().fulfill(json={"company_id":3, "risk":dict(zip(KEYS,[100,99,98]))})
        check([80,60,40])
        browser.close()
        print("PASS independent edits, fixed axes, keyboard limits, saved chart, failed save, retry, payload, reload")


if __name__ == "__main__":
    main()
