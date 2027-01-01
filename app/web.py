"""Same-origin UI and stateless upload/download endpoints."""

import asyncio
import hashlib
import zipfile
from pathlib import Path
from typing import Annotated, Any
from urllib.parse import quote, urlsplit
from xml.etree.ElementTree import ParseError
from xml.parsers.expat import ExpatError

from defusedxml.common import DefusedXmlException
from fastapi import Depends, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from app.assets import render_html
from app.delivery import install_delivery
from app.epub import (
    MAX_COVER,
    MAX_UPLOAD,
    EpubDocument,
    EpubError,
    EpubMetadata,
    book_filename,
    image_type,
    kepub_filename,
)
from app.epub_check import inspect_book
from app.epub_preview import read_preview
from app.epub_typography import MAX_FINDINGS, apply_typography, scan_typography, typography_report
from app.epubcheck import validate_epub
from app.errors import ProviderError
from app.images import image_info
from app.models import SearchRequest, SearchResult
from app.text import isbn13, normalize_isbn, normalize_text
from app.web_search import search_editions

STATIC = Path(__file__).parent / "static"
MAX_OPTIONS = 256 * 1024
MAX_BOOK_REQUEST = MAX_UPLOAD + MAX_COVER + MAX_OPTIONS + 8192


class EditorMultipartParser(MultiPartParser):
    # One upload is parsed at a time. Keep these bounded parts in memory so
    # an upload can finish while a large Kobo download waits in /tmp.
    spool_max_size = MAX_BOOK_REQUEST


def export_validation_message(error):
    labels = {
        "title": "Kitap adı",
        "authors": "Yazarlar",
        "translators": "Çevirmenler",
        "publisher": "Yayınevi",
        "series_name": "Seri adı",
        "series_index": "Seri no",
        "isbn": "ISBN",
        "published_date": "Yayın tarihi",
        "language": "Dil kodu",
        "description": "Açıklama",
        "tags": "Etiketler",
        "cover_provider_id": "Kapak kaynağı",
        "expected_cover_sha256": "Kapak doğrulaması",
        "upgrade_epub3": "EPUB 3 seçimi",
    }
    problems = []
    for issue in error.errors(include_input=False, include_url=False):
        location = issue["loc"]
        field = location[1] if len(location) > 1 and location[0] == "metadata" else None
        field = field or (location[0] if location else None)
        label = labels.get(field, "Düzenleme bilgileri")
        kind, context = issue["type"], issue.get("ctx", {})
        if kind == "value_error":
            reason = issue["msg"].removeprefix("Value error, ")
        elif kind == "string_too_long":
            reason = f"En fazla {context['max_length']} karakter girin."
        elif kind == "too_long":
            reason = f"En fazla {context['max_length']} öğe girin."
        elif kind in ("missing", "string_too_short"):
            reason = "Bu alan boş bırakılamaz."
        elif kind == "list_type":
            reason = (
                "Etiketleri liste olarak girin."
                if field == "tags"
                else "Her kişi adını ayrı satıra yazın."
            )
        elif kind == "string_type":
            reason = "Metin olarak girin."
        elif kind == "bool_type":
            reason = "Seçimi yeniden yapın."
        elif kind == "string_pattern_mismatch" and field == "cover_provider_id":
            reason = "Baskıyı yeniden seçin."
        elif kind == "string_pattern_mismatch" and field == "expected_cover_sha256":
            reason = "Kapağı yeniden seçin."
        else:
            reason = "Sayfayı yenileyip bilgileri yeniden kontrol edin."
        problems.append(f"{label}: {reason}")
    return "Metadata geçersiz. " + " ".join(dict.fromkeys(problems))


class ExportOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    metadata: dict[str, Any]
    preserve_published_date: StrictBool | None = None
    preserve_tags: StrictBool = False
    cover_provider_id: str | None = Field(
        default=None,
        pattern=r"^(?:kitapyurdu:[1-9][0-9]{0,11}|kitapsec:[0-9]{13})$",
    )
    upgrade_epub3: StrictBool = False
    expected_cover_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")


