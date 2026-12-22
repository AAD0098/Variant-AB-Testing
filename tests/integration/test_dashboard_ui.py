"""Regression tests for the server-bundled dashboard and visual accessibility contracts."""
import re
import unittest
from html.parser import HTMLParser

from fastapi.testclient import TestClient

from api.main import app


class DashboardParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.labels = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "label" and "for" in attrs:
            self.labels.append(attrs["for"])
        if tag == "script":
            self.scripts.append(attrs.get("src"))


class DashboardUITests(unittest.TestCase):
    def test_static_bindings_and_security(self):
        with TestClient(app) as client:
            page = client.get("/")
            js = client.get("/dashboard.js").text
            parsed = DashboardParser()
            parsed.feed(page.text)
            self.assertEqual(len(parsed.ids), len(set(parsed.ids)))
            self.assertTrue(set(parsed.labels).issubset(parsed.ids))
            # The only JS-created ID referenced directly is the empty state CTA.
            references = set(re.findall(r'\$\("([\w-]+)"\)', js))
            self.assertTrue(references.issubset(set(parsed.ids) | {"empty-create"}),
                            references - set(parsed.ids))
            self.assertEqual(parsed.scripts, ["/dashboard.js"])
            self.assertIn("style-src 'self'", page.headers["content-security-policy"])
            self.assertIn('href="#main-content"', page.text)

    def test_motion_and_real_data_visualizations(self):
        with TestClient(app) as client:
            css = client.get("/dashboard.css").text
            js = client.get("/dashboard.js").text
            self.assertIn("prefers-reduced-motion:reduce", css)
            self.assertIn("@keyframes bar-reveal", css)
            self.assertIn("c.assigned_users/all", js)
            self.assertIn("t.assigned_users/all", js)
            self.assertIn("Observed traffic split", js)
            self.assertIn('setAttribute("aria-busy","false")', js)
            self.assertIn('setAttribute("aria-expanded",String(open))', js)
            self.assertIn('ev.key==="Escape"', js)

    def test_footer_links_and_shared_health_state(self):
        with TestClient(app) as client:
            html = client.get("/").text
            js = client.get("/dashboard.js").text
            self.assertIn('class="app-footer"', html)
            self.assertIn('href="/variant-sdk.mjs" download', html)
            self.assertIn("Arghyadip Pakhira", html)
            self.assertIn("MIT License", html)
            self.assertIn('id="footer-health-title"', html)
            self.assertIn('$("footer-health-title").textContent=title', js)
            self.assertIn('$("footer-health-dot").className=state', js)
