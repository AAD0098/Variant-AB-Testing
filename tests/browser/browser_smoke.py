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

ROOT = Path(__file__).resolve().parents[2]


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


def planner_keyboard(page):
    summary = page.locator("#planner-summary")
    expect(summary).to_have_attribute("aria-live", "polite")
    expect(summary).to_have_attribute("aria-atomic", "true")
    allocation = page.locator("#allocation")
    allocation.focus()

    def calculate(total, control, treatment):
        allocation.press("Enter")
        expect(summary).to_have_text(
            f"Estimated participants: {total} total, {control} control, {treatment} treatment."
        )
        expect(allocation).to_be_focused()
        expect(page.locator(".planner-total strong")).to_have_text(total)
        counts = page.locator("#planner-result .metricline strong")
        expect(counts.nth(0)).to_have_text(control)
        expect(counts.nth(1)).to_have_text(treatment)

    calculate("7,682", "3,841", "3,841")
    allocation.press("ArrowDown")
    expect(allocation).to_have_value("49")
    calculate("7,681", "3,917", "3,764")


def check_google_branding(page):
    button = page.get_by_role("button", name="Sign in with Google", exact=True)
    expect(button).to_be_visible()
    logo = button.locator("img.google-mark")
    expect(logo).to_be_visible()
    expect(logo).to_have_attribute("alt", "")
    expect(logo).to_have_attribute("src", "/google-g.png")
    # Wait for image decoding and the existing dialog entrance animation.
    # Measuring mid-animation can report a temporarily scaled-down target.
    logo.evaluate("image => image.decode()")
    assert logo.evaluate("image => image.naturalWidth > 0")
    button.evaluate("button => Promise.all(button.closest('dialog').getAnimations().map(animation => animation.finished))")
    assert button.bounding_box()["height"] >= 44
    assert button.evaluate("button => getComputedStyle(button).backgroundColor") == "rgb(255, 255, 255)"
    assert button.evaluate("button => button.scrollWidth <= button.clientWidth + 1")
    check_layout(page)


def overview(page, url):
    page.goto(url)
    expect(page.get_by_role("heading", name="Conversion rate by variant")).to_be_visible()
    expect(page.locator(".allocation-labels")).to_contain_text("Control 50.20%")
    expect(page.locator("#footer-health-title")).to_have_text("SQLite online")
    expect(page.get_by_role("link", name="MIT License")).to_be_visible()
    assert page.get_by_role("button", name="Export CSV").is_enabled()
    check_layout(page)


def expect_registry_count(page, total):
    count = page.locator("#experiments").get_by_role("status")
    expect(count).to_have_attribute("aria-live", "polite")
    expect(count).to_be_visible()
    noun = "experiment" if total == 1 else "experiments"
    expect(count).to_have_text(f"{total} matching {noun}")
    expect(page.locator("#experiment-table [data-report]")).to_have_count(total)
    if total == 0:
        expect(page.get_by_text("No matching experiments.", exact=True)).to_be_visible()


def registry_keyboard(page):
    page.get_by_role("button", name="Experiments", exact=True).click()
    expect_registry_count(page, 1)
    search = page.get_by_role("searchbox", name="Search experiments")
    search.focus()
    search.press_sequentially("no-match")
    expect_registry_count(page, 0)
    expect(search).to_be_focused()
    search.press("ControlOrMeta+a")
    search.press("Backspace")
    expect_registry_count(page, 1)
    search.press("Tab")
    status = page.get_by_role("combobox", name="Filter experiments by status")
    expect(status).to_be_focused()
    status.press("d")  # Draft
    expect_registry_count(page, 0)
    expect(status).to_be_focused()
    status.press("Home")  # All statuses
    expect_registry_count(page, 1)
    bounds = page.locator("#registry-count").bounding_box()
    assert 0 <= bounds["x"] and bounds["x"] + bounds["width"] <= page.viewport_size["width"] + 1
    check_layout(page)


