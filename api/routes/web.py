"""Dashboard, branding and downloadable SDK responses."""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse, Response

from api.ui import HTML, CSS, JS
from api.assets.variant_logo import LOGO_PNG
from api.assets.google_logo import GOOGLE_G_PNG

router = APIRouter()


@router.get("/", include_in_schema=False)
def home():
    return HTMLResponse(HTML, headers={"Cache-Control":"no-store","Content-Security-Policy":
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
        "X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer"})


@router.get("/variant-logo.png", include_in_schema=False)
@router.get("/favicon.ico", include_in_schema=False)
def variant_logo():
    return Response(LOGO_PNG, media_type="image/png", headers={
        "Cache-Control":"public, max-age=86400", "X-Content-Type-Options":"nosniff"
    })


@router.get("/google-g.png", include_in_schema=False)
def google_signin_logo():
    return Response(GOOGLE_G_PNG, media_type="image/png", headers={
        "Cache-Control":"public, max-age=86400", "X-Content-Type-Options":"nosniff"
    })


@router.get("/dashboard.css", include_in_schema=False)
def dashboard_css():
    return Response(CSS, media_type="text/css", headers={"X-Content-Type-Options":"nosniff"})


@router.get("/dashboard.js", include_in_schema=False)
def dashboard_js():
    return Response(JS, media_type="application/javascript", headers={"X-Content-Type-Options":"nosniff"})


@router.get("/variant-sdk.mjs", include_in_schema=False)
def sdk_download():
    from api.assets.sdk import SDK
    return Response(SDK.lstrip("\n"),media_type="application/javascript",
                    headers={"Content-Disposition":"attachment; filename=variant-sdk.mjs",
                             "X-Content-Type-Options":"nosniff","Cache-Control":"public, max-age=300"})
