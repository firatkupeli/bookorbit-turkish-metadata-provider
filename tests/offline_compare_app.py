"""Preview verification only: synthetic Kitapsec, reduced Kitapyurdu, generated covers."""

import httpx

from app.api import create_app
from app.config import Settings
from tests.conftest import make_source_transport
from tests.offline_web_app import fixture_cover
from tests.test_kitapsec import book_html, search_html
from tests.test_manual_cover import cover_image

original, _ = make_source_transport()


def handle(request):
    host, path = request.url.host, request.url.path
    if path == "/robots.txt":
        return httpx.Response(200, text="User-agent: *\nAllow: /\n")
    if host == "img.kitapyurdu.com":
        return httpx.Response(200, content=fixture_cover(), headers={"content-type": "image/png"})
    if host == "cdn.kitapsec.com":
        return httpx.Response(200, content=cover_image(), headers={"content-type": "image/jpeg"})
    if host == "www.kitapsec.com":
        body = search_html() if path == "/Arama/index.php" else book_html()
        return httpx.Response(200, text=body, headers={"content-type": "text/html; charset=utf-8"})
    if host == "www.kitapyurdu.com":
        return original.handle_request(request)
    raise AssertionError("Disabled or unknown source requested")


app = create_app(Settings(_env_file=None, source_interval_seconds=0), httpx.MockTransport(handle))
