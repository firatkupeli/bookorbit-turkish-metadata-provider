from http import HTTPStatus

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.config import Settings
from tests.test_epub_editor import HEADERS

ORIGINAL = "9786255539007"
FOUND = "9786051981482"
ID = "openlibrary:OL32201640M"


def search_response():
    return {
        "docs": [
            {
                "title": "The Silent Patient",
                "author_name": ["Alex Michaelides"],
                "isbn": [ORIGINAL],
                "language": ["eng"],
                "editions": {
                    "docs": [
                        {
                            "key": "/books/OL32201640M",
                            "title": "Sessiz Hasta",
                            "isbn": [FOUND, "6051981489"],
                            "publisher": ["Domingo"],
                            "publish_date": ["Apr 13, 2021"],
                            "language": ["tur"],
                            "cover_i": 12345,
                        }
                    ]
                },
            }
        ]
    }


def test_openlibrary_exact_uses_edition_fields_and_is_web_only():
    calls = []

    def handle(req):
        calls.append(req)
        if req.url.host == "openlibrary.org":
            assert req.url.path == "/search.json"
            assert req.url.params["q"] == f"isbn:{FOUND} OR isbn:6051981489"
            assert req.headers["accept"] == "application/json"
            return httpx.Response(200, json=search_response())
        if req.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        if req.url.host == "www.kitapsec.com":
            return httpx.Response(
                200,
                text='<div class="Ks_UyariDiv">Sonuç bulunamadı..</div>',
                headers={"content-type": "text/html"},
            )
        return httpx.Response(
            200, text='<div class="product-list"></div>', headers={"content-type": "text/html"}
        )

    app = create_app(
        Settings(_env_file=None, source_interval_seconds=0), httpx.MockTransport(handle)
    )
    with TestClient(app) as api:
        params = {"source": "openlibrary", "isbn": "6051981489"}
        result = api.get("/web/search", params=params, headers=HEADERS)
        assert result.status_code == HTTPStatus.OK, result.text
        assert result.headers["X-Isbn-Matches"] == ID
        assert result.json()["matches"] == [
            {
                "providerId": ID,
                "title": "Sessiz Hasta",
                "mediaType": "book",
                "authors": ["Alex Michaelides"],
                "publisher": "Domingo",
                "publishedYear": "2021",
                "languageCode": "tr",
                "isbn13": FOUND,
                "isbn10": "6051981489",
                "url": "https://openlibrary.org/books/OL32201640M",
                "translators": [],
                "series": [],
            }
        ]
        assert api.get("/web/search", params=params, headers=HEADERS).json() == result.json()
        assert len(calls) == 1
        assert api.get("/book/" + ID).status_code == HTTPStatus.NOT_FOUND
        assert api.get("/web/cover/" + ID, headers=HEADERS).status_code == HTTPStatus.NOT_FOUND
        assert api.get("/provider/info").json()["key"] == "turkish-metadata"
        api.get("/search", params={"isbn": FOUND})
        api.get("/web/search", params={"isbn": FOUND, "source": "auto"}, headers=HEADERS)
        assert sum(req.url.host == "openlibrary.org" for req in calls) == 1


def test_isbn_from_work_is_not_exact_and_falls_back_to_an_alternative_edition():
    queries = []

    def handle(req):
        assert req.url.host == "openlibrary.org"
        queries.append(req.url.params)
        return httpx.Response(200, json=search_response())

    app = create_app(
        Settings(_env_file=None, source_interval_seconds=0), httpx.MockTransport(handle)
    )
    with TestClient(app) as api:
        result = api.get(
            "/web/search",
            params={
                "source": "openlibrary",
                "isbn": ORIGINAL,
                "query": "Sessiz Hasta",
                "author": "Alex Michaelides",
            },
            headers=HEADERS,
        )
        assert result.status_code == HTTPStatus.OK, result.text
        assert result.headers["X-Search-Mode"] == "alternatives"
        assert result.headers["X-Isbn-Matches"] == ""
        assert result.headers["X-Alternative-Editions"] == ID
        assert result.json()["matches"][0]["isbn13"] == FOUND
    assert queries[0]["q"] == "isbn:" + ORIGINAL
    assert queries[1]["q"] == '"Sessiz Hasta" AND author:"Alex Michaelides"'
    assert {"key", "editions", "editions.isbn"} <= set(queries[1]["fields"].split(","))


@pytest.mark.parametrize(
    ("upstream", "status", "code"),
    [
        (httpx.Response(302, headers={"location": "/unrelated"}), 502, "invalid_source_redirect"),
        (httpx.Response(200, json={"unexpected": []}), 502, "source_search_markup_changed"),
        (httpx.Response(429, headers={"retry-after": "10"}), 429, "source_rate_limited"),
    ],
)
def test_openlibrary_preserves_upstream_errors_without_retry(upstream, status, code):
    calls = []

    def handle(req):
        calls.append(req.url)
        return upstream

    with TestClient(create_app(Settings(_env_file=None), httpx.MockTransport(handle))) as api:
        result = api.get(
            "/web/search",
            params={
                "source": "openlibrary",
                "isbn": FOUND,
                "query": "Sessiz Hasta",
                "author": "Alex Michaelides",
            },
            headers=HEADERS,
        )
        assert (result.status_code, result.json()["error"]) == (status, code)
        assert len(calls) == 1