class TypographySelection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    selected: list[Annotated[StrictInt, Field(ge=1, le=MAX_FINDINGS)]] = Field(
        min_length=1, max_length=MAX_FINDINGS
    )


async def upload(request, cover_only=False):
    if not request.headers.get("content-type", "").startswith("multipart/form-data;"):
        raise ProviderError("multipart_upload_required", 415)
    limit = MAX_COVER + 4096 if cover_only else MAX_BOOK_REQUEST

    async def bounded_stream():
        received = 0
        async for chunk in request.stream():
            received += len(chunk)
            if received > limit:
                raise ProviderError("upload_too_large", 413)
            yield chunk

    try:
        async with asyncio.timeout(30):
            form = await EditorMultipartParser(
                request.headers,
                bounded_stream(),
                max_files=1 if cover_only else 2,
                max_fields=1,
                max_part_size=MAX_OPTIONS,
            ).parse()
    except TimeoutError:
        raise ProviderError("upload_timeout", 408) from None
    except MultiPartException:
        raise EpubError("Dosya yükleme biçimi geçersiz.") from None

    try:
        items = list(form.multi_items())
        file = form.get("file")
        cover = form.get("cover")
        cover_content = None
        if cover is not None:
            if not isinstance(cover, UploadFile) or not (cover.filename or "").lower().endswith(
                (".jpg", ".jpeg", ".png")
            ):
                raise EpubError("Kapak için JPG veya PNG dosyası seçin.")
            if not cover.size or cover.size > MAX_COVER:
                raise EpubError("Kapak en fazla 5 MiB olabilir.")
            cover_content = await cover.read()
        if cover_only:
            if len(items) != 1 or cover_content is None:
                raise EpubError("Tek bir JPG veya PNG kapağı seçin.")
            return None, "", cover.filename, cover_content
        if (
            not isinstance(file, UploadFile)
            or not (file.filename or "").lower().endswith((".epub", ".kepub"))
            or len(items) != len(form)
            or any(k not in ("file", "options", "cover") for k, _ in items)
        ):
            raise EpubError("Tek bir .epub, .kepub.epub veya .kepub dosyası seçin.")
        if file.size is not None and file.size > MAX_UPLOAD:
            raise ProviderError("upload_too_large", 413)
        options = form.get("options", "")
        if not isinstance(options, str) or len(options.encode()) > MAX_OPTIONS:
            raise EpubError("Metadata boyutu sınırı aşıldı.")
        return await file.read(), options, file.filename or "book.epub", cover_content
    finally:
        await form.close()


