"""Synthetic HTML matching the observed public markup; no copied book content."""

import asyncio
import json
import time

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.cache import MetadataCache
from app.config import Settings
from app.epub import EpubDocument
from app.errors import ProviderError, SourceNotFound
from app.http import SourceHttpClient
from app.models import SearchRequest
from app.sources.kitapsec import CDN, SITE, KitapsecSource, candidates, clean_url, parse_book
from tests.test_epub_editor import HEADERS, make_epub
from tests.test_manual_cover import cover_image
from tests.test_multi_source import PARAMS, both_transport

ISBN = "9786255539007"
BOOK_URL = SITE + "/Products/Deneme-Yayinlari-955487.html"
COVER_URL = CDN + "/image/urun/2026/10/14/1791958270.jpg"
EMPTY = '<div class="Ks_UyariDiv">Sonuç bulunamadı..</div>'


def search_html(url=BOOK_URL, isbn=ISBN):
    return (
        '<div class="Ks_ContentUrunList urunListeleDiv"><div class="Ks_UrunSatir">'
        f'<meta itemprop="sku" content="{isbn}">'
        f'<a class="text" href="{url}">Çığlık Deneme Yayınları</a></div></div>'
    )


def book_html(isbn=ISBN, url=BOOK_URL, author="İpek Şahin", cover=COVER_URL):
    fields = {
        "ISBN / BARKOD": isbn,
        "Yayınevi / Marka": "Deneme Yayınları",
        "Yazar": f'<a href="/Yazar/Ipek-Sahin/">{author}</a>',
        "Sayfa Sayısı": "424",
    }
    details = "".join(
        f'<div class="baslikText">{key}</div><div class="nokta">:</div>'
        f'<div class="sonucText">{value}</div>'
        for key, value in fields.items()
    )
    return (
        f'<link rel="canonical" href="{url}">'
        '<div class="dty_SagBlok"><h1>Çığlık Deneme Yayınları</h1>'
        f'<div class="detayBilgiDivIc">{details}</div></div>'
        '<div id="tab1"><h2>Çığlık Deneme Yayınları</h2>'
        "<p>Özgün deneme açıklaması.</p><p>İkinci paragraf.</p><script>bad()</script></div>"
        f'<div id="dtyResimlerIc"><a class="lightbox" href="{cover}">Kapak</a></div>'
    )


def transport_for(*, robots=200, search=200, product=200, cdn_robots=404, cdn_body=None):
    calls = []

    async def handle(request):
        calls.append(request)
        if request.url.host not in ("www.kitapsec.com", "cdn.kitapsec.com"):
            return httpx.Response(403)
        if request.url.host == "babil.com" and request.url.path == "/catalog-api/storefront-books":
            return httpx.Response(200, json={"data": []})
        if request.url.path == "/robots.txt":
            status = cdn_robots if request.url.host == "cdn.kitapsec.com" else robots
            body = cdn_body or "User-agent: *\nAllow: /\n"
            return httpx.Response(status, text=body)
        if request.url.host == "cdn.kitapsec.com":
            return httpx.Response(
                200, content=cover_image(), headers={"content-type": "image/jpeg"}
            )
        if request.url.path == "/Arama/index.php":
            return httpx.Response(
                search, text=search_html(), headers={"content-type": "text/html; charset=utf-8"}
            )
        if str(request.url) == BOOK_URL:
            return httpx.Response(
                product,
                content=book_html().encode("windows-1254"),
                headers={"content-type": "text/html; charset=windows-1254"},
            )
        return httpx.Response(404)

    return httpx.MockTransport(handle), calls


def test_fields_turkish_text_plain_description_and_missing_fields():
    book = parse_book(book_html(), BOOK_URL)
    assert book.title == "Çığlık" and book.authors == ["İpek Şahin"]
    assert book.publisher == "Deneme Yayınları" and book.pages == 424
    assert book.providerId == "kitapsec:" + ISBN and book.isbn13 == ISBN
    assert book.description == "Özgün deneme açıklaması.\n\nİkinci paragraf."
    assert book.cover == COVER_URL and book.url == BOOK_URL
    assert book.languageCode is None and book.publishedDate is None and not book.translators
    assert parse_book(book_html(isbn="not-an-isbn"), BOOK_URL) is None


