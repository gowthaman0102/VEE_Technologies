"""Run against the OpenAI development fixture with Python Playwright and Chrome."""

import os

from playwright.sync_api import expect, sync_playwright


def main():
    base = os.environ.get("AUDIT_BASE_URL", "http://127.0.0.1:3000").rstrip("/")
    with sync_playwright() as playwright:
        executable = os.environ.get("CHROME_PATH")
        browser = playwright.chromium.launch(
            executable_path=executable, channel=None if executable else "chrome",
            args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"],
        )
        page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
        page.set_default_navigation_timeout(120000)
        exceptions = []
        page.on("pageerror", lambda error: exceptions.append(str(error)))
        page.on("console", lambda message: exceptions.append(message.text)
                if message.type == "error" and "Globe init error" in message.text else None)
        for visit, width in enumerate((1440, 390, 1440, 390)):
            page.set_viewport_size({"width": width, "height": 900})
            page.goto(f"{base}/companies")
            globe = page.locator(".globe-root")
            globe.scroll_into_view_if_needed()
            callout = globe.get_by_role("button")
            expect(callout).to_be_visible(timeout=45000)
            expect(callout).to_contain_text("OpenAI Headquarters")
            expect(callout).to_contain_text("San Francisco")
            endpoints = globe.locator("line").evaluate(
                """line => {
                    const root = line.ownerSVGElement.getBoundingClientRect();
                    const card = line.closest('.globe-root').querySelector('button').getBoundingClientRect();
                    return [line.x1.baseVal.value - (card.left - root.left + card.width / 2),
                            line.y1.baseVal.value - (card.bottom - root.top)];
                }"""
            )
            assert all(abs(distance) <= 1 for distance in endpoints), endpoints
            callout.press("Enter")
            expect(page.get_by_role("dialog")).to_contain_text("San Francisco")
            page.get_by_role("button", name="Close dialog").click()
            page.goto(f"{base}/risk", wait_until="domcontentloaded")
            if visit % 2:
                expect(page.get_by_role("slider").first).to_be_visible()
        assert not exceptions, exceptions
        browser.close()


if __name__ == "__main__":
    main()
