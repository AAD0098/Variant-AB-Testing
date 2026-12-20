"""Desktop + actual mobile viewport smoke test; run with Playwright Chromium."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def wait_for_server(url, process):
    for _ in range(60):
        if process.poll() is not None:
            raise RuntimeError("Local server exited")
        try:
            with urlopen(url + "/api/v2/health", timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(.25)
    raise RuntimeError("Local server did not become healthy")


def check_layout(page):
    overflow = page.evaluate(
        "document.documentElement.scrollWidth > window.innerWidth + 1"
    )
    assert not overflow, "Document has horizontal overflow"


def overview(page, url):
    page.goto(url)
    expect(page.get_by_role("heading", name="Conversion rate by variant")).to_be_visible()
    expect(page.locator(".allocation-labels")).to_contain_text("Control 50.20%")
    expect(page.locator("#footer-health-title")).to_have_text("SQLite online")
    expect(page.get_by_role("link", name="MIT License")).to_be_visible()
    assert page.get_by_role("button", name="Export CSV").is_enabled()
    check_layout(page)


def account_recovery(page, url):
    page.locator("#connect").click()
    page.get_by_role("button", name="Forgot password?").click()
    forgot = page.locator("#forgot-dialog")
    forgot.get_by_label("Email address").fill("alex@example.test")
    with page.expect_request("**/api/v2/auth/forgot-password") as request:
        page.route("**/api/v2/auth/forgot-password", lambda route: route.fulfill(status=202, json={"ok": True}))
        forgot.get_by_role("button", name="Send reset link").click()
    assert request.value.post_data_json == {"email": "alex@example.test"}
    expect(forgot.get_by_role("status")).to_contain_text("If a verified account matches")

    token = "A" * 43
    page.goto(f"{url}/#account_action=reset&token={token}")
    expect(page).to_have_url(url + "/")
    reset = page.locator("#account-link-dialog")
    expect(reset.get_by_role("heading", name="Reset your password")).to_be_visible()
    reset.get_by_label("New password (12+ characters)").fill("test-new-password")
    reset.get_by_label("Confirm new password").fill("test-different-password")
    reset.get_by_role("button", name="Reset password").click()
    expect(reset.get_by_role("alert")).to_have_text("The passwords must match.")
    reset.get_by_label("Confirm new password").fill("test-new-password")
    with page.expect_request("**/api/v2/auth/reset-password") as request:
        page.route("**/api/v2/auth/reset-password", lambda route: route.fulfill(json={"ok": True}))
        reset.get_by_role("button", name="Reset password").click()
    assert request.value.post_data_json == {"token": token, "password": "test-new-password"}
    expect(reset).not_to_be_visible()
    expect(page.locator("#status")).to_contain_text("Password reset")


def main():
    with tempfile.TemporaryDirectory() as directory, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        env = {k: v for k, v in os.environ.items() if k not in
               {"DATABASE_URL", "POSTGRES_URL", "VERCEL", "AB_REQUIRE_POSTGRES", "AB_API_KEY", "AB_REQUIRE_API_KEY"}}
        env["AB_TEST_SQLITE_PATH"] = str(Path(directory) / "browser-test.db")
        url = f"http://127.0.0.1:{port}"
        process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            wait_for_server(url, process)
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                errors = []
                desktop = browser.new_page(viewport={"width":1440,"height":1000}, reduced_motion="reduce")
                desktop.on("pageerror", lambda error: errors.append(str(error)))
                overview(desktop, url)
                desktop.locator("#alpha").select_option(".01")
                expect(desktop.get_by_text("Threshold α = 0.01", exact=True)).to_be_visible()
                desktop.get_by_role("button", name="Experiments", exact=True).click()
                expect(desktop.get_by_role("heading", name="Experiment registry")).to_be_visible()
                desktop.locator("#search").fill("no-such-experiment")
                expect(desktop.get_by_text("No matching experiments.")).to_be_visible()
                desktop.locator("#search").fill("")
                desktop.get_by_role("button", name="Report", exact=True).click()
                expect(desktop.get_by_role("heading",name="Conversion rate by variant")).to_be_visible()
                desktop.get_by_role("button", name="Sample size planner", exact=True).click()
                desktop.get_by_role("button", name="Calculate sample size").click()
                expect(desktop.locator(".planner-total strong")).to_have_text("7,682")
                check_layout(desktop)
                print("1440px desktop: overview, registry, confidence, planner and footer PASS")
                account_recovery(desktop, url)
                print("Account recovery: reset request, link handling and password form PASS")
                for width in (390, 320):
                    mobile = browser.new_page(viewport={"width":width,"height":844}, is_mobile=True, has_touch=True, reduced_motion="reduce")
                    mobile.on("pageerror", lambda error: errors.append(str(error)))
                    overview(mobile, url)
                    expect(mobile.locator("#sidebar")).not_to_be_visible()
                    mobile.locator("#mobile-menu").click()
                    expect(mobile.locator("#mobile-menu")).to_have_attribute("aria-expanded", "true")
                    expect(mobile.locator("#sidebar")).to_be_visible()
                    mobile.get_by_role("button", name="Sample size planner", exact=True).click()
                    expect(mobile.locator("#sidebar")).not_to_be_visible()
                    expect(mobile.locator("#mobile-menu")).to_have_attribute("aria-expanded", "false")
                    mobile.get_by_role("button", name="Calculate sample size").click()
                    expect(mobile.locator(".planner-total strong")).to_have_text("7,682")
                    check_layout(mobile)
                    mobile.locator("#connect").click()
                    expect(mobile.locator("#connect-dialog")).to_be_visible()
                    check_layout(mobile)
                    mobile.locator("#connect-dialog").get_by_role("button",name="Close").click()
                    expect(mobile.locator("#connect-dialog")).not_to_be_visible()
                    mobile.locator("#mobile-menu").click()
                    mobile.keyboard.press("Escape")
                    expect(mobile.locator("#mobile-menu")).to_have_attribute("aria-expanded", "false")
                    print(f"{width}px mobile: navigation, chart, planner, footer, auth dialog and overflow PASS")
                    mobile.close()
                assert not errors, errors
                browser.close()
        finally:
            process.terminate()
            process.wait(timeout=10)


if __name__ == "__main__":
    main()
