"""Exercise /risk in Chrome with an isolated configuration transport."""
import os
from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("AUDIT_BASE_URL", "http://localhost:3000")
KEYS = ["critical_threshold", "high_threshold", "medium_threshold"]


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page()
        risk = dict(zip(KEYS, [85, 65, 40]))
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
            route.fulfill(json={"configuration_version":"fixture","company_id": int(route.request.url.split("/")[-2]), "risk": risk})

        page.route("**/companies/*/configuration", configuration)
        page.goto(BASE + "/risk")
        sliders = [page.get_by_role("slider", name=name + " alert at") for name in ("Critical", "High", "Medium")]

        def check(values):
            for slider, value in zip(sliders, values):
                expect(slider).to_have_value(str(value))
                assert (slider.get_attribute("min"), slider.get_attribute("max"), slider.get_attribute("step")) == ("18", "92", "1")

        check([85, 65, 40])
        sliders[1].scroll_into_view_if_needed()
        page.evaluate("document.fonts.ready")
        def positions():
            return [s.evaluate("e => e.getBoundingClientRect().top + scrollY") for s in sliders]
        baseline = positions()
        for index, low, high in ((0, 66, 92), (1, 41, 84), (2, 18, 64)):
            slider = sliders[index]
            for edge, limit in ((0, low), (1, high)):
                box = slider.bounding_box()
                page.mouse.click(box["x"] + (box["width"] - 2 if edge else 2), box["y"] + box["height"] / 2)
                values = [85, 65, 40]
                values[index] = limit
                check(values)
                page.wait_for_timeout(150)
                assert positions() == baseline, (baseline, positions())
            slider.fill(str([85, 65, 40][index]))
        check([85, 65, 40])
        sliders[0].fill("50")
        check([66,65,40])
        expect(page.get_by_role("button", name="Save thresholds")).to_be_enabled()
        sliders[0].press("ArrowRight")
        check([67,65,40])
        sliders[0].fill("85")
        sliders[1].fill("70")
        check([85,70,40])
        sliders[2].press("End")
        check([85,70,69])
        expect(page.get_by_role("button", name="Save thresholds")).to_be_enabled()
        sliders[2].fill("45")
        expect(page.get_by_text("High-risk threshold (65)", exact=True)).to_be_visible()
        page.get_by_role("button", name="Save thresholds").click()
        expect(page.get_by_role("button", name="Save failed")).to_be_visible()
        check([85,70,45])
        expect(page.get_by_text("High-risk threshold (65)", exact=True)).to_be_visible()
        page.get_by_role("button", name="Save failed").press("Enter")
        expect(page.get_by_text("High-risk threshold (70)", exact=True)).to_be_visible()
        assert writes == [{"expected_version":"fixture","risk":dict(zip(KEYS,[85,70,45]))}] * 2
        page.reload()
        check([85,70,45])
        for index,expected in [(2,[85,70,18]),(1,[85,19,18]),(0,[20,19,18])]:
            sliders[index].press("Home")
            check(expected)
        for index in (0,1,2):
            sliders[index].press("Home")
            check([20,19,18])
        for index,expected in [(0,[92,19,18]),(1,[92,91,18]),(2,[92,91,90])]:
            sliders[index].press("End")
            check(expected)
        for index in (0,1,2):
            sliders[index].press("End")
            check([92,91,90])
        sliders[2].fill("45")
        sliders[1].fill("70")
        for value in (64,88,18,55,90,45):
            sliders[2].fill(str(value))
            check([92,70,min(value,69)])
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
        held.pop().fulfill(json={"company_id":3, "risk":dict(zip(KEYS,[92,70,45]))})
        check([80,60,40])
        browser.close()
        print("PASS independent edits, fixed axes, keyboard limits, saved chart, failed save, retry, payload, reload")


if __name__ == "__main__":
    main()