@pytest.mark.parametrize(
    "url",
    [
        "http://www.kitapsec.com/Products/test-1.html",
        "https://evil.example/Products/test-1.html",
        "https://www.kitapsec.com.evil.example/Products/test-1.html",
        "/Products/Deneme/",
        "https://www.kitapsec.com:443/Products/test-1.html",
    ],
)
def test_candidate_urls_cannot_escape_source(url):
    assert clean_url(url) is None


def test_identity_and_missing_markup_are_not_silently_accepted():
    with pytest.raises(ProviderError, match="identity_mismatch"):
        parse_book(book_html(url=BOOK_URL.replace("955487", "1")), BOOK_URL)
    with pytest.raises(ProviderError, match="markup_changed"):
        candidates("<html>Challenge</html>")
    assert candidates(EMPTY) == []
    assert len(candidates('<div class="Ks_ContentUrunList"></div>' + search_html())) == 1
    assert parse_book(book_html(cover="https://evil.example/x.jpg"), BOOK_URL).cover is None


async def test_exact_isbn_wrong_author_and_invalid_saved_id():
    transport, calls = transport_for()
    settings = Settings(_env_file=None, source_interval_seconds=0)
    async with httpx.AsyncClient(transport=transport) as client:
        source = KitapsecSource(
            SourceHttpClient(settings, client, site=SITE, text_encoding="windows-1254"),
            MetadataCache(1000000, 60, 60),
        )
        found = await source.search(SearchRequest(isbn=ISBN), time.monotonic() + 2)
        assert found.matches[0].title == "Çığlık"
        assert not (
            await source.search(SearchRequest(isbn="9786052957929"), time.monotonic() + 2)
        ).matches
        assert not (
            await source.search(
                SearchRequest(query="Çığlık", author="Başka Yazar"), time.monotonic() + 2
            )
        ).matches
        assert any(b"a=%C7%FD%F0l%FDk" in request.url.raw_path for request in calls)
        before = len(calls)
        with pytest.raises(SourceNotFound):
            await source.lookup("955487")
        assert len(calls) == before


def test_web_combined_search_cold_restart_lookup_and_cover_export():
    settings = Settings(_env_file=None, source_interval_seconds=0)
    transport, calls = transport_for()
    with TestClient(create_app(settings, transport)) as api:
        params = {"source": "kitapsec", "isbn": ISBN}
        single = api.get("/web/search", params=params, headers=HEADERS)
        assert single.status_code == 200, single.text
        assert single.json()["partial"] is False
        assert {r.url.host for r in calls} == {"www.kitapsec.com"}
        book = single.json()["matches"][0]
        combined = api.get("/search", params={"isbn": ISBN})
        assert combined.status_code == 200, combined.text
        assert combined.json()["matches"] == [book] and combined.json()["partial"]
        assert api.get("/provider/info").json()["key"] == "turkish-metadata"
        assert (
            api.get("/web/search", params={"source": "all", "isbn": ISBN}, headers=HEADERS).json()
            == combined.json()
        )
        image = api.get("/web/cover/" + book["providerId"], headers=HEADERS)
        assert image.status_code == 200, image.text
        assert image.headers["x-image-width"] == "120"
        original = make_epub()
        read = api.post("/web/epub/read", files={"file": ("test.epub", original)}, headers=HEADERS)
        options = {
            "metadata": {**read.json()["metadata"], "title": book["title"]},
            "cover_provider_id": book["providerId"],
            "expected_cover_sha256": image.headers["x-cover-sha256"],
        }
        exported = api.post(
            "/web/epub/export",
            files={"file": ("test.epub", original)},
            data={"options": json.dumps(options)},
            headers=HEADERS,
        )
        assert exported.status_code == 200, exported.text
        with EpubDocument(exported.content) as epub:
            assert epub.metadata_dict()["title"] == book["title"]
            assert epub.cover_data() == image.content
    fresh, requests = transport_for()
    with TestClient(create_app(settings, fresh)) as restarted:
        lookup = restarted.get("/book/" + book["providerId"])
        assert lookup.status_code == 200, lookup.text
        assert lookup.json() == book
    assert any(r.url.params.get("a") == ISBN for r in requests)


