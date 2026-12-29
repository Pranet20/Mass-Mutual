"""Run against a local seeded build with Python Playwright and Chromium installed.

Set MANAGER_EMAIL, MANAGER_PASSWORD, EMPLOYEE_EMAIL and EMPLOYEE_PASSWORD
for disposable test users. Optionally set PORT and CHROMIUM_PATH.
"""
import os

from playwright.sync_api import expect, sync_playwright

BASE = f"http://127.0.0.1:{int(os.getenv('PORT', '8000'))}/"
TABS = {
    "Manager": ["Dashboard", "Employees", "Reports", "Forecasting", "Pipeline", "Assistant", "PowerBI"],
    "Employee": ["Dashboard", "Submit Claim", "History", "Support & Policy Desk"],
}


def check(page, role):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(BASE) else route.abort())
    page.goto(BASE)
    page.get_by_text(f"{role} Sign In", exact=True).click()
    for field in ("email", "password"):
        page.locator(f"input[type={field}]:visible").fill(os.environ[f"{role}_{field}".upper()])
    page.get_by_text(f"Sign In as {role}", exact=True).click()
    expect(page.locator("main")).to_be_visible()
    for tab in TABS[role]:
        for width in (390, 320, 768, 1440):
            page.set_viewport_size({"width": width, "height": 844})
            if role == "Manager" and width < 1024:
                page.get_by_label("Open navigation").click()
            page.locator("aside:visible").get_by_text(tab, exact=True).click()
            expect(page.get_by_text("Loading workspace…", exact=True)).to_have_count(0)
            expect(page.locator("main > *").first).to_be_visible()
            if tab == "Reports" and width == 1440:
                with page.context.expect_page(timeout=6000) as opened:
                    page.get_by_text("Open C-Suite Executive Briefing (HTML/PDF)").click()
                child = opened.value
                child.wait_for_url("blob:**",timeout=7000)
                assert len(child.locator("body").inner_text()) > 100
                child.close()
                print("Briefing opened")
                for label, ext in [("Download .CSV","csv"), ("Export .PDF","pdf")]:
                    with page.expect_download(timeout=10000) as dl:
                        page.get_by_text(label, exact=True).click()
                    assert dl.value.suggested_filename.endswith(ext)
                    assert dl.value.path().stat().st_size > 50
                    print(ext,"downloaded")
            if tab == "Employees" and width == 390:
                page.get_by_text("Next", exact=True).click()
                expect(page.locator("tbody tr")).to_have_count(25)
                expect(page.get_by_text("Previous", exact=True)).to_be_enabled()
                page.get_by_text("Previous", exact=True).click()
                search = page.get_by_label("Search employees")
                search.fill("no-such-employee-demo-123")
                page.get_by_text("Clear filters", exact=True).click()
                expect(page.locator("tbody tr")).to_have_count(25)
            page.wait_for_load_state("networkidle")
            page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve(true))))")
            overflow = page.evaluate("""() => {
                const regions = [document.documentElement, ...document.querySelectorAll('main, header')]
                const controls = document.querySelectorAll('main button, main input, main select')
                return regions.some(el => el.scrollWidth > el.clientWidth + 1) ||
                    [...controls].some(el => !el.closest('.overflow-x-auto') &&
                        el.getBoundingClientRect().right > innerWidth + 1)
            }""")
            assert not overflow, (role, tab, width)
            assert not errors, errors
            print(role, tab, width, "passed")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        for role in TABS:
            session = browser.new_page()
            check(session, role)
            session.close()
        browser.close()
