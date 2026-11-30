"""Reduced, original fixture content with the observed public catalog shape."""

import time

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.cache import MetadataCache
from app.config import Settings
from app.errors import ProviderError, SourceNotFound
from app.http import SourceHttpClient
from app.models import SearchRequest
from app.sources.babil import ASSET, SITE, BabilSource, parse_book, provider_id
from tests.conftest import make_source_transport
from tests.test_epub_editor import HEADERS, PNG

UUID = "5d78b350-0f66-48a9-a41a-4baeac2f2ca4"
ID = provider_id(UUID)
RECORD = {
    "id": UUID,
    "title": "Künye Deneme",
    "slug": "kunye-deneme",
    "isbn": "9786255539007",
    "authors": [{"name": "Deneme Yazar"}],
    "translators": [{"name": "Deneme Çevirmen"}],
    "publisher": {"name": "Deneme Yayınları"},
    "description": "<p>Önizleme için özgün deneme açıklaması.</p>",
    "aiSummary": "BU ALAN KULLANILMAMALI",
    "language": "tur",
    "pageCount": 424,
    "publicationYear": 2025,
    "seriesList": [{"name": "Deneme Serisi"}],
    "coverUrl": "/bucket/bookCovers/download/catalog%2Fbook-covers%2Fdemo.jpg",
}


def babil_response(request):
    if request.url.path == "/robots.txt":
        return httpx.Response(200, text="User-agent: *\nAllow: /\nDisallow: /ara?\n")
    if request.url.path == "/catalog-api/storefront-books":
        term = request.url.params.get("keyword", "")
        data = [] if term == "missing" else [RECORD]
        return httpx.Response(200, json={"data": data, "paging": {"totalCount": len(data)}})
    if request.url.path == "/catalog-api/books/" + UUID:
        return httpx.Response(200, json=RECORD)
    if request.url.path.startswith("/catalog-api/bucket/"):
        return httpx.Response(200, content=PNG, headers={"content-type": "image/png"})
    return httpx.Response(404)


def test_babil_mapping_stable_id_and_real_description():
    book = parse_book(RECORD)
    assert len(book.providerId) == 28
    assert book.providerId == ID
    assert book.description == "Önizleme için özgün deneme açıklaması."
    assert book.languageCode == "tr" and book.pages == 424
    assert book.translators == ["Deneme Çevirmen"]
    assert book.authors == ["Deneme Yazar"]
    assert book.series[0].series == "Deneme Serisi" and book.series[0].sequence == ""
    assert book.cover == SITE + ASSET + "demo.jpg"


def test_web_and_bookorbit_babil_and_cold_lookup():
    fallback, _ = make_source_transport()
    calls = []

    def handle(request):
        calls.append(request)
        return (
            babil_response(request)
            if request.url.host == "babil.com"
            else fallback.handle_request(request)
        )

    settings = Settings(_env_file=None, source_interval_seconds=0)
    transport = httpx.MockTransport(handle)
    with TestClient(create_app(settings, transport)) as client:
        params = {"source": "babil", "isbn": RECORD["isbn"]}
        result = client.get("/web/search", params=params, headers=HEADERS)
        assert result.status_code == 200 and result.json()["matches"][0]["providerId"] == ID
        assert not result.json()["partial"]
        combined = client.get("/search", params={"isbn": RECORD["isbn"]}).json()
        assert ID in [book["providerId"] for book in combined["matches"]]
        cover = client.get("/web/cover/" + ID, headers=HEADERS)
        assert cover.status_code == 200 and cover.content == PNG
        assert (
            client.get(
                "/web/search", params={"source": "babil", "isbn": "9786052957929"}, headers=HEADERS
            ).json()["matches"]
            == []
        )
    calls.clear()
    with TestClient(create_app(settings, transport)) as client:
        book = client.get("/book/" + ID)
        assert book.status_code == 200 and book.json()["providerId"] == ID
        assert not any(r.url.path.endswith("storefront-books") for r in calls)
        assert client.get("/book/babil:" + "_" * 22).status_code == 404
    assert not any(r.url.path == "/ara" for r in calls)


async def test_babil_untrusted_id_mismatch_and_deadline():
    settings = Settings(_env_file=None, source_interval_seconds=0)
    cache = MetadataCache(102400, 60, 60)
    async with httpx.AsyncClient(transport=httpx.MockTransport(babil_response)) as client:
        source = BabilSource(SourceHttpClient(settings, client, SITE, json_data=True), cache)
        with pytest.raises(SourceNotFound):
            await source.lookup("bad")
        with pytest.raises(ProviderError, match="search_deadline_exceeded"):
            await source.search(SearchRequest(query="Test"), time.monotonic() - 1)


@pytest.mark.parametrize(
    "target",
    [
        "https://evil.invalid/catalog/book-covers/demo.jpg",
        "https://babil.com/some-unrelated-path",
        "https://mindbricks-babil-eu.s3.eu-central-1.amazonaws.com/private/demo.jpg",
        "http://mindbricks-babil-eu.s3.eu-central-1.amazonaws.com/catalog/book-covers/demo.jpg",
    ],
)
async def test_babil_cover_redirects_are_narrowly_bounded(target):
    calls = []

    def handle(request):
        calls.append(request)
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(302, headers={"location": target})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        source = SourceHttpClient(
            Settings(_env_file=None, source_interval_seconds=0), client, SITE, images=True
        )
        with pytest.raises(ProviderError, match="unsafe_source_url"):
            await source.get(SITE + ASSET + "demo.jpg")
    assert len(calls) == 2


@pytest.mark.parametrize(
    "data", [None, [], {**RECORD, "authors": ["bad"]}, {**RECORD, "publisher": "bad"}]
)
def test_changed_catalog_shape_is_a_source_error(data):
    with pytest.raises(ProviderError, match="source_book_markup_changed"):
        parse_book(data)


async def test_babil_signed_cover_is_not_exposed_as_metadata():
    def handle(request):
        if request.url.host == "mindbricks-babil-eu.s3.eu-central-1.amazonaws.com":
            return httpx.Response(200, content=PNG, headers={"content-type": "image/png"})
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(
            302,
            headers={
                "location": "https://mindbricks-babil-eu.s3.eu-central-1.amazonaws.com/catalog/book-covers/demo.jpg?signature=fixture"
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        source = SourceHttpClient(
            Settings(_env_file=None, source_interval_seconds=0), client, SITE, images=True
        )
        assert await source.get(parse_book(RECORD).cover) == PNG
    assert "signature" not in parse_book(RECORD).cover