def test_active_sources_share_the_default_bookorbit_result_limit():
    existing, _ = both_transport()

    async def handle(request):
        if request.url.host != "www.kitapsec.com":
            return await existing.handle_async_request(request)
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        body = (
            search_html(isbn=PARAMS["isbn"])
            if request.url.path == "/Arama/index.php"
            else book_html(isbn=PARAMS["isbn"], author=PARAMS["author"])
        )
        return httpx.Response(200, text=body, headers={"content-type": "text/html; charset=utf-8"})

    with TestClient(
        create_app(Settings(_env_file=None, source_interval_seconds=0), httpx.MockTransport(handle))
    ) as api:
        result = api.get("/search", params=PARAMS)
        assert result.status_code == 200, result.text
        assert result.json()["partial"] is False
        assert [book["providerId"] for book in result.json()["matches"]] == [
            "kitapyurdu:51855",
            "kitapsec:" + PARAMS["isbn"],
        ]


@pytest.mark.parametrize("status", [401, 403, 429, 500, 503])
def test_cdn_errors_do_not_turn_into_permission(status):
    transport, calls = transport_for(cdn_robots=status)
    with TestClient(
        create_app(Settings(_env_file=None, source_interval_seconds=0), transport)
    ) as api:
        response = api.get("/web/cover/kitapsec:" + ISBN, headers=HEADERS)
        assert response.status_code in (429, 503), response.text
    assert not any(r.url.host == "cdn.kitapsec.com" and r.url.path != "/robots.txt" for r in calls)


def test_explicit_cdn_disallow_is_respected():
    transport, calls = transport_for(cdn_robots=200, cdn_body="User-agent: *\nDisallow: /image/\n")
    with TestClient(
        create_app(Settings(_env_file=None, source_interval_seconds=0), transport)
    ) as api:
        assert api.get("/web/cover/kitapsec:" + ISBN, headers=HEADERS).status_code == 503
    assert not any(r.url.host == "cdn.kitapsec.com" and r.url.path != "/robots.txt" for r in calls)


async def test_encoding_fallback_and_utf8_header_both_preserve_turkish():
    for charset in ("windows-1254", "utf-8", None):

        def handle(request, charset=charset):
            if request.url.path == "/robots.txt":
                return httpx.Response(200, text="User-agent: *\nAllow: /\n")
            content_type = "text/html" + ("; charset=" + charset if charset else "")
            return httpx.Response(
                200,
                content="Çığlık İpek Şahin".encode(charset or "windows-1254"),
                headers={"content-type": content_type},
            )

        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            source = SourceHttpClient(
                Settings(_env_file=None, source_interval_seconds=0),
                client,
                site=SITE,
                text_encoding="windows-1254",
            )
            assert await source.get(BOOK_URL) == "Çığlık İpek Şahin"


def test_partial_progress_survives_slow_second_product():
    original, _ = transport_for()

    async def handle(request):
        if request.url.path == "/Arama/index.php":
            return httpx.Response(
                200,
                text=search_html().removesuffix("</div>")
                + search_html(BOOK_URL.replace("955487", "2")).removeprefix(
                    '<div class="Ks_ContentUrunList urunListeleDiv">'
                ),
                headers={"content-type": "text/html; charset=utf-8"},
            )
        if request.url.path.endswith("-2.html"):
            await asyncio.sleep(2)
        return await original.handle_async_request(request)

    with TestClient(
        create_app(
            Settings(_env_file=None, source_interval_seconds=0, deadline_seconds=0.1),
            httpx.MockTransport(handle),
        )
    ) as api:
        result = api.get(
            "/web/search", params={"source": "kitapsec", "query": "Çığlık"}, headers=HEADERS
        )
        assert result.status_code == 200, result.text
        assert len(result.json()["matches"]) == 1 and result.json()["partial"]