def registry_workspace_updates(page, url):
    # Use the signed-in smoke account and the same disposable SQLite server.
    api = url + "/api/v2"
    headers = {"X-Variant-Request": "1"}
    expect(page.request.post(api + "/workspaces", headers=headers,
                             data={"name": "Registry checks"})).to_be_ok()
    page.reload()
    switch = page.get_by_role("combobox", name="Switch workspace")
    expect(switch.locator("option")).to_have_count(2)
    headers["X-Workspace-ID"] = switch.input_value()
    # Workspaces created in the same second can appear in either order.
    other_workspace = switch.locator("option").nth(1).get_attribute("value")
    expect(page.get_by_text("No experiments yet", exact=True)).to_be_visible()
    page.get_by_role("button", name="Experiments", exact=True).click()
    expect_registry_count(page, 0)
    for slug, name in (("a", "Checkout"), ("checkout-b", "Payment"), ("c", "Signup")):
        expect(page.request.post(api + "/experiments", headers=headers, data={
            "experiment_id": slug, "name": name, "control": "A", "treatment": "B",
        })).to_be_ok()
    expect(page.request.post(api + "/experiments/a/status/running", headers=headers)).to_be_ok()
    refresh = page.get_by_role("button", name="Refresh")
    refresh.press("Enter")
    expect_registry_count(page, 3)
    expect(refresh).to_be_focused()
    page.get_by_role("searchbox").fill("checkout")
    expect_registry_count(page, 2)
    page.get_by_label("Filter experiments by status").select_option("running")
    expect_registry_count(page, 1)
    other_headers = {**headers, "X-Workspace-ID": other_workspace}
    expect(page.request.post(api + "/experiments", headers=other_headers, data={
        "experiment_id": "checkout-other", "name": "Checkout in second workspace",
        "control": "A", "treatment": "B",
    })).to_be_ok()
    expect(page.request.post(api + "/experiments/checkout-other/status/running",
                             headers=other_headers)).to_be_ok()

    # Hold the destination list so the live region is checked before it arrives.
    pending_lists = []
    endpoint = "**/api/v2/experiments"
    page.route(endpoint, pending_lists.append)
    with page.expect_request(endpoint):
        switch.press("ArrowDown")
    expect(page.locator("#registry-count")).to_have_text("Loading experiments…")
    expect(page.locator("#experiment-table [data-report]")).to_have_count(0)
    expect(page.get_by_text("No matching experiments.", exact=True)).not_to_be_visible()
    assert len(pending_lists) == 1
    assert pending_lists[0].request.headers["x-workspace-id"] == other_workspace
    pending_lists[0].fulfill(response=pending_lists[0].fetch())
    page.unroute(endpoint)

    expect(page.locator("#status")).to_have_text("Workspace switched.")
    expect(switch).to_be_focused()
    page.get_by_role("button", name="Experiments", exact=True).click()
    expect_registry_count(page, 1)
    expect(page.locator("#experiment-table").get_by_text("Checkout in second workspace", exact=True)).to_be_visible()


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


def google_signin_controls(page, url):
    options = "**/api/v2/auth/options"
    start = "**/api/v2/auth/google/start"
    link = "**/api/v2/auth/google/link"
    google = "https://accounts.google.com/o/oauth2/v2/auth"
    page.route(options, lambda route: route.fulfill(json={"google_enabled": True}))
    page.route(start, lambda route: route.fulfill(json={"authorization_url": google}))
    page.route(link, lambda route: route.fulfill(status=400, json={"detail": "Current password is incorrect"}))
    # Exercise browser navigation without sending a request to Google.
    page.route(google, lambda route: route.fulfill(status=302, headers={"Location": url + "/#google=cancelled"}))

    page.reload()
    page.locator("#connect").click()
    check_google_branding(page)
    with page.expect_request(start) as request:
        page.get_by_role("button", name="Sign in with Google", exact=True).click()
    assert request.value.method == "POST"
    assert request.value.headers["x-variant-request"] == "1"
    expect(page.locator("#status")).to_contain_text("Google sign-in was cancelled")
    expect(page).to_have_url(url + "/")

    page.locator("#connect").click()
    dialog = page.locator("#connect-dialog")
    dialog.get_by_role("button", name="Create account").click()
    dialog.get_by_label("Your name").fill("Test User")
    dialog.get_by_label("Email address").fill("browser-user@example.test")
    dialog.get_by_label("Password", exact=True).fill("test-local-password")
    dialog.locator("#auth-submit").click()
    page.get_by_role("button", name="Account & settings", exact=True).click()
    form = page.locator("#google-link-form")
    form.get_by_label("Current password to link Google").fill("test-wrong-password")
    with page.expect_request(link) as request:
        form.get_by_role("button", name="Link Google account").click()
    assert request.value.post_data_json == {"password": "test-wrong-password"}
    expect(page.locator("#status")).to_have_text("Current password is incorrect")
    expect(form.get_by_label("Current password to link Google")).to_have_value("")


