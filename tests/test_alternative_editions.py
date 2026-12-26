import asyncio
import time

import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.config import Settings
from app.errors import ProviderError
from app.models import Book, SearchRequest, SearchResult
from app.web_search import same_work_candidate, search_editions
from tests.test_epub_editor import HEADERS
from tests.test_search_identity import identity_transport

ORIGINAL = "9786255539007"
ALTERNATIVE = "9786052957929"


def book(**updates):
    return Book(
        **{
            "providerId": "kitapyurdu:711075",
            "title": "Şehit!",
            "authors": ["Kaveh Akbar"],
            "isbn13": ALTERNATIVE,
            "url": "https://www.kitapyurdu.com/kitap/sehit/711075.html",
            **updates,
        }
    )


@pytest.mark.parametrize("source", ["kitapyurdu", "auto", "all"])
def test_web_suggests_other_edition_but_public_isbn_contract_stays_strict(source):
    transport, _ = identity_transport(wrong_isbn=True)
    with TestClient(
        create_app(Settings(_env_file=None, source_interval_seconds=0), transport)
    ) as api:
        params = {"source": source, "query": "Şehit!", "author": "Kaveh Akbar", "isbn": ORIGINAL}
        response = api.get("/web/search", params=params, headers=HEADERS)
        assert response.status_code == 200, response.text
        assert response.headers["x-search-mode"] == "alternatives"
        assert response.headers["x-isbn-matches"] == ""
        assert response.headers["x-alternative-editions"] == "kitapyurdu:711075"
        assert response.headers["x-requested-isbn"] == ORIGINAL
        assert response.json()["matches"][0]["isbn13"] == ALTERNATIVE
        assert api.get("/search", params=params).json()["matches"] == []


@pytest.mark.parametrize("overrides", [{"author": "Orhan Pamuk"}, {"query": "Başka Kitap"}])
def test_another_author_or_unrelated_title_is_not_an_alternative(overrides):
    transport, _ = identity_transport(wrong_isbn=True)
    with TestClient(
        create_app(Settings(_env_file=None, source_interval_seconds=0), transport)
    ) as api:
        response = api.get(
            "/web/search",
            headers=HEADERS,
            params={
                "source": "kitapyurdu",
                "query": "Şehit!",
                "author": "Kaveh Akbar",
                "isbn": ORIGINAL,
                **overrides,
            },
        )
        assert response.status_code == 200
        assert response.json()["matches"] == []


class Service:
    def __init__(self, responder):
        self.calls = []
        self.responder = responder

    async def search(self, request, *, deadline):
        self.calls.append((request, deadline))
        return await self.responder(request, deadline)


def request(**updates):
    return SearchRequest(query="Şehit!", author="Kaveh Akbar", isbn=ORIGINAL, **updates)


@pytest.mark.asyncio
async def test_exact_isbn_wins_without_an_extra_text_search():
    async def respond(_request, _deadline):
        return SearchResult(matches=[book(isbn13=ORIGINAL)])

    source = Service(respond)
    result, _, exact, alternatives, mode = await search_editions(
        {"kitapyurdu": source}, request(), "kitapyurdu", 1
    )
    assert result.matches and mode == "isbn" and exact == [book().providerId]
    assert alternatives == [] and len(source.calls) == 1


@pytest.mark.asyncio
async def test_auto_continues_past_unrelated_candidates_in_text_fallback():
    async def wrong(params, _deadline):
        return SearchResult(matches=[] if params.isbn else [book(title="Başka roman")])

    async def correct(params, _deadline):
        return SearchResult(
            matches=[] if params.isbn else [book(providerId="kitapsec:" + ALTERNATIVE)]
        )

    sources = {"kitapyurdu": Service(wrong), "kitapsec": Service(correct)}
    result, searched, exact, alternatives, _ = await search_editions(sources, request(), "auto", 1)
    assert [b.providerId for b in result.matches] == ["kitapsec:" + ALTERNATIVE]
    assert searched == ["kitapyurdu", "kitapsec"] and exact == []
    assert alternatives == ["kitapsec:" + ALTERNATIVE]


@pytest.mark.asyncio
async def test_denied_source_is_not_retried_as_a_title_search():
    async def denied(_params, _deadline):
        raise ProviderError("source_access_refused", 502)

    async def available(params, _deadline):
        return SearchResult(
            matches=[] if params.isbn else [book(providerId="kitapsec:" + ALTERNATIVE)]
        )

    sources = {"kitapyurdu": Service(denied), "kitapsec": Service(available)}
    result, _, _, alternatives, _ = await search_editions(sources, request(), "auto", 1)
    assert result.partial and alternatives
    assert len(sources["kitapyurdu"].calls) == 1


@pytest.mark.asyncio
async def test_fallback_uses_the_same_deadline_and_is_time_bounded():
    async def slow(params, deadline):
        if params.isbn:
            await asyncio.sleep(0.015)
            return SearchResult()
        async with asyncio.timeout_at(deadline):
            await asyncio.sleep(1)
        return SearchResult()

    source = Service(slow)
    started = time.monotonic()
    with pytest.raises(ProviderError, match="search_deadline_exceeded"):
        await search_editions({"kitapyurdu": source}, request(), "kitapyurdu", 0.05)
    assert time.monotonic() - started < 0.3
    assert len(source.calls) == 2 and source.calls[0][1] == source.calls[1][1]


def test_publisher_suffix_and_turkish_punctuation_are_supported():
    assert same_work_candidate(
        book(title="Şehit! Holden Kitap", publisher="Holden Kitap"), request()
    )
    assert not same_work_candidate(book(authors=["Kaveh Başka"]), request())


@pytest.mark.asyncio
async def test_missing_author_does_not_trigger_broad_edition_suggestions():
    async def empty(_params, _deadline):
        return SearchResult()

    source = Service(empty)
    await search_editions(
        {"kitapyurdu": source}, SearchRequest(query="Şehit!", isbn=ORIGINAL), "kitapyurdu", 1
    )
    assert len(source.calls) == 1
