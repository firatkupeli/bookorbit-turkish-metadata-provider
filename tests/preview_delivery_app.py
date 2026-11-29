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
from tests.offline_web_app import handle
from tests.test_epub_upgrade import sample_epub

DEMO_KEY = "kunye-preview-local-demo-key"
app = create_app(
    Settings(
        _env_file=None,
        source_interval_seconds=0,
        mail_enabled=True,
        mail_code_enabled=True,
        mail_daily_limit=100,
        smtp_username="preview@example.invalid",
        smtp_password="not-a-real-password",
        mail_access_token=DEMO_KEY,
    ),
    httpx.MockTransport(handle),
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
async def demo_epub():
    cover = Image.new("RGB", (400, 600), "#075c7c")
    draw = ImageDraw.Draw(cover)
    draw.rectangle((25, 25, 375, 575), outline="#e6ebce", width=2)
    draw.text((50, 150), "KUNYE", fill="#fffefa", font_size=48)
    draw.text((50, 230), "Deneme kitabi", fill="#e6ebce", font_size=32)
    draw.text((50, 510), "0.6.0 onizleme", fill="#e6ebce", font_size=22)
    image = io.BytesIO()
    cover.save(image, "PNG")
    with EpubDocument(sample_epub(duplicate_cover=False)) as book:
        metadata = book.metadata_dict()
        metadata["published_date"] = "0101-01-01T00:00:00+00:00"
        metadata["title"] = "Künye Önizleme"
        content = book.write(EpubMetadata(**metadata), image.getvalue(), upgrade_epub3=True)
    return Response(content, media_type="application/epub+zip")


@app.get("/preview/outbox", include_in_schema=False)
async def preview_outbox():
    return app.state.preview_outbox
