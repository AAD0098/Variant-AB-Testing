"""Ensure the website and repository use the same Variant logo."""
from pathlib import Path
import unittest

from fastapi.testclient import TestClient
from api.assets.google_logo import GOOGLE_G_PNG
from api.main import app


class BrandingTests(unittest.TestCase):
    def test_logo_and_favicon(self):
        client = TestClient(app)
        logo = (Path(__file__).resolve().parents[2] / "docs" / "variant-logo.png").read_bytes()
        self.assertTrue(logo.startswith(b"\x89PNG\r\n\x1a\n"))
        for path in ("/variant-logo.png", "/favicon.ico"):
            with self.subTest(path=path):
                response = client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["content-type"], "image/png")
                self.assertEqual(response.content, logo)
        html = client.get("/").text
        self.assertIn('rel="icon" type="image/png"', html)
        self.assertEqual(html.count('class="brandmark" src="/variant-logo.png"'), 2)

    def test_google_logo_is_bundled_and_decorative(self):
        with TestClient(app) as client:
            logo = client.get("/google-g.png")
            self.assertEqual(logo.status_code, 200)
            self.assertEqual(logo.headers["content-type"], "image/png")
            self.assertEqual(logo.headers["x-content-type-options"], "nosniff")
            self.assertEqual(logo.content, GOOGLE_G_PNG)
            self.assertTrue(logo.content.startswith(b"\x89PNG\r\n\x1a\n"))
            html = client.get("/").text
            self.assertIn('id="google-sign-in" class="btn google-sign-in hidden"', html)
            self.assertIn('src="/google-g.png" class="google-mark" alt=""', html)
            self.assertIn('<span>Sign in with Google</span>', html)
            self.assertIn('img-src \'self\' data:', client.get("/").headers["content-security-policy"])
