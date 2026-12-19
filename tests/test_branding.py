"""Ensure the website and repository use the same Variant logo."""
from pathlib import Path
import unittest

from fastapi.testclient import TestClient
from api.main import app


class BrandingTests(unittest.TestCase):
    def test_logo_and_favicon(self):
        client = TestClient(app)
        logo = (Path(__file__).resolve().parents[1] / "docs" / "variant-logo.png").read_bytes()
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
