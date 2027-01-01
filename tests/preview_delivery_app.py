"""Local-only, fixture-backed preview. Never connects to SMTP or live sources.

Run on loopback. The Docker image includes only app/ and main.py, not tests/.
"""

import io
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi.responses import HTMLResponse, Response
from PIL import Image, ImageDraw

from app.api import create_app
from app.assets import render_html
from app.config import Settings
from app.epub import EpubDocument, EpubMetadata
from tests.offline_compare_app import handle as catalog_fixture
from tests.test_epub_upgrade import sample_epub
from tests.test_kitapsec import EMPTY, ISBN


def preview_catalog(request):
    # The sample edition exercises failover on a fresh preview, without live traffic.
    term = request.url.params.get("filter_name", "")
    if request.url.host == "www.kitapyurdu.com" and (term == ISBN or "Çığlık" in term):
        return httpx.Response(403)
    if request.url.host == "www.kitapsec.com" and request.url.path == "/Arama/index.php":
        if request.url.params.get("a") == "missing":
            return httpx.Response(200, text=EMPTY, headers={"content-type": "text/html"})
    return catalog_fixture(request)


DEMO_KEY = "kunye-preview-local-demo-key"
app = create_app(
    Settings(
        _env_file=None,
        source_interval_seconds=0,
        mail_enabled=True,
        mail_code_enabled=True,
        mail_daily_limit=100,
        api_requests_per_minute=10000,
        smtp_username="preview@example.invalid",
        smtp_from="preview@example.invalid",
        smtp_password="not-a-real-password",
        mail_access_token=DEMO_KEY,
    ),
    httpx.MockTransport(preview_catalog),
)
original_lifespan = app.router.lifespan_context


@asynccontextmanager
async def preview_lifespan(app):
    async with original_lifespan(app):
        app.state.mail_preview = True
        app.state.preview_outbox = []

        def fake_send(content, name, recipient):
            app.state.preview_outbox.append(
                {"bytes": len(content), "name": name, "recipient": recipient}
            )

        def fake_code(recipient, code):
            app.state.preview_outbox.append({"kind": "code", "recipient": recipient, "code": code})

        app.state.mail_code_sender = fake_code
        app.state.mail_sender = fake_send
        yield


app.router.lifespan_context = preview_lifespan
app.router.routes = [route for route in app.router.routes if getattr(route, "path", None) != "/"]


@app.get("/", include_in_schema=False)
async def preview_index():
    html = render_html("index.html")
    banner = '<p class="preview-banner">YEREL ÖNİZLEME · Deneme kitabı ve kaynak verileri · '
    banner += "Gerçek e-posta gönderilmez. "
    banner += '<button id="demo-load" type="button">Deneme kitabını yükle</button></p>'
    banner = banner.replace(
        "</p>", '<button id="demo-batch" type="button">4 deneme kitabını yükle</button></p>'
    )
    banner = banner.replace(
        "</p>", '<button id="demo-repair" type="button">2 hatalı bölüm örneği</button></p>'
    )
    banner = banner.replace(
        "</p>", '<button id="demo-edition" type="button">Farklı ISBN / baskı örneği</button></p>'
    )
    banner = banner.replace(
        "</p>", '<button id="demo-typography" type="button">Tipografi örneği</button></p>'
    )
    return HTMLResponse(
        html.replace("<main>", "<main>" + banner).replace(
            "</head>", '<script src="/preview/demo.js" defer></script></head>'
        )
    )


@app.get("/preview/demo.js", include_in_schema=False)
async def demo_script():
    return Response(
        Path(__file__).with_name("preview_demo.js").read_text(encoding="utf-8"),
        media_type="text/javascript",
    )


@app.get("/preview/sample.epub", include_in_schema=False)
async def demo_epub(kind: str = "exact"):
    if kind == "typography":
        from tests.test_epub_typography import BEFORE, EMPTY, PROTECTED, book_with_chapter

        body = BEFORE + "<p>Pencereyi  açtı , sonra dışarı baktı.</p>" + PROTECTED + EMPTY
        return Response(book_with_chapter(body), media_type="application/epub+zip")
    if kind == "repair":
        from tests.test_epub_repair import damaged_book

        return Response(damaged_book(), media_type="application/epub+zip")
    if kind == "unrepairable":
        from tests.test_epub_repair import damaged_book

        return Response(damaged_book(partial=True), media_type="application/epub+zip")
    cover = Image.new("RGB", (400, 600), "#075c7c")
    draw = ImageDraw.Draw(cover)
    draw.rectangle((25, 25, 375, 575), outline="#e6ebce", width=2)
    draw.text((50, 150), "KUNYE", fill="#fffefa", font_size=48)
    draw.text((50, 230), "Deneme kitabi", fill="#e6ebce", font_size=32)
    draw.text((50, 510), "0.12.0 onizleme", fill="#e6ebce", font_size=22)
    image = io.BytesIO()
    cover.save(image, "PNG")
    with EpubDocument(sample_epub(duplicate_cover=False)) as book:
        metadata = book.metadata_dict()
        metadata["published_date"] = "0101-01-01T00:00:00+00:00"
        metadata.update(title="Çığlık", authors=["İpek Şahin"], isbn=ISBN, tags=["Roman", "Gizem"])
        if kind == "review":
            metadata["isbn"] = ""
        elif kind == "edition":
            metadata["isbn"] = "9786052957929"
        elif kind == "missing":
            metadata.update(title="missing", authors=[], isbn="")
        content = book.write(EpubMetadata(**metadata), image.getvalue(), upgrade_epub3=True)
    return Response(content, media_type="application/epub+zip")


@app.get("/preview/outbox", include_in_schema=False)
async def preview_outbox():
    return app.state.preview_outbox
