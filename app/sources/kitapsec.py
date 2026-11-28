"""Kitapseç public HTML search. ISBN IDs can be resolved after a cold restart."""

import asyncio
import re
import time
from dataclasses import dataclass
from difflib import SequenceMatcher
from urllib.parse import urlencode, urljoin, urlsplit

from bs4 import BeautifulSoup

from app.errors import ProviderError, SourceNotFound
from app.models import Book, SearchRequest, SearchResult
from app.sources.kitapyurdu import request_matches
from app.text import fold, isbn13, match_title, normalize_isbn, normalize_text, plain_text

SITE = "https://www.kitapsec.com"
CDN = "https://cdn.kitapsec.com"
BOOK_PATH = re.compile(r"^/Products/[^/]+-([1-9][0-9]{0,11})\.html$")


def clean_url(value):
    if not isinstance(value, str):
        return None
    try:
        url = urlsplit(urljoin(SITE, value))
    except ValueError:
        return None
    if url.scheme == "https" and url.netloc == "www.kitapsec.com" and BOOK_PATH.fullmatch(url.path):
        return SITE + url.path
    return None


@dataclass(frozen=True)
class Candidate:
    url: str
    title: str
    isbn: str | None


def candidates(html):
    soup = BeautifulSoup(html, "html.parser")
    empty = soup.select_one(".Ks_UyariDiv")
    container = soup.select_one(".Ks_ContentUrunList.urunListeleDiv")
    if container is None:
        if empty and "sonuc bulunamadi" in fold(empty.get_text(" ")):
            return []
        raise ProviderError("source_search_markup_changed")
    result = []
    seen = set()
    for row in container.select(".Ks_UrunSatir"):
        link = row.select_one("a.text[href]")
        url = clean_url(link.get("href")) if link else None
        if not url or url in seen:
            continue
        seen.add(url)
        sku = row.select_one('meta[itemprop="sku"][content]')
        value = normalize_isbn(sku["content"]) if sku else None
        result.append(
            Candidate(url, normalize_text(link.get_text(" ")), isbn13(value) if value else None)
        )
    if not result and not (empty and "sonuc bulunamadi" in fold(empty.get_text(" "))):
        raise ProviderError("source_search_markup_changed")
    return result


def parse_book(html, url):
    soup = BeautifulSoup(html, "html.parser")
    canonical = soup.select_one('link[rel="canonical"][href]')
    identity = clean_url(canonical.get("href")) if canonical else None
    if (
        not identity
        or BOOK_PATH.fullmatch(urlsplit(identity).path)[1]
        != BOOK_PATH.fullmatch(urlsplit(url).path)[1]
    ):
        raise ProviderError("source_book_identity_mismatch")
    heading = soup.select_one(".dty_SagBlok h1")
    details = soup.select_one(".dty_SagBlok .detayBilgiDivIc")
    if heading is None or details is None:
        raise ProviderError("source_book_markup_changed")
    fields = {}
    for label in details.select(".baslikText"):
        for value in label.find_next_siblings(limit=2):
            if "baslikText" in value.get("class", []):
                break
            if "sonucText" in value.get("class", []):
                fields[fold(label.get_text(" "))] = value
                break

    def text(key):
        node = fields.get(key)
        return normalize_text(node.get_text(" ")) if node else ""

    isbn = normalize_isbn(text("isbn / barkod"))
    # Product IDs need a slug that cannot be reconstructed after restart. Use the
    # edition's validated ISBN instead of an in-memory product-ID -> URL map.
    if not isbn:
        return None
    publisher = text("yayinevi / marka")
    title = normalize_text(heading.get_text(" "))
    if publisher and title.endswith(" " + publisher):
        title = title[: -len(publisher)].strip()
    if not title or len(title) > 1000:
        raise ProviderError("source_book_markup_changed")
    author_node = fields.get("yazar")
    authors = (
        list(dict.fromkeys(normalize_text(a.get_text(" ")) for a in author_node.select("a")))
        if author_node
        else []
    )
    authors = [name for name in authors if name]
    if not authors and text("yazar"):
        authors = [text("yazar")]
    pages = text("sayfa sayisi")
    description = soup.select_one("#tab1")
    if description:
        for redundant in description.select("h1, h2, script, style"):
            redundant.decompose()
    cover = soup.select_one("#dtyResimlerIc a.lightbox[href]")
    cover = cover.get("href") if cover else None
    try:
        image = urlsplit(cover) if isinstance(cover, str) else None
    except ValueError:
        image = None
    return Book(
        providerId="kitapsec:" + isbn13(isbn),
        title=title,
        authors=authors,
        publisher=publisher or None,
        pages=int(pages)
        if pages.isascii() and pages.isdigit() and 0 < int(pages) < 100000
        else None,
        isbn13=isbn13(isbn),
        isbn10=isbn if len(isbn) == 10 else None,
        description=plain_text(str(description)) if description else None,
        cover=cover
        if image and image.scheme == "https" and image.netloc == "cdn.kitapsec.com"
        else None,
        url=identity,
    )


