"""Babil's anonymous storefront catalog, as used by its public website."""

import asyncio
import base64
import json
import re
import time
import uuid
from urllib.parse import urlencode

from app.errors import ProviderError, SourceNotFound
from app.models import Book, SearchResult
from app.sources.kitapyurdu import request_matches
from app.text import isbn13, normalize_isbn, normalize_text, plain_text

SITE = "https://babil.com"
ASSET = "/catalog-api/bucket/bookCovers/download/catalog%2Fbook-covers%2F"


def provider_id(value):
    return "babil:" + base64.urlsafe_b64encode(uuid.UUID(value).bytes).decode().rstrip("=")


def source_uuid(value):
    if not re.fullmatch(r"[A-Za-z0-9_-]{22}", value):
        raise SourceNotFound()
    identifier = str(uuid.UUID(bytes=base64.urlsafe_b64decode(value + "==")))
    if provider_id(identifier) != "babil:" + value:
        raise SourceNotFound()
    return identifier


def parse_book(data):
    try:
        identifier = provider_id(data["id"])
        title = normalize_text(data["title"])
        slug = data["slug"]
        if not title or len(title) > 1000 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise ValueError()
        isbn = normalize_isbn(data.get("isbn") or "")
        cover = data.get("coverUrl", "") or ""
        cover = (
            SITE + "/catalog-api" + cover
            if re.fullmatch(
                r"/bucket/bookCovers/download/catalog%2[Ff]book-covers%2[Ff][\w-]+\.(?:jpg|jpeg|png)",
                cover,
            )
            else None
        )
        year = str(data.get("publicationYear") or "")
        pages = data.get("pageCount")
        series = []
        for item in data.get("seriesList") or []:
            if (
                isinstance(item, dict)
                and isinstance(item.get("name"), str)
                and item["name"].strip()
            ):
                series.append({"series": normalize_text(item["name"]), "sequence": ""})
        return Book(
            providerId=identifier,
            title=title,
            authors=[normalize_text(a["name"]) for a in data.get("authors", []) if a.get("name")],
            translators=[
                normalize_text(a["name"]) for a in data.get("translators", []) if a.get("name")
            ],
            publisher=(data.get("publisher") or {}).get("name"),
            description=plain_text(data["description"]) if data.get("description") else None,
            isbn13=isbn13(isbn) if isbn else None,
            isbn10=isbn if isbn and len(isbn) == 10 else None,
            pages=pages if type(pages) is int and 0 < pages < 100000 else None,
            publishedYear=year if re.fullmatch(r"[0-9]{4}", year) and year != "0000" else None,
            languageCode={"tur": "tr", "eng": "en"}.get(data.get("language"), data.get("language")),
            cover=cover,
            url=SITE + "/" + slug,
            series=series,
        )
    except (KeyError, TypeError, ValueError, AttributeError):
        raise ProviderError("source_book_markup_changed") from None


class BabilSource:
    key = "babil"

    def __init__(self, http, cache):
        self.http, self.cache = http, cache

    async def data(self, path):
        try:
            return json.loads(await self.http.get(SITE + path))
        except SourceNotFound:
            if path.startswith("/catalog-api/storefront-books?"):
                raise ProviderError("source_search_unavailable") from None
            raise
        except (ValueError, TypeError):
            raise ProviderError("source_book_markup_changed") from None

    async def lookup(self, source_id):
        identifier = source_uuid(source_id)
        book = parse_book(await self.data("/catalog-api/books/" + identifier))
        if book.providerId != "babil:" + source_id:
            raise ProviderError("source_book_identity_mismatch")
        self.cache.put(self.cache.books, book.providerId, book)
        return book

    async def search(self, request, deadline):
        result = SearchResult()
        if time.monotonic() >= deadline:
            raise ProviderError("search_deadline_exceeded", 503)
        if request.isbn and (book := self.cache.find_isbn(request.isbn, self.key)):
            return SearchResult(matches=[book])
        terms = [request.isbn] if request.isbn else []
        if request.query and not normalize_isbn(request.query):
            terms.append(request.query)
        elif not terms and request.author:
            terms.append(request.author)
        try:
            async with asyncio.timeout_at(deadline):
                seen = set()
                for term in dict.fromkeys(terms):
                    data = await self.data(
                        "/catalog-api/storefront-books?"
                        + urlencode(
                            {
                                "keyword": term[:150],
                                "page": 1,
                                "pageSize": self.http.settings.max_results,
                            }
                        )
                    )
                    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
                        raise ProviderError("source_search_markup_changed")
                    for item in data["data"]:
                        book = parse_book(item)
                        if book.providerId not in seen and request_matches(book, request):
                            seen.add(book.providerId)
                            result.matches.append(book)
                            self.cache.put(self.cache.books, book.providerId, book)
                    if result.matches:
                        break
                result.matches = result.matches[: request.limit]
        except TimeoutError:
            if not result.matches:
                raise ProviderError("search_deadline_exceeded", 503) from None
            result.partial = True
        except ProviderError:
            if not result.matches:
                raise
            result.partial = True
        return result
