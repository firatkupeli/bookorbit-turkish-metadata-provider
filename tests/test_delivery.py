import io
import json
import smtplib
import time
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.api import create_app
from app.config import Settings
from app.delivery import MAIL_BYTES, Mailer, ReaderQueue, WindowLimit
from app.errors import ProviderError
from tests.test_epub_editor import HEADERS, make_epub

KEY = "local-test-sending-key-123456789"


@contextmanager
def delivery_client(**values):
    config = dict(
        _env_file=None,
        source_interval_seconds=0,
        smtp_username="owner@example.org",
        smtp_password="example-app-password",
        mail_access_token=KEY,
    )
    config.update(values)
    app = create_app(Settings(**config))
    with TestClient(app) as client:
        sent = []
        app.state.mail_sender = lambda *args: sent.append(args)
        yield client, app, sent


def session(client):
    response = client.post("/web/reader/session", headers=HEADERS)
    assert response.status_code == 200
    return response.json()


def send(client, code, payload=None, filename="Şehit.epub"):
    return client.post(
        "/web/reader/send",
        headers={**HEADERS, "X-Reader-Code": code},
        files={"file": (filename, make_epub() if payload is None else payload)},
        data={"options": "{}"},
    )


def mail(
    client,
    *,
    recipient="reader@kindle.com",
    request_id="a" * 32,
    payload=None,
    filename="kitap.epub",
    key=KEY,
):
    return client.post(
        "/web/mail/send",
        headers={**HEADERS, "X-Kunye-Mail-Key": key},
        files={"file": (filename, make_epub() if payload is None else payload)},
        data={"options": json.dumps({"recipient": recipient, "request_id": request_id})},
    )


def test_pair_send_poll_download_and_close():
    payload = make_epub()
    with delivery_client() as (client, app, _sent):
        s = session(client)
        assert len(s["code"]) == 6 and len(s["receiver"]) > 32
        headers = {**HEADERS, "X-Reader-Token": s["receiver"]}
        assert client.get("/web/reader/poll", headers=headers).json()["file"] is None
        assert send(client, s["code"], payload).status_code == 200
        file = client.get("/web/reader/poll", headers=headers).json()["file"]
        response = client.get(file["url"])
        assert response.content == payload
        assert "filename*=UTF-8''" in response.headers["content-disposition"]
        assert response.headers["cache-control"] == "no-store"
        assert send(client, s["code"]).status_code == 409
        assert client.post("/web/reader/close", headers=headers).status_code == 200
        assert client.get(file["url"]).status_code == 404
        assert not list(__import__("pathlib").Path(app.state.reader_queue.directory.name).iterdir())


def test_sessions_are_isolated_and_secret_required():
    with delivery_client() as (client, _app, _sent):
        a, b = session(client), session(client)
        assert a["receiver"] != b["receiver"] and a["code"] != b["code"]
        assert send(client, a["code"]).status_code == 200
        assert client.get("/web/reader/poll", headers=HEADERS).status_code == 404
        # The short sender code cannot read or download an incoming book.
        assert (
            client.get(
                "/web/reader/poll", headers={**HEADERS, "X-Reader-Token": a["code"]}
            ).status_code
            == 404
        )
        result = client.get(
            "/web/reader/poll", headers={**HEADERS, "X-Reader-Token": b["receiver"]}
        ).json()
        assert result["file"] is None
        assert client.get("/web/reader/download/unknown").status_code == 404


def test_expired_session_deletes_file_and_rejects_sender():
    with delivery_client() as (client, app, _sent):
        s = session(client)
        assert send(client, s["code"]).status_code == 200
        path = app.state.reader_queue.sessions[s["code"]].path
        app.state.reader_queue.sessions[s["code"]].expires = time.monotonic() - 1
        assert send(client, s["code"]).status_code == 404
        assert not path.exists()


