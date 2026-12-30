"""Open Library's documented, web-only edition search."""

import asyncio
import json
import re
from urllib.parse import urlencode

from app.errors import ProviderError
from app.models import Book, SearchRequest, SearchResult
from app.text import author_matches, isbn13, normalize_isbn, normalize_text

SITE = "https://openlibrary.org"
SEARCH_PATH = "/search.json"
EDITION_PATH = re.compile(r"/books/(OL[1-9][0-9]{0,11}M)")
FIELDS = ",".join(
    (
        "key",
        "title",
        "author_name",
        "editions",
        "editions.key",
        "editions.title",
        "editions.isbn",
        "editions.publisher",
        "editions.publish_date",
        "editions.language",
    )
)


def strings(value):
    if not isinstance(value, list):
        return []
    return [
        text[:1000]
        for item in value[:30]
        if isinstance(item, str) and (text := normalize_text(item))
    ]


def edition_book(edition, authors, target):
    if not isinstance(edition, dict):
        return None
    path = edition.get("key")
    edition_id = EDITION_PATH.fullmatch(path) if isinstance(path, str) else None
    title = edition.get("title")
    if not edition_id or not isinstance(title, str) or not (title := normalize_text(title)):
        return None
    numbers = [n for value in strings(edition.get("isbn")) if (n := normalize_isbn(value))]
    if target and all(isbn13(n) != target for n in numbers):
        return None
    selected = target or next((n for n in numbers if len(n) == 13), None)
    if not selected and numbers:
        selected = isbn13(numbers[0])
    short_isbn = next((n for n in numbers if len(n) == 10 and isbn13(n) == selected), None)
    publishers = strings(edition.get("publisher"))
    dates = strings(edition.get("publish_date"))
    year = re.search(r"\b(?:1[0-9]{3}|20[0-9]{2})\b", dates[0]) if dates else None
    languages = strings(edition.get("language"))
    code = languages[0] if languages else ""
    language = (
        {"tur": "tr", "eng": "en"}.get(code, code)
        if re.fullmatch(r"[a-z]{2,3}", code) and code != "und"
        else None
    )
    return Book(
        providerId="openlibrary:" + edition_id[1],
        title=title[:1000],
        authors=authors,
        publisher=publishers[0] if publishers else None,
        publishedYear=year[0] if year else None,
        languageCode=language,
        isbn13=selected,
        isbn10=short_isbn,
        url=SITE + path,
    )


class OpenLibrarySource:
    key = "openlibrary"

    def __init__(self, http):
        self.http = http

    async def search(self, request: SearchRequest, deadline: float) -> SearchResult:
        params = {
            "fields": FIELDS,
            "limit": min(self.http.settings.max_results, request.limit),
            "lang": "tr",
        }
        target = isbn13(request.isbn) if request.isbn else None
        if target:
            params["q"] = " OR ".join(f"isbn:{n}" for n in dict.fromkeys([target, request.isbn]))
        else:
            terms = []
            # A free-text title also searches translated edition titles.
            for prefix, value in (("", request.query), ("author:", request.author)):
                if words := re.findall(r"[^\W_]+", value):
                    terms.append(prefix + '"' + " ".join(words) + '"')
            if not terms:
                return SearchResult()
            params["q"] = " AND ".join(terms)
        async with asyncio.timeout_at(deadline):
            raw = await self.http.get(SITE + SEARCH_PATH + "?" + urlencode(params))
        try:
            payload = json.loads(raw)
        except (ValueError, TypeError):
            raise ProviderError("source_search_markup_changed") from None
        if not isinstance(payload, dict) or not isinstance(payload.get("docs"), list):
            raise ProviderError("source_search_markup_changed")
        matches = {}
        for work in payload["docs"][: self.http.settings.max_results]:
            if not isinstance(work, dict) or not isinstance(work.get("editions"), dict):
                continue
            authors = strings(work.get("author_name"))
            if not target and request.author and not author_matches(request.author, authors):
                continue
            editions = work["editions"].get("docs")
            if isinstance(editions, list):
                for edition in editions[: self.http.settings.max_results]:
                    if book := edition_book(edition, authors, target):
                        matches.setdefault(book.providerId, book)
                    if len(matches) >= request.limit:
                        return SearchResult(matches=list(matches.values()))
        return SearchResult(matches=list(matches.values()))

    async def lookup(self, source_id: str) -> Book | None:
        # This source has no cover retrieval or public BookOrbit lookup.
        return None
