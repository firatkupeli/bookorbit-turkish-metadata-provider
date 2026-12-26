"""Bounded, ephemeral reader sessions and explicitly authorized SMTP delivery.

Reader capabilities never authorize provider operations or mail. Files live only
in a private temporary directory; a single worker owns the bounded queue.
"""

import asyncio
import hashlib
import hmac
import io
import json
import re
import secrets
import smtplib
import ssl
import tempfile
import time
import zipfile
from collections import OrderedDict
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import quote, urlsplit
from xml.etree.ElementTree import ParseError
from xml.parsers.expat import ExpatError

import qrcode
from defusedxml.common import DefusedXmlException
from fastapi import Depends, Request
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool

from app.assets import render_html
from app.epub import MAX_UPLOAD, EpubDocument, EpubError, book_filename, kepub_filename
from app.errors import ProviderError
from app.mail_codes import MailCodes, challenge_response

TTL = 600
MAX_SESSIONS = 24
QUEUE_BYTES = MAX_UPLOAD  # Total staged bytes in the default 64 MiB tmpfs.
MAIL_BYTES = 17 * 1024 * 1024  # MIME base64 must fit Gmail's message budget.
EMAIL = re.compile(
    r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9.-]{0,187}[A-Za-z0-9])?\.[A-Za-z]{2,63}\Z"
)


def address(value):
    return isinstance(value, str) and len(value) <= 254 and EMAIL.fullmatch(value) is not None


def safe_filename(value):
    return book_filename(value, is_kepub=kepub_filename(value))


class WindowLimit:
    """Bounded limiter; proxy headers are deliberately not trusted."""

    def __init__(self):
        self.buckets = OrderedDict()

    def take(self, key, maximum, seconds):
        now = time.monotonic()
        start, count = self.buckets.get(key, (now, 0))
        if now - start >= seconds:
            start, count = now, 0
        if count >= maximum:
            raise ProviderError("delivery_rate_limited", 429, max(1, int(seconds - now + start)))
        self.buckets[key] = (start, count + 1)
        self.buckets.move_to_end(key)
        if len(self.buckets) > 512:
            self.buckets.popitem(last=False)


@dataclass
class ReaderSession:
    code: str
    receiver: str
    expires: float
    path: Path | None = None
    filename: str = ""
    size: int = 0
    download: str = ""


class ReaderQueue:
    def __init__(self):
        self.directory = tempfile.TemporaryDirectory(prefix="kunye-reader-")
        self.sessions = {}
        self.limit = WindowLimit()
        self.lock = asyncio.Lock()

    def remove(self, code):
        session = self.sessions.get(code)
        if session and session.path:
            session.expires = 0
            try:
                session.path.unlink(missing_ok=True)
            except PermissionError:
                # Windows may hold an active download open. Janitor retries;
                # the capability is already expired and cannot start a new one.
                return
        self.sessions.pop(code, None)

    def cleanup(self):
        for code, session in list(self.sessions.items()):
            if session.expires <= time.monotonic():
                self.remove(code)

    async def janitor(self, extra_cleanup=None):
        while True:
            await asyncio.sleep(15)
            async with self.lock:
                self.cleanup()
                if extra_cleanup:
                    extra_cleanup()

    def close(self):
        self.sessions.clear()
        self.directory.cleanup()

    def create(self, peer):
        self.cleanup()
        self.limit.take(("create", peer), 6, TTL)
        if len(self.sessions) >= MAX_SESSIONS:
            raise ProviderError("reader_capacity", 429, 30)
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        while (code := "".join(secrets.choice(alphabet) for _ in range(6))) in self.sessions:
            pass
        session = ReaderSession(code, secrets.token_urlsafe(32), time.monotonic() + TTL)
        self.sessions[code] = session
        return session

    def receiver(self, token):
        self.cleanup()
        for session in self.sessions.values():
            if session.expires > time.monotonic() and hmac.compare_digest(session.receiver, token):
                return session
        raise ProviderError("reader_expired", 404)

    def target(self, code):
        self.cleanup()
        if not re.fullmatch(r"[A-HJ-NP-Z2-9]{6}", code):
            raise ProviderError("reader_expired", 404)
        session = self.sessions.get(code)
        if session is None or session.expires <= time.monotonic():
            raise ProviderError("reader_expired", 404)
        return session

    def stage(self, session, content, name):
        if session.path:
            raise ProviderError("reader_has_book", 409)
        if sum(s.size for s in self.sessions.values()) + len(content) > QUEUE_BYTES:
            raise ProviderError("reader_capacity", 429, 30)
        path = Path(self.directory.name) / secrets.token_hex(24)
        try:
            path.write_bytes(content)
        except OSError:
            path.unlink(missing_ok=True)
            raise ProviderError("reader_storage_full", 507) from None
        session.path, session.size = path, len(content)
        session.filename, session.download = safe_filename(name), secrets.token_urlsafe(32)


