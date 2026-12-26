"""Web-only edition suggestions; public BookOrbit ISBN searches remain strict."""

import asyncio
import time
from difflib import SequenceMatcher
from itertools import zip_longest

from app.errors import ProviderError
from app.models import SearchResult
from app.text import author_matches, isbn13, match_title, normalize_isbn


def same_work_candidate(book, request):
    title, candidate = match_title(request.query), match_title(book.title)
    publisher = match_title(book.publisher or "")
    if publisher and candidate.endswith(" " + publisher):
        candidate = candidate[: -len(publisher)].strip()
    if not title or not candidate or not author_matches(request.author, book.authors):
        return False
    similarity = SequenceMatcher(None, title, candidate).ratio()
    return (
        title == candidate
        or similarity >= 0.86
        or (similarity >= 0.7 and set(title.split()) <= set(candidate.split()))
    )


def exact_ids(result, target):
    return [
        book.providerId
        for book in result.matches
        if target and any(value and isbn13(value) == target for value in (book.isbn13, book.isbn10))
    ]


async def search_editions(services, params, source, seconds):
    # Retain the old auto-mode ceiling of two source deadlines. The fallback
    # shares this budget, instead of doubling the maximum duration again.
    deadline = time.monotonic() + seconds * (2 if source == "auto" else 1)
    keys = (
        list(services)
        if source == "all"
        else ["kitapyurdu", "kitapsec"]
        if source == "auto"
        else [source]
    )
    searched, failed = [], set()
    partial = False
    first_error = None

    async def phase(request):
        nonlocal partial

        async def one(key):
            nonlocal partial, first_error
            if key in failed:
                return SearchResult()
            if key not in searched:
                searched.append(key)
            try:
                if time.monotonic() >= deadline:
                    raise ProviderError("search_deadline_exceeded", 503)
                # Each adapter owns its timeout so partial progress survives.
                answer = await services[key].search(request, deadline=deadline)
                if request.isbn is None and params.isbn:
                    answer = answer.model_copy(
                        update={
                            "matches": [
                                book
                                for book in answer.matches
                                if same_work_candidate(book, request)
                            ]
                        }
                    )
                return answer
            except TimeoutError:
                error = ProviderError("search_deadline_exceeded", 503)
            except ProviderError as exc:
                if exc.code == "provider_busy":
                    raise
                error = exc
            failed.add(key)
            partial = True
            first_error = error if error.status == 429 else first_error or error
            return error

        if source == "auto":
            result = SearchResult()
            for key in keys:
                answer = await one(key)
                if isinstance(answer, ProviderError):
                    continue
                partial |= answer.partial
                if answer.matches:
                    return answer
            return result
        answers = await asyncio.gather(*(one(key) for key in keys))
        batches = []
        for answer in answers:
            if not isinstance(answer, ProviderError):
                partial |= answer.partial
                batches.append(answer.matches)
        result = SearchResult()
        seen = set()
        for row in zip_longest(*batches):
            for book in row:
                if book is not None and book.providerId not in seen:
                    result.matches.append(book)
                    seen.add(book.providerId)
        result.matches = result.matches[: params.limit]
        return result

    result = await phase(params)
    target = isbn13(params.isbn) if params.isbn else None
    mode = "isbn" if target else "text"
    if (
        target
        and not result.matches
        and params.query
        and params.author
        and not normalize_isbn(params.query)
        and len(failed) < len(keys)
        and time.monotonic() < deadline
    ):
        alternative = params.model_copy(update={"isbn": None})
        result = await phase(alternative)
        result = result.model_copy(
            update={
                "matches": [
                    book for book in result.matches if same_work_candidate(book, alternative)
                ]
            }
        )
        mode = "alternatives"
    result = result.model_copy(update={"partial": partial or result.partial})
    if not result.matches and first_error and source != "auto":
        raise first_error
    while len(result.model_dump_json(exclude_none=True).encode("utf-8")) > 2 * 1024 * 1024:
        result.matches.pop()
        result.partial = True
    # Suggestions keep source IDs and ISBNs intact; they are never labelled exact
    # unless their actual ISBN matches the requested number.
    exact = exact_ids(result, target)
    alternatives = [
        book.providerId
        for book in result.matches
        if mode == "alternatives" and book.providerId not in exact
    ]
    return result, searched, exact, alternatives, mode