class KitapsecSource:
    key = "kitapsec"

    def __init__(self, http, cache):
        self.http, self.cache = http, cache

    async def _book(self, url):
        book = parse_book(await self.http.get(url), url)
        if book:
            self.cache.put(self.cache.books, book.providerId, book)
        return book

    async def lookup(self, source_id):
        if not re.fullmatch(r"[0-9]{13}", source_id) or normalize_isbn(source_id) != source_id:
            raise SourceNotFound()
        if value := self.cache.books.get(self.key + ":" + source_id):
            return Book.model_validate_json(value)
        result = await self.search(
            SearchRequest(isbn=source_id, limit=1),
            time.monotonic() + self.http.settings.deadline_seconds,
        )
        if not result.matches:
            raise SourceNotFound()
        return result.matches[0]

    async def search(self, request, deadline):
        if request.isbn and (book := self.cache.find_isbn(request.isbn, self.key)):
            return SearchResult(matches=[book])
        title = request.query if not normalize_isbn(request.query) else ""
        terms = [request.isbn] if request.isbn else []
        terms += [title] if title else [request.author] if request.author and not terms else []
        result = SearchResult()
        seen_urls, seen_books = set(), set()
        fetched = 0
        try:
            async with asyncio.timeout_at(deadline):
                for term in dict.fromkeys(terms):
                    try:
                        html = await self.http.get(
                            SITE
                            + "/Arama/index.php?"
                            + urlencode(
                                {"a": term[:150]},
                                encoding="windows-1254",
                                errors="xmlcharrefreplace",
                            )
                        )
                    except SourceNotFound:
                        raise ProviderError("source_search_unavailable", 502) from None
                    options = candidates(html)
                    options.sort(
                        key=lambda c: (
                            bool(request.isbn and c.isbn == isbn13(request.isbn)),
                            SequenceMatcher(None, match_title(title), match_title(c.title)).ratio(),
                        ),
                        reverse=True,
                    )
                    for candidate in options:
                        if candidate.url in seen_urls or (
                            request.isbn
                            and candidate.isbn
                            and candidate.isbn != isbn13(request.isbn)
                        ):
                            continue
                        if fetched >= self.http.settings.max_results:
                            result.partial = True
                            break
                        seen_urls.add(candidate.url)
                        fetched += 1
                        try:
                            book = await self._book(candidate.url)
                        except SourceNotFound:
                            continue
                        if (
                            book
                            and book.providerId not in seen_books
                            and request_matches(book, request)
                        ):
                            result.matches.append(book)
                            seen_books.add(book.providerId)
                        if len(result.matches) >= request.limit:
                            break
                    if result.matches or fetched >= self.http.settings.max_results:
                        break
        except TimeoutError:
            if not result.matches:
                raise ProviderError("search_deadline_exceeded", 503) from None
            result.partial = True
        except ProviderError:
            if not result.matches:
                raise
            result.partial = True
        return result