class Mailer:
    def __init__(self, settings):
        self.settings = settings
        self.lock = asyncio.Lock()
        self.limit = WindowLimit()
        self.requests = OrderedDict()
        self.codes = MailCodes()
        self.outgoing = WindowLimit()

    @property
    def smtp_ready(self):
        s = self.settings
        return bool(
            s.mail_enabled
            and s.smtp_host
            and address(s.smtp_username)
            and address(s.smtp_from or s.smtp_username)
            and s.smtp_password.get_secret_value()
            and (s.smtp_starttls or s.smtp_port == 465)
        )

    @property
    def ready(self):
        return self.smtp_ready and len(self.settings.mail_access_token.get_secret_value()) >= 24

    @property
    def code_ready(self):
        return self.smtp_ready and self.settings.mail_code_enabled

    def reserve_outgoing(self):
        self.outgoing.take("day", self.settings.mail_daily_limit, 86400)

    def send_code(self, recipient, code):
        message = EmailMessage()
        message["From"] = self.settings.smtp_from or self.settings.smtp_username
        message["To"] = recipient
        message["Subject"] = "Künye — tek kitaplık doğrulama kodun"
        message.set_content(
            f"Künye doğrulama kodun: {code}\n\n"
            "Kod 10 dakika geçerlidir ve yalnız seçtiğin bir kitabı bir kez göndermek içindir.\n"
            "Bu isteği sen yapmadıysan mesajı yok sayabilirsin.\n"
        )
        self.send_message(message)

    def authorize(self, token):
        if not self.ready:
            raise ProviderError("mail_not_configured", 503)
        if not hmac.compare_digest(
            token.encode(), self.settings.mail_access_token.get_secret_value().encode()
        ):
            raise ProviderError("mail_unauthorized", 401)

    def recipient(self, value):
        if not address(value):
            raise EpubError("Tek bir geçerli alıcı e-posta adresi girin.")
        allowed = [
            v.strip().casefold()
            for v in self.settings.mail_allowed_recipients.split(",")
            if v.strip()
        ]
        if allowed and value.casefold() not in allowed:
            raise ProviderError("mail_recipient_not_allowed", 403)
        return value

    def send(self, content, filename, recipient):
        s = self.settings
        message = EmailMessage()
        message["From"] = s.smtp_from or s.smtp_username
        message["To"] = recipient
        message["Subject"] = "Künye — düzenlenmiş kitabın"
        message.set_content("Künye ile düzenlenen EPUB dosyan ektedir. İyi okumalar.")
        message.add_attachment(
            content, maintype="application", subtype="epub+zip", filename=filename
        )
        self.send_message(message)

    def send_message(self, message):
        s = self.settings
        try:
            context = ssl.create_default_context()
            if s.smtp_port == 465:
                connection = smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=20, context=context)
            else:
                connection = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=20)
            with connection as smtp:
                smtp.ehlo()
                if s.smtp_port != 465:
                    smtp.starttls(context=context)
                    smtp.ehlo()
                smtp.login(s.smtp_username, s.smtp_password.get_secret_value().replace(" ", ""))
                refused = smtp.send_message(message)
                if refused:
                    raise ProviderError("mail_recipient_refused", 502)
        except smtplib.SMTPAuthenticationError:
            raise ProviderError("mail_auth_failed", 502) from None
        except smtplib.SMTPRecipientsRefused:
            raise ProviderError("mail_recipient_refused", 502) from None
        except (smtplib.SMTPException, OSError):
            # A disconnect after DATA may mean the message was accepted. No automatic retry.
            raise ProviderError("mail_delivery_unknown", 502) from None