def test_qr_is_png_and_preserves_https_proxy_origin():
    with delivery_client() as (client, _app, _sent):
        s = session(client)
        headers = {**HEADERS, "X-Reader-Token": s["receiver"]}
        response = client.get("/web/reader/qr?origin=https://testserver", headers=headers)
        assert response.status_code == 200
        with Image.open(io.BytesIO(response.content)) as image:
            assert image.format == "PNG" and image.width > 100
        assert (
            client.get("/web/reader/qr?origin=https://evil.example", headers=headers).status_code
            == 400
        )


def test_pairing_does_not_require_provider_key_but_sender_does():
    with delivery_client(auth_token="existing-provider-key") as (client, _app, _sent):
        s = session(client)
        assert send(client, s["code"]).status_code == 401
        assert client.post("/web/reader/session").status_code == 403
        assert (
            client.post(
                "/web/reader/session", headers={**HEADERS, "Origin": "https://evil.example"}
            ).status_code
            == 403
        )
        assert client.get("/receive").status_code == 200


def test_bad_epub_rejected_and_session_remains_empty():
    with delivery_client() as (client, app, _sent):
        s = session(client)
        assert send(client, s["code"], b"not-a-zip").status_code == 422
        assert app.state.reader_queue.sessions[s["code"]].path is None


def test_reader_disabled_and_creation_limits():
    with delivery_client(reader_transfer_enabled=False) as (client, _app, _sent):
        assert client.post("/web/reader/session", headers=HEADERS).status_code == 503
    with delivery_client() as (client, _app, _sent):
        for _ in range(6):
            session(client)
        assert client.post("/web/reader/session", headers=HEADERS).status_code == 429


def test_queue_budget_and_cleanup_on_shutdown(monkeypatch):
    import app.delivery as delivery

    store = ReaderQueue()
    directory = store.directory.name
    try:
        first, second = store.create("a"), store.create("b")
        monkeypatch.setattr(delivery, "QUEUE_BYTES", 10)
        store.stage(first, b"123456", "a.epub")
        with pytest.raises(ProviderError) as error:
            store.stage(second, b"123456", "b.epub")
        assert error.value.status == 429 and second.path is None
    finally:
        store.close()
    assert not __import__("pathlib").Path(directory).exists()


@pytest.mark.parametrize(
    "config",
    [
        {},
        {"mail_enabled": True, "mail_access_token": "short"},
        {"mail_enabled": True, "smtp_starttls": False},
        {"mail_enabled": True, "smtp_password": ""},
    ],
)
def test_mail_disabled_or_incomplete_never_sends(config):
    with delivery_client(**config) as (client, _app, sent):
        assert mail(client).status_code == 503
        assert not sent
        assert client.get("/healthz").status_code == 200


def test_mail_requires_separate_owner_key():
    with delivery_client(mail_enabled=True) as (client, _app, sent):
        assert mail(client, key="incorrect").status_code == 401
        assert not sent


def test_smtp_success_and_idempotent_retry():
    with delivery_client(mail_enabled=True) as (client, _app, sent):
        assert mail(client).json()["status"] == "accepted"
        assert mail(client).json()["status"] == "accepted"
        assert len(sent) == 1
        assert sent[0][2] == "reader@kindle.com"
        assert mail(client, request_id="b" * 32).status_code == 429


@pytest.mark.parametrize(
    "recipient", ["", "a@example.org\r\nBcc: b@example.org", "a@b.com,b@b.com", "Name <a@b.com>"]
)
def test_mail_rejects_invalid_recipient(recipient):
    with delivery_client(mail_enabled=True) as (client, _app, sent):
        assert mail(client, recipient=recipient).status_code == 422
        assert not sent


def test_mail_recipient_allowlist_and_kepub_rejected():
    with delivery_client(mail_enabled=True, mail_allowed_recipients="allowed@kindle.com") as (
        client,
        _app,
        sent,
    ):
        assert mail(client).status_code == 403
        assert (
            mail(client, recipient="allowed@kindle.com", filename="book.kepub.epub").status_code
            == 422
        )
        assert not sent


def test_failed_delivery_is_not_repeated_with_same_id():
    with delivery_client(mail_enabled=True) as (client, app, _sent):
        attempts = []

        def fail(*_args):
            attempts.append(1)
            raise ProviderError("mail_delivery_unknown", 502)

        app.state.mail_sender = fail
        assert mail(client).status_code == 502
        assert mail(client).status_code == 409
        assert len(attempts) == 1


