import json
from urllib.parse import unquote

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.config import Settings
from app.epub import book_filename
from tests.test_epub_editor import HEADERS, make_epub
from tests.test_multi_source import IDS, PARAMS, both_transport


@pytest.mark.parametrize(
    ("blocked", "visited", "expected", "partial"),
    [
        (set(), ["kitapyurdu"], IDS[:1], False),
        ({"www.kitapyurdu.com"}, ["kitapyurdu", "kitapsec"], IDS[1:], True),
        ({"www.kitapyurdu.com", "www.kitapsec.com"}, ["kitapyurdu", "kitapsec"], [], True),
    ],
)
def test_auto_fallback_order_and_isbn(blocked, visited, expected, partial):
    transport, calls = both_transport(blocked)
    with TestClient(
        create_app(Settings(_env_file=None, source_interval_seconds=0), transport)
    ) as api:
        result = api.get("/web/search", params=PARAMS, headers=HEADERS)
        assert result.status_code == 200
        assert result.headers["x-searched-sources"].split(",") == visited
        assert result.headers["x-isbn-matches"] == ",".join(expected)
        assert [book["providerId"] for book in result.json()["matches"]] == expected
        assert result.json()["partial"] == partial
        assert list(dict.fromkeys(r.url.host for r in calls)) == [f"www.{s}.com" for s in visited]


def test_auto_continues_after_clean_miss_without_calling_removed_source():
    from tests.conftest import FIXTURES

    transport, calls = both_transport()

    async def handle(request):
        if request.url.host == "www.kitapyurdu.com" and request.url.params.get("filter_name"):
            return httpx.Response(
                200,
                text=(FIXTURES / "search-empty.html").read_text("utf-8"),
                headers={"content-type": "text/html"},
            )
        return await transport.handle_async_request(request)

    with TestClient(
        create_app(Settings(_env_file=None, source_interval_seconds=0), httpx.MockTransport(handle))
    ) as api:
        result = api.get("/web/search", params=PARAMS, headers=HEADERS)
        assert result.json()["matches"][0]["providerId"] == IDS[1]
        assert not result.json()["partial"]
        assert result.headers["x-searched-sources"] == "kitapyurdu,kitapsec"
        assert (
            api.get(
                "/web/search", params={"source": "babil", "query": "a"}, headers=HEADERS
            ).status_code
            == 400
        )
        assert api.get("/book/babil:legacy").status_code == 404
        assert all(r.url.host != "babil.com" for r in calls)


def test_text_only_result_has_no_isbn_badge(client):
    api, _ = client
    answer = api.get("/web/search", params={"query": PARAMS["query"]}, headers=HEADERS)
    assert answer.json()["matches"]
    assert answer.headers["x-isbn-matches"] == ""


@pytest.mark.parametrize(
    ("name", "kepub", "expected"),
    [
        ("Sessiz Hasta.epub", False, "Sessiz Hasta-kunye.epub"),
        ("Sessiz Hasta.EPUB", True, "Sessiz Hasta-kunye.kepub.epub"),
        ("Çığlık (2)-kunye.KEPUB.EPUB", True, "Çığlık (2)-kunye.kepub.epub"),
        ("../Seri 1.5.kepub", True, "Seri 1.5-kunye.kepub.epub"),
        ("C:/fakepath/kitap-kunye-kunye.epub", False, "kitap-kunye.epub"),
    ],
)
def test_edited_filename(name, kepub, expected):
    assert book_filename(name, is_kepub=kepub, edited=True) == expected


def test_export_uses_upload_name_even_after_title_edit(client):
    api, _ = client
    payload = make_epub()
    file = {"file": ("Çığlık (Baskı 2)-kunye.EPUB", payload)}
    meta = api.post("/web/epub/read", files=file, headers=HEADERS).json()["metadata"]
    meta["title"] = "Elle değiştirildi"
    result = api.post(
        "/web/epub/export",
        files=file,
        headers=HEADERS,
        data={"options": json.dumps({"metadata": meta})},
    )
    assert result.status_code == 200
    assert unquote(result.headers["content-disposition"]).endswith("Çığlık (Baskı 2)-kunye.epub")