def qr_image(url):
    output = io.BytesIO()
    qr = qrcode.QRCode(box_size=5, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    qr.make_image().save(output, format="PNG")
    return output.getvalue()


def install_delivery(app, authorize, web_guard, upload, static, operation_lock):
    dependencies = [Depends(authorize), Depends(web_guard)]

    def queue(request):
        if not app.state.settings.reader_transfer_enabled:
            raise ProviderError("reader_disabled", 503)
        return request.app.state.reader_queue

    def peer(request):
        return request.client.host if request.client else "unknown"

    async def book_payload(request):
        if operation_lock.locked():
            raise ProviderError("editor_busy", 429, 2)
        async with operation_lock:
            return await parse_book_payload(request)

    async def parse_book_payload(request):
        try:
            content, options, name, cover = await upload(request)
        except OSError:
            raise ProviderError("reader_storage_full", 507) from None
        if cover is not None:
            raise EpubError("Gönderim için hazırlanmış tek bir EPUB dosyası seçin.")
        try:
            data = json.loads(options)
            if not isinstance(data, dict):
                raise ValueError

            def inspect():
                with EpubDocument(content) as book:
                    return kepub_filename(name) or book.has_kepub_markup()

            is_kepub = await run_in_threadpool(inspect)
        except (ValueError, TypeError):
            raise EpubError("Gönderim bilgileri geçersiz.") from None
        except (zipfile.BadZipFile, DefusedXmlException, ExpatError, ParseError, KeyError, OSError):
            raise EpubError("Gönderilen EPUB okunamadı. Dosyayı yeniden hazırla.") from None
        return content, data, name, is_kepub

    @app.get("/k", include_in_schema=False)
    @app.get("/receive", include_in_schema=False)
    async def receive_page():
        return HTMLResponse(render_html("receive.html"))

    @app.get("/web/delivery/config", dependencies=dependencies, include_in_schema=False)
    async def config():
        return {
            "reader": app.state.settings.reader_transfer_enabled,
            "mail": app.state.mailer.ready,
            "mail_codes": app.state.mailer.code_ready,
            "mail_preview": getattr(app.state, "mail_preview", False),
            "sender_email": (app.state.settings.smtp_from or app.state.settings.smtp_username)
            if app.state.mailer.smtp_ready
            else None,
            "reader_ttl": TTL,
            "mail_max_bytes": MAIL_BYTES,
        }

    @app.post("/web/reader/session", dependencies=[Depends(web_guard)], include_in_schema=False)
    async def create_session(request: Request):
        store = queue(request)
        async with store.lock:
            session = store.create(peer(request))
        return {"code": session.code, "receiver": session.receiver, "expires_in": TTL}

    @app.get("/web/reader/qr", dependencies=[Depends(web_guard)], include_in_schema=False)
    async def reader_qr(request: Request):
        store = queue(request)
        async with store.lock:
            session = store.receiver(request.headers.get("x-reader-token", ""))
            code = session.code
        origin = request.query_params.get("origin", str(request.base_url).rstrip("/"))
        try:
            parsed = urlsplit(origin)
        except ValueError:
            raise ProviderError("invalid_request_parameters", 400) from None
        if (
            parsed.scheme not in ("http", "https")
            or parsed.netloc != request.url.netloc
            or parsed.path not in ("", "/")
            or parsed.query
            or parsed.fragment
            or parsed.username
        ):
            raise ProviderError("invalid_request_parameters", 400)
        url = origin.rstrip("/") + "/#reader=" + code
        if len(url) > 500:
            raise ProviderError("invalid_request_parameters", 400)
        return Response(await run_in_threadpool(qr_image, url), media_type="image/png")

    @app.get("/web/reader/poll", dependencies=[Depends(web_guard)], include_in_schema=False)
    async def poll(request: Request):
        store = queue(request)
        async with store.lock:
            session = store.receiver(request.headers.get("x-reader-token", ""))
            return {
                "expires_in": max(0, int(session.expires - time.monotonic())),
                "file": {
                    "name": session.filename,
                    "size": session.size,
                    "url": "/web/reader/download/" + session.download,
                }
                if session.path
                else None,
            }

    @app.post("/web/reader/close", dependencies=[Depends(web_guard)], include_in_schema=False)
    async def close(request: Request):
        store = queue(request)
        async with store.lock:
            session = store.receiver(request.headers.get("x-reader-token", ""))
            store.remove(session.code)
        return {"closed": True}

    @app.post("/web/reader/send", dependencies=dependencies, include_in_schema=False)
    async def send_reader(request: Request):
        store = queue(request)
        store.limit.take(("send", peer(request)), 12, 60)
        # Reject expired/unknown codes before spending time parsing the book.
        code = request.headers.get("x-reader-code", "").strip().upper()
        async with store.lock:
            store.target(code)
        content, _options, name, _kepub = await book_payload(request)
        async with store.lock:
            store.stage(store.target(code), content, name)
        return {
            "status": "ready",
            "message": "Kitap Kobo ekranında hazır. İndirme bağlantısına dokun.",
        }

    @app.get("/web/reader/download/{token}", include_in_schema=False)
    async def download(token: str, request: Request):
        store = queue(request)
        store.limit.take(("download", peer(request)), 12, 60)
        async with store.lock:
            store.cleanup()
            session = next(
                (
                    s
                    for s in store.sessions.values()
                    if s.download
                    and s.expires > time.monotonic()
                    and hmac.compare_digest(s.download, token)
                ),
                None,
            )
            if session is None or not session.path:
                raise ProviderError("reader_expired", 404)
            # Open while holding the queue lock, then stream bounded chunks.
            # Unix can unlink expired files while this descriptor finishes.
            stream = session.path.open("rb")
            filename = session.filename
            fallback = "book.kepub.epub" if kepub_filename(filename) else "book.epub"

        def chunks():
            try:
                while data := stream.read(64 * 1024):
                    yield data
            finally:
                stream.close()

        return StreamingResponse(
            chunks(),
            media_type="application/epub+zip",
            background=BackgroundTask(stream.close),
            headers={
                "Content-Disposition": f"attachment; filename={fallback}; filename*=UTF-8''"
                + quote(filename)
            },
        )

    @app.post("/web/mail/send", dependencies=dependencies, include_in_schema=False)
    async def send_mail(request: Request):
        mailer = app.state.mailer
        mailer.limit.take(("auth", peer(request)), 10, 60)
        mailer.authorize(request.headers.get("x-kunye-mail-key", ""))
        if mailer.lock.locked():
            raise ProviderError("mail_busy", 429, 20)
        async with mailer.lock:
            content, options, name, is_kepub = await book_payload(request)
            if len(content) > MAIL_BYTES:
                raise EpubError("E-posta eki en fazla 17 MiB olabilir.")
            if is_kepub:
                raise EpubError(
                    "Kindle için standart EPUB kullanın. "
                    "KEPUB dosyasını yeniden adlandırmak yeterli değildir."
                )
            recipient = mailer.recipient(options.get("recipient"))
            request_id = options.get("request_id", "")
            if not isinstance(request_id, str) or not re.fullmatch(r"[a-f0-9]{32}", request_id):
                raise EpubError("Gönderim kimliği geçersiz. Gönder düğmesini yeniden kullanın.")
            digest = hashlib.sha256(content + recipient.encode()).hexdigest()
            previous = mailer.requests.get(request_id)
            if previous:
                if previous != (digest, "accepted"):
                    raise ProviderError("mail_delivery_unknown", 409)
                return {"status": "accepted", "preview": getattr(app.state, "mail_preview", False)}
            mailer.limit.take("send-minute", 1, 60)
            mailer.reserve_outgoing()
            mailer.requests[request_id] = (digest, "pending")
            if len(mailer.requests) > 100:
                mailer.requests.popitem(last=False)
            await run_in_threadpool(app.state.mail_sender, content, safe_filename(name), recipient)
            mailer.requests[request_id] = (digest, "accepted")
            return {"status": "accepted", "preview": getattr(app.state, "mail_preview", False)}

    def code_identity(mailer, options):
        email = options.get("email")
        if not address(email) or email.lower().endswith("@kindle.com"):
            raise EpubError(
                "Kodu okuyabildiğin normal bir e-posta adresi gir; Kindle adresi yazma."
            )
        target = options.get("recipient")
        mode = options.get("mode")
        if mode == "email":
            if target not in (None, "", email):
                raise EpubError("E-postama gönder seçeneğinde alıcı, doğrulama adresidir.")
            target = email
        elif mode == "kindle":
            if not address(target) or not target.lower().endswith("@kindle.com"):
                raise EpubError("Kindle adresi @kindle.com ile bitmeli.")
        elif mode is not None:
            raise EpubError("E-postama gönder veya Kindle’a gönder seçin.")
        recipient = mailer.recipient(target)
        if not recipient.lower().endswith("@kindle.com") and recipient != email:
            raise EpubError("Normal e-posta gönderiminde alıcı, doğrulama adresiyle aynı olmalı.")
        return email, recipient

    async def code_payload(request, mailer):
        content, options, name, is_kepub = await book_payload(request)
        if len(content) > MAIL_BYTES:
            raise EpubError("E-posta eki en fazla 17 MiB olabilir.")
        if is_kepub:
            raise EpubError("Kindle gönderimi için standart EPUB seç; KEPUB desteklenmiyor.")
        email, recipient = code_identity(mailer, options)
        return content, options, safe_filename(name), email, recipient

    def require_codes(request):
        mailer = request.app.state.mailer
        if not mailer.code_ready:
            raise ProviderError("mail_code_disabled", 503)
        return mailer

    @app.post("/web/mail/code/request", dependencies=dependencies, include_in_schema=False)
    async def request_mail_code(request: Request):
        mailer = require_codes(request)
        mailer.limit.take(("code-request", peer(request)), 6, 600)
        if mailer.lock.locked():
            raise ProviderError("mail_busy", 429, 20)
        async with mailer.lock:
            content, options, _name, email, recipient = await code_payload(request, mailer)
            request_id = options.get("request_id", "")
            if not isinstance(request_id, str) or not re.fullmatch(r"[a-f0-9]{32}", request_id):
                raise EpubError("Kod isteği geçersiz. Kod al düğmesini yeniden kullan.")
            previous = mailer.codes.duplicate(
                request_id, email, recipient, hashlib.sha256(content).hexdigest()
            )
            if previous:
                if previous.state not in ("issued", "delivery_unknown"):
                    raise ProviderError("mail_code_used", 409)
                return challenge_response(previous, getattr(app.state, "mail_preview", False))
            mailer.limit.take(("code-email", email), 1, 60)
            mailer.limit.take(("code-target", recipient), 6, 3600)
            mailer.reserve_outgoing()
            job, code = mailer.codes.issue(request_id, email, recipient, content)
            try:
                await run_in_threadpool(app.state.mail_code_sender, email, code)
            except ProviderError as error:
                if error.code == "mail_delivery_unknown":
                    job.state = "delivery_unknown"
                else:
                    job.state, job.otp_digest = "failed", b""
                    raise
            else:
                job.state = "issued"
            return challenge_response(job, getattr(app.state, "mail_preview", False))

    @app.post("/web/mail/code/send", dependencies=dependencies, include_in_schema=False)
    async def send_with_code(request: Request):
        mailer = require_codes(request)
        mailer.limit.take(("code-verify", peer(request)), 20, 600)
        if mailer.lock.locked():
            raise ProviderError("mail_busy", 429, 20)
        async with mailer.lock:
            content, options, name, email, recipient = await code_payload(request, mailer)
            job = mailer.codes.verify(
                options.get("challenge_id"), options.get("code"), email, recipient, content
            )
            mailer.reserve_outgoing()
            mailer.codes.consume(job)
            try:
                await run_in_threadpool(app.state.mail_sender, content, name, job.recipient)
            except ProviderError:
                job.state = "unknown"
                raise
            job.state = "accepted"
            return {"status": "accepted", "preview": getattr(app.state, "mail_preview", False)}