def install_web(app, authorize):
    lock = asyncio.Lock()

    @app.middleware("http")
    async def headers(request, call_next):
        response = await call_next(request)
        if request.url.path in ("/", "/receive", "/k") or request.url.path.startswith(
            ("/web/", "/assets/")
        ):
            response.headers.update(
                {
                    "Content-Security-Policy": "default-src 'none'; "
                    "script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; "
                    "style-src 'self'; "
                    "img-src 'self' data: blob:; connect-src 'self'; font-src 'self'; "
                    "base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
                    "X-Content-Type-Options": "nosniff",
                    "Referrer-Policy": "no-referrer",
                    "Cache-Control": "no-store",
                    "X-Frame-Options": "DENY",
                }
            )
        return response

    @app.exception_handler(EpubError)
    async def epub_error(_request, error):
        return JSONResponse({"error": "invalid_epub", "message": str(error)}, status_code=422)

    async def web_guard(request: Request):
        origin = request.headers.get("origin")
        try:
            origin_host = urlsplit(origin).netloc if origin else None
        except ValueError:
            raise ProviderError("same_origin_required", 403) from None
        if (
            request.headers.get("x-bookorbit-web") != "1"
            or request.headers.get("sec-fetch-site") == "cross-site"
            or (origin and origin_host != request.url.netloc)
        ):
            raise ProviderError("same_origin_required", 403)

    async def cover_bytes(request, provider_id):
        key = provider_id.partition(":")[0]
        service = request.app.state.web_services.get(key)
        if service is None:
            raise ProviderError("book_not_found", 404)
        book = await service.lookup(provider_id)
        if not book.cover:
            raise ProviderError("cover_not_found", 404)
        client = request.app.state.cover_clients[key]
        data = await client.get(book.cover)
        await run_in_threadpool(image_info, data)
        return data

    dependencies = [Depends(authorize), Depends(web_guard)]

    @app.get("/web/update-status", dependencies=[Depends(web_guard)], include_in_schema=False)
    async def update_status(request: Request):
        return await request.app.state.release_status.get()

    @app.get(
        "/web/search",
        dependencies=dependencies,
        response_model=SearchResult,
        response_model_exclude_none=True,
        include_in_schema=False,
    )
    async def web_search(
        request: Request,
        response: Response,
        source: str = Query("auto", pattern="^(auto|kitapyurdu|kitapsec|openlibrary|all)$"),
        query: str = Query("", max_length=500),
        author: str = Query("", max_length=300),
        isbn: str = Query("", max_length=64),
        limit: int = Query(5, ge=1, le=5),
    ):
        query, author, isbn = map(normalize_text, (query, author, isbn))
        normalized = normalize_isbn(isbn) or normalize_isbn(query)
        if isbn and not normalized and not (query or author):
            raise ProviderError("invalid_isbn", 400)
        if not (query or author or normalized):
            raise ProviderError("query_author_or_isbn_required", 400)
        params = SearchRequest(
            query=query,
            author=author,
            isbn=normalized,
            limit=min(limit, app.state.service.settings.max_results),
        )
        result, searched, exact, alternatives, mode = await search_editions(
            app.state.web_services, params, source, app.state.service.settings.deadline_seconds
        )
        response.headers["X-Searched-Sources"] = ",".join(searched)
        response.headers["X-Isbn-Matches"] = ",".join(exact)
        response.headers["X-Alternative-Editions"] = ",".join(alternatives)
        response.headers["X-Search-Mode"] = mode
        response.headers["X-Requested-Isbn"] = isbn13(normalized) if normalized else ""
        return result

    @app.post("/web/cover/inspect", dependencies=dependencies, include_in_schema=False)
    async def inspect_cover(request: Request):
        if lock.locked():
            raise ProviderError("editor_busy", 429, 2)
        async with lock:
            _, _, _, data = await upload(request, cover_only=True)
            return {
                "info": await run_in_threadpool(image_info, data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }

    @app.get("/", include_in_schema=False)
    async def index():
        return HTMLResponse(render_html("index.html"))

    @app.get("/assets/{filename}", include_in_schema=False)
    async def asset(filename: str):
        if filename not in (
            "app.js",
            "queue.js",
            "work.js",
            "work-store.js",
            "repair.js",
            "reader-preview.js",
            "zip.js",
            "kepub.js",
            "style.css",
            "dates.js",
            "receive.js",
            "receive.css",
            "appearance.js",
        ):
            raise ProviderError("asset_not_found", 404)
        return FileResponse(STATIC / filename)

    @app.get("/assets/vendor/kepubify/{filename}", include_in_schema=False)
    async def kepub_asset(filename: str):
        allowed = {
            "index.js",
            "worker.js",
            "kepubify.worker.js",
            "chunk-3E3Y2FKS.js",
            "kepubify.wasm",
            "LICENSE",
            "VENDOR.json",
        }
        if filename not in allowed:
            raise ProviderError("asset_not_found", 404)
        media = "application/wasm" if filename.endswith(".wasm") else None
        return FileResponse(STATIC / "vendor" / "kepubify" / filename, media_type=media)

    @app.get("/web/cover/{provider_id}", dependencies=dependencies, include_in_schema=False)
    async def cover(provider_id: str, request: Request):
        data = await cover_bytes(request, provider_id)
        info = await run_in_threadpool(image_info, data)
        return Response(
            data,
            media_type=image_type(data)[0],
            headers={
                "X-Cover-SHA256": hashlib.sha256(data).hexdigest(),
                "X-Image-Width": str(info["width"]),
                "X-Image-Height": str(info["height"]),
                "X-Image-Bytes": str(info["bytes"]),
                "X-Image-Format": info["format"],
                "X-Image-Ratio": info["ratio"],
            },
        )

    async def editor_slot():
        if lock.locked():
            raise ProviderError("editor_busy", 429, 2)
        async with lock:
            # Keep the slot until the response is sent, including large downloads.
            yield

    editor_dependencies = [*dependencies, Depends(editor_slot)]

    async def process(
        request, writing=False, checking=False, repairing=False, validating=False, previewing=False
    ):
        if validating and not request.app.state.settings.epubcheck_jar:
            raise ProviderError("epubcheck_unavailable", 503)
        content, raw_options, input_name, manual_cover = await upload(request)
        try:
            options = ExportOptions.model_validate_json(raw_options) if writing else None

            def validate_metadata():
                data = dict(options.metadata)
                if options.preserve_tags:
                    data["tags"] = None
                with EpubDocument(content) as original:
                    series = original.metadata_dict()
                context = {key: series[key] for key in ("series_name", "series_index")}
                for key in ("series_name", "series_index"):
                    data.setdefault(key, series[key])
                if options.preserve_published_date is not False:
                    with EpubDocument(content) as original:
                        original_date = original.metadata_dict()["published_date"]
                    if (
                        options.preserve_published_date
                        or data.get("published_date") == original_date
                    ):
                        data["published_date"] = original_date
                        context["preserve_published_date"] = True
                return EpubMetadata.model_validate(data, context=context)

            metadata = await run_in_threadpool(validate_metadata) if options else None
            if manual_cover is not None and (not options or options.cover_provider_id):
                raise EpubError("Tek bir kapak kaynağı seçin.")
            if manual_cover is not None:
                await run_in_threadpool(image_info, manual_cover)
            cover = (
                await cover_bytes(request, options.cover_provider_id)
                if options and options.cover_provider_id
                else None
            )
            cover = manual_cover if manual_cover is not None else cover
            if (
                cover is not None
                and options.expected_cover_sha256
                and hashlib.sha256(cover).hexdigest() != options.expected_cover_sha256
            ):
                raise EpubError(
                    "Kaynak kapağı değişmiş. Baskıyı yeniden seçip kapağı kontrol edin."
                )

            def work():
                with EpubDocument(content) as book:
                    if previewing:
                        return read_preview(book)
                    if validating:
                        return validate_epub(content, book.entries, request.app.state.settings)
                    if repairing:
                        from app.epub_repair import repair_book

                        return (
                            *repair_book(book),
                            kepub_filename(input_name) or book.has_kepub_markup(),
                        )
                    if options:
                        return (
                            book.write(metadata, cover, upgrade_epub3=options.upgrade_epub3),
                            kepub_filename(input_name) or book.has_kepub_markup(),
                        )
                    cover_item = book.current_cover()
                    cover_data = book.cover_data()
                    try:
                        info = image_info(cover_data) if cover_data else None
                    except EpubError:
                        info = None
                    result = {
                        "metadata": book.metadata_dict(),
                        "cover": book.preview() if info else None,
                        "cover_info": info,
                        "cover_sha256": hashlib.sha256(cover_data).hexdigest()
                        if cover_data and info
                        else None,
                        "has_cover": cover_item is not None,
                        "can_replace_cover": cover_item is None
                        or cover_item.getAttribute("media-type") in ("image/jpeg", "image/png"),
                        "epub_version": book.version,
                        "input_format": "kepub"
                        if kepub_filename(input_name) or book.has_kepub_markup()
                        else "epub",
                        "kepub_markup": book.has_kepub_markup(),
                    }
                    if checking:
                        result["report"] = inspect_book(book)
                    return result

            result = await run_in_threadpool(work)
        except ValidationError as error:
            raise EpubError(export_validation_message(error)) from None
        except (
            zipfile.BadZipFile,
            zipfile.LargeZipFile,
            DefusedXmlException,
            ExpatError,
            ParseError,
            KeyError,
            UnicodeError,
            RuntimeError,
            OSError,
        ):
            raise EpubError("EPUB okunamadı veya desteklenmeyen bir yapı içeriyor.") from None
        if repairing:
            payload, changed_files, edits, is_kepub = result
            name = book_filename(input_name, is_kepub=is_kepub, edited=True)
            return Response(
                payload,
                media_type="application/epub+zip",
                headers={
                    "Content-Disposition": f"attachment; filename*=UTF-8''{quote(name, safe='')}",
                    "X-Repair-Files": str(changed_files),
                    "X-Repair-Edits": str(edits),
                },
            )
        if writing:
            result, is_kepub = result
            suffix = ".kepub.epub" if is_kepub else ".epub"
            name = book_filename(input_name, is_kepub=is_kepub, edited=True)
            download_name = quote(name, safe="")
            return Response(
                result,
                media_type="application/epub+zip",
                headers={
                    "Content-Disposition": f"attachment; filename=book-kunye{suffix}; "
                    f"filename*=UTF-8''{download_name}"
                },
            )
        return JSONResponse(result)

    @app.post("/web/epub/read", dependencies=editor_dependencies, include_in_schema=False)
    async def read(request: Request):
        return await process(request)

    @app.post("/web/epub/preview", dependencies=editor_dependencies, include_in_schema=False)
    async def preview(request: Request):
        return await process(request, previewing=True)

    @app.post("/web/epub/check", dependencies=editor_dependencies, include_in_schema=False)
    async def check(request: Request):
        return await process(request, checking=True)

    @app.post("/web/epub/epubcheck", dependencies=editor_dependencies, include_in_schema=False)
    async def epubcheck(request: Request):
        return await process(request, validating=True)

    @app.post("/web/epub/export", dependencies=editor_dependencies, include_in_schema=False)
    async def export(request: Request):
        return await process(request, writing=True)

    @app.post("/web/epub/repair", dependencies=editor_dependencies, include_in_schema=False)
    async def repair(request: Request):
        return await process(request, repairing=True)

    @app.post("/web/epub/typography", dependencies=editor_dependencies, include_in_schema=False)
    async def typography(request: Request):
        content, raw_selection, _, cover = await upload(request)
        if cover is not None:
            raise EpubError("Tipografi taraması yalnızca kitap dosyasını kabul eder.")
        try:
            selection = (
                TypographySelection.model_validate_json(raw_selection) if raw_selection else None
            )
        except ValidationError:
            raise EpubError("Tipografi seçimi geçersiz. Önerileri yeniden tara.") from None

        def work():
            revision = hashlib.sha256(content).hexdigest()
            if selection and selection.revision != revision:
                raise EpubError("Çalışma kopyası değişti. Tipografi önerilerini yeniden tara.")
            with EpubDocument(content) as book:
                findings, stats = scan_typography(book)
                if selection:
                    return apply_typography(book, findings, selection.selected)
                return typography_report(findings, stats, revision)

        try:
            result = await run_in_threadpool(work)
        except (zipfile.BadZipFile, zipfile.LargeZipFile, KeyError, OSError, UnicodeError):
            raise EpubError("EPUB tipografi taraması için okunamadı.") from None
        if selection:
            return Response(result, media_type="application/epub+zip")
        return JSONResponse(result)

    install_delivery(app, authorize, web_guard, upload, STATIC, lock)