def invitation_controls(page, url):
    # The real browser is signed into the test account created in the Google
    # controls check. Mock just verification status, not membership or role.
    admin = page.get_by_role("button", name="Workspace admin", exact=True)
    admin.click()
    field = page.locator("#invite-email")
    expect(field).not_to_be_visible()

    def verified(route):
        response = route.fetch()
        data = response.json()
        data["user"]["email_verified"] = True
        data["account_email_enabled"] = True
        route.fulfill(response=response, json=data)

    page.route("**/api/v2/me", verified)
    page.reload()
    admin.click()
    expect(field).to_be_visible()
    field.fill("teammate@example.test")
    token = "A" * 43
    endpoint = "**/api/v2/invites"
    page.route(endpoint, lambda route: route.fulfill(status=201, json={"code": token, "role": "editor", "expires_in": 86400}))
    with page.expect_request(endpoint) as request:
        page.get_by_role("button", name="Generate invitation").click()
    assert request.value.post_data_json == {"role": "editor", "email": "teammate@example.test"}
    expect(page.locator("#invite-value")).to_have_text(token)
    expect(page.locator("#status")).to_contain_text("Email delivery requested")
    expect(field).to_have_value("")
    # Manual code remains an option even for verified accounts.
    with page.expect_request(endpoint) as request:
        page.get_by_role("button", name="Generate invitation").click()
    assert request.value.post_data_json == {"role": "editor"}


def ingestion_controls(page, url):
    # Membership and experiment responses are synthetic; no ingestion is stored.
    submit_labels = ("Assign user", "Record event", "Import and assign")
    buttons = [page.get_by_role("button", name=label, exact=True) for label in submit_labels]
    data_nav = page.get_by_role("button", name="Data ingestion", exact=True)
    selector = page.get_by_label("Experiment", exact=True)
    empty = page.locator("#data-empty")

    def check_buttons(enabled):
        for button in buttons:
            if enabled:
                expect(button).to_be_enabled()
            else:
                expect(button).to_be_disabled()
        expect(page.get_by_role("button", name="CSV template")).to_be_enabled()

    page.goto(url)
    data_nav.click()
    check_buttons(False)

    workspaces = [
        {"id": "owner", "name": "Owner workspace", "role": "owner"},
        {"id": "editor", "name": "Editor workspace", "role": "editor"},
        {"id": "viewer", "name": "Viewer workspace", "role": "viewer"},
    ]
    owner_experiment = {
        "experiment_id": "sample", "name": "Sample experiment", "status": "draft",
        "control": "original", "treatment": "new_cta", "primary_metric": "conversion",
        "treatment_allocation": 0.5,
    }
    rows = {
        "owner": [owner_experiment],
        "editor": [dict(owner_experiment, status="running")],
        "viewer": [dict(owner_experiment, status="running")],
    }
    page.route("**/api/v2/me", lambda route: route.fulfill(json={
        "user": {"name": "Test user"}, "workspaces": workspaces, "account_email_enabled": False,
    }))
    page.route("**/api/v2/experiments", lambda route: route.fulfill(
        json=rows[route.request.headers["x-workspace-id"]],
    ))
    page.route("**/api/v2/experiments/*/report?*", lambda route: route.fulfill(
        response=route.fetch(url=url + "/demo"),
    ))

    def transition(route):
        owner_experiment["status"] = route.request.url.rsplit("/", 1)[-1]
        route.fulfill(json=owner_experiment)

    page.route("**/api/v2/experiments/sample/status/*", transition)
    page.reload()
    expect(page.locator("#workspace-label")).to_have_text("Owner workspace")
    data_nav.click()
    expect(empty).to_be_visible()
    expect(selector).to_be_disabled()
    check_buttons(False)

    registry = page.get_by_role("button", name="Experiments", exact=True)
    registry.click()
    page.get_by_role("button", name="Launch", exact=True).click()
    expect(page.locator("#status")).to_have_text("Experiment is now running.")
    data_nav.click()
    expect(empty).not_to_be_visible()
    expect(selector).to_be_enabled()
    check_buttons(True)

    pending_assignments = []
    assignment = "**/api/v2/experiments/sample/assign/test-participant"
    page.route(assignment, pending_assignments.append)
    page.locator("#assign-user").fill("test-participant")
    with page.expect_request(assignment):
        buttons[0].click()
    expect(buttons[0]).to_be_disabled()
    page.locator("#refresh").click()
    expect(page.locator("#status")).to_have_text("Workspace refreshed.")
    expect(buttons[0]).to_be_disabled()
    expect(buttons[1]).to_be_enabled()

    registry.click()
    page.get_by_role("button", name="Pause", exact=True).click()
    expect(page.locator("#status")).to_have_text("Experiment is now paused.")
    data_nav.click()
    assert len(pending_assignments) == 1
    pending_assignments[0].fulfill(json={"user_id": "test-participant", "variant": "original"})
    expect(page.locator("#status")).to_have_text("Participant assigned to original.")
    expect(empty).to_be_visible()
    expect(selector).to_be_disabled()
    check_buttons(False)

    switcher = page.locator("#workspace-switch")
    switcher.select_option("viewer")
    expect(page.locator("#status")).to_have_text("Workspace switched.")
    data_nav.click()
    expect(selector).to_be_enabled()
    expect(page.locator("#assign-user")).to_be_disabled()
    check_buttons(False)

    switcher.select_option("editor")
    expect(page.locator("#status")).to_have_text("Workspace switched.")
    data_nav.click()
    expect(selector).to_be_enabled()
    expect(page.locator("#assign-user")).to_be_enabled()
    check_buttons(True)

    rows["editor"] = []
    page.locator("#refresh").click()
    expect(empty).to_be_visible()
    expect(selector).to_be_disabled()
    check_buttons(False)