def test_mail_size_limit(monkeypatch):
    monkeypatch.setattr("app.delivery.MAIL_BYTES", 10)
    with delivery_client(mail_enabled=True) as (client, _app, sent):
        assert mail(client).status_code == 422 and not sent
    assert MAIL_BYTES < 18 * 1024 * 1024


@pytest.mark.parametrize("kind", ["book", "code"])
def test_smtp_starttls_before_login_and_attachment_integrity(monkeypatch, kind):
    events = []

    class SMTP:
        def __init__(self, host, port, **kwargs):
            assert host == "smtp.gmail.com" and port == 587 and kwargs["timeout"] == 20

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def ehlo(self):
            events.append("ehlo")

        def starttls(self, context):
            assert context.check_hostname
            events.append("tls")

        def login(self, username, password):
            assert events == ["ehlo", "tls", "ehlo"]
            assert username == "owner@example.org" and password == "abcd"
            events.append("login")

        def send_message(self, message):
            assert events[-1] == "login"
            assert message["To"] == (
                "reader@kindle.com" if kind == "book" else "reader@example.org"
            )
            if kind == "book":
                attachment = next(message.iter_attachments())
                assert attachment.get_payload(decode=True) == b"book-bytes"
                assert attachment.get_filename() == "Şehit.epub"
            else:
                assert not list(message.iter_attachments())
                assert "012345" in message.get_content() and "10 dakika" in message.get_content()
            events.append("send")
            return {}

    monkeypatch.setattr(smtplib, "SMTP", SMTP)
    mailer = Mailer(
        Settings(
            _env_file=None,
            mail_enabled=True,
            smtp_username="owner@example.org",
            smtp_password="ab cd",
            mail_access_token=KEY,
        )
    )
    if kind == "book":
        mailer.send(b"book-bytes", "Şehit.epub", "reader@kindle.com")
    else:
        mailer.send_code("reader@example.org", "012345")
    assert events[-1] == "send"


def test_limiter_has_bounded_memory():
    limiter = WindowLimit()
    for index in range(600):
        limiter.take(index, 1, 600)
    assert len(limiter.buckets) == 512


@pytest.mark.parametrize(
    "failure, expected",
    [
        (smtplib.SMTPAuthenticationError(535, b"secret detail"), "mail_auth_failed"),
        (smtplib.SMTPNotSupportedError("no STARTTLS"), "mail_delivery_unknown"),
        (smtplib.SMTPServerDisconnected("after DATA"), "mail_delivery_unknown"),
    ],
)
def test_smtp_failures_do_not_expose_details_or_retry(monkeypatch, failure, expected):
    def fail(*_args, **_kwargs):
        raise failure

    monkeypatch.setattr(smtplib, "SMTP", fail)
    mailer = Mailer(Settings(_env_file=None))
    with pytest.raises(ProviderError) as result:
        mailer.send(b"book", "book.epub", "reader@kindle.com")
    assert result.value.code == expected
    assert "secret" not in str(result.value)


def test_kepub_download_keeps_extension_for_older_reader_browsers():
    with delivery_client() as (client, _app, _sent):
        s = session(client)
        assert send(client, s["code"], filename="kitap.kepub.epub").status_code == 200
        file = client.get(
            "/web/reader/poll", headers={**HEADERS, "X-Reader-Token": s["receiver"]}
        ).json()["file"]
        assert "filename=book.kepub.epub;" in client.get(file["url"]).headers["content-disposition"]


def test_full_tmpfs_returns_clear_error_without_retaining_book(monkeypatch):
    async def no_space(*_args, **_kwargs):
        raise OSError("no space left")

    monkeypatch.setattr("app.web.upload", no_space)
    with delivery_client() as (client, app, _sent):
        s = session(client)
        response = send(client, s["code"])
        assert response.status_code == 507
        assert response.json() == {"error": "reader_storage_full"}
        assert app.state.reader_queue.sessions[s["code"]].path is None
        assert client.get("/healthz").status_code == 200
