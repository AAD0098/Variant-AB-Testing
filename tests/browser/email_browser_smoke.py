"""Render the real email templates at desktop and mobile sizes without sending mail."""
import os
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from api.assets.variant_logo import LOGO_PNG
from api.services.email_templates import account_link_email, invitation_email, password_changed_email, welcome_email

ORIGIN = "https://variant.example.test"
TOKEN = "Z" * 43


def main():
    examples = {
        "verification": (account_link_email(ORIGIN, "verify", TOKEN), "Verify email"),
        "reset": (account_link_email(ORIGIN, "reset", TOKEN), "Reset password"),
        "welcome": (welcome_email(ORIGIN), "Explore your workspace"),
        "security": (password_changed_email(ORIGIN), "Open Variant"),
        "invitation": (invitation_email(ORIGIN, "viewer", TOKEN), "Open Variant"),
    }
    # Optional CI screenshots contain only synthetic, unusable tokens on a test origin.
    screenshot_dir = os.getenv("VARIANT_EMAIL_SCREENSHOTS")
    if screenshot_dir:
        Path(screenshot_dir).mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for width in (1000, 390, 320):
            page = browser.new_page(viewport={"width": width, "height": 844})
            page.route(ORIGIN + "/variant-logo.png",
                       lambda route: route.fulfill(status=200, content_type="image/png", body=LOGO_PNG))
            for kind, (content, button) in examples.items():
                page.set_content(content.html)
                expect(page.get_by_role("heading", level=1)).to_be_visible()
                logo = page.get_by_role("img", name="Variant logo")
                expect(logo).to_be_visible()
                assert logo.evaluate("(image) => image.complete && image.naturalWidth > 0")
                action = page.get_by_role("link", name=button, exact=True).first
                expect(action).to_be_visible()
                assert action.bounding_box()["height"] >= 44, "CTA must have a touch-friendly target"
                author_credit = page.get_by_role("link", name="Arghyadip Pakhira", exact=True)
                expect(author_credit).to_be_visible()
                expect(author_credit).to_have_attribute("href", "https://arghyadevs.dev")
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), (
                    f"{kind} overflows {width}px"
                )
                if screenshot_dir:
                    page.screenshot(path=str(Path(screenshot_dir) / f"{kind}-{width}.png"), full_page=True)
            print(f"{width}px: all five branded emails render with logo, CTA, portfolio credit and no overflow")
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