def main():
    with tempfile.TemporaryDirectory() as directory, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        env = {k: v for k, v in os.environ.items() if k not in
               {"DATABASE_URL", "POSTGRES_URL", "VERCEL", "AB_REQUIRE_POSTGRES", "AB_API_KEY", "AB_REQUIRE_API_KEY",
                "VARIANT_EMAIL_FROM", "VARIANT_RESEND_API_KEY", "VARIANT_SMTP_HOST"}}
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
                registry_keyboard(desktop)
                desktop.get_by_role("button", name="Report", exact=True).click()
                expect(desktop.get_by_role("heading",name="Conversion rate by variant")).to_be_visible()
                desktop.get_by_role("button", name="Sample size planner", exact=True).click()
                planner_keyboard(desktop)
                check_layout(desktop)
                print("1440px desktop: overview, registry, confidence, planner and footer PASS")
                account_recovery(desktop, url)
                print("Account recovery: reset request, link handling and password form PASS")
                google_signin_controls(desktop, url)
                print("Google sign-in: browser redirect, callback feedback and linking form PASS")
                invitation_controls(desktop, url)
                print("Workspace invitations: verified-owner email or manual invitation PASS")
                registry_workspace_updates(desktop, url)
                for width in (390, 320):
                    mobile = browser.new_page(viewport={"width":width,"height":844}, is_mobile=True, has_touch=True, reduced_motion="reduce")
                    mobile.on("pageerror", lambda error: errors.append(str(error)))
                    mobile.route("**/api/v2/auth/options", lambda route: route.fulfill(json={"google_enabled": True}))
                    overview(mobile, url)
                    expect(mobile.locator("#sidebar")).not_to_be_visible()
                    mobile.locator("#mobile-menu").click()
                    expect(mobile.locator("#mobile-menu")).to_have_attribute("aria-expanded", "true")
                    expect(mobile.locator("#sidebar")).to_be_visible()
                    registry_keyboard(mobile)
                    mobile.locator("#mobile-menu").click()
                    mobile.get_by_role("button", name="Sample size planner", exact=True).click()
                    expect(mobile.locator("#sidebar")).not_to_be_visible()
                    expect(mobile.locator("#mobile-menu")).to_have_attribute("aria-expanded", "false")
                    mobile.get_by_role("button", name="Calculate sample size").click()
                    expect(mobile.locator(".planner-total strong")).to_have_text("7,682")
                    check_layout(mobile)
                    mobile.locator("#connect").click()
                    expect(mobile.locator("#connect-dialog")).to_be_visible()
                    check_google_branding(mobile)
                    check_layout(mobile)
                    mobile.locator("#connect-dialog").get_by_role("button",name="Close").click()
                    expect(mobile.locator("#connect-dialog")).not_to_be_visible()
                    mobile.locator("#mobile-menu").click()
                    mobile.keyboard.press("Escape")
                    expect(mobile.locator("#mobile-menu")).to_have_attribute("aria-expanded", "false")
                    print(f"{width}px mobile: navigation, chart, planner, footer, auth dialog and overflow PASS")
                    mobile.close()
                ingestion = browser.new_page(viewport={"width":1440,"height":1000}, reduced_motion="reduce")
                ingestion.on("pageerror", lambda error: errors.append(str(error)))
                ingestion_controls(ingestion, url)
                print("Ingestion controls: empty, running, paused, viewer and pending refresh PASS")
                assert not errors, errors
                browser.close()
        finally:
            process.terminate()
            process.wait(timeout=10)


if __name__ == "__main__":
    main()
