import json
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.config import Settings
from app.errors import ProviderError
from app.mail_codes import MailCodes
from tests.test_epub_editor import HEADERS, make_epub

SAMPLE = make_epub()


@contextmanager
def code_client(**settings):
    values = dict(
        _env_file=None,
        mail_enabled=True,
        mail_code_enabled=True,
        smtp_username="owner@example.org",
        smtp_password="fake-password",
        mail_access_token="",
        source_interval_seconds=0,
    )
    values.update(settings)
    app = create_app(Settings(**values))
    with TestClient(app) as client:
        codes, sent = [], []
        app.state.mail_code_sender = lambda *args: codes.append(args)
        app.state.mail_sender = lambda *args: sent.append(args)
        yield client, app, codes, sent


def request_code(client, **changes):
    payload = changes.pop("payload", SAMPLE)
    filename = changes.pop("filename", "book.epub")
    headers = changes.pop("headers", HEADERS)
    data = dict(email="reader@example.org", recipient="reader@kindle.com", request_id="1" * 32)
    data.update(changes)
    return client.post(
        "/web/mail/code/request",
        headers=headers,
        files={"file": (filename, payload)},
        data={"options": json.dumps(data)},
    )


def send_code(client, identifier, code, **changes):
    payload = changes.pop("payload", SAMPLE)
    data = dict(
        email="reader@example.org",
        recipient="reader@kindle.com",
        challenge_id=identifier,
        code=code,
    )
    data.update(changes)
    return client.post(
        "/web/mail/code/send",
        headers=HEADERS,
        files={"file": ("book.epub", payload)},
        data={"options": json.dumps(data)},
    )


def test_one_code_one_file_one_send_without_admin_key():
    with code_client() as (client, app, codes, sent):
        config = client.get("/web/delivery/config", headers=HEADERS).json()
        assert config["mail_codes"] is True and config["mail"] is False
        result = request_code(client)
        assert result.status_code == 200
        data = result.json()
        assert "code" not in data and "email" not in data
        code = codes[0][1]
        assert len(codes) == 1 and codes[0][0] == "reader@example.org"
        assert len(code) == 6 and code.isascii() and code.isdigit()
        job = app.state.mailer.codes.jobs[data["challenge_id"]]
        assert not hasattr(job, "code") and len(job.otp_digest) == 32
        assert send_code(client, job.identifier, code).status_code == 200
        assert len(sent) == 1 and sent[0][0] == SAMPLE and sent[0][2] == "reader@kindle.com"
        assert send_code(client, job.identifier, code).json()["error"] == "mail_code_used"
        assert len(sent) == 1 and job.otp_digest == b""


@pytest.mark.parametrize("sender", ["", "delivery@example.org"])
def test_kindle_guide_uses_configured_sender_without_exposing_smtp_secrets(sender):
    with code_client(smtp_from=sender) as (client, _app, _codes, _sent):
        response = client.get("/web/delivery/config", headers=HEADERS)
        config = response.json()
        assert config["sender_email"] == (sender or "owner@example.org")
        assert "fake-password" not in response.text
        assert not any(key.startswith("smtp_") or "token" in key for key in config)
        assert client.get("/web/delivery/config").status_code == 403


def test_disabled_mail_does_not_advertise_a_sender():
    with code_client(mail_enabled=False) as (client, _app, _codes, _sent):
        assert client.get("/web/delivery/config", headers=HEADERS).json()["sender_email"] is None


def test_retried_request_does_not_send_second_email():
    with code_client() as (client, _app, codes, _sent):
        a, b = request_code(client), request_code(client)
        assert a.status_code == b.status_code == 200
        assert a.json()["challenge_id"] == b.json()["challenge_id"] and len(codes) == 1


@pytest.mark.parametrize(
    "changes,error",
    [
        ({"payload": make_epub("2.0")}, "mail_code_file_changed"),
        ({"email": "other@example.org"}, "mail_code_binding_changed"),
        ({"recipient": "other@kindle.com"}, "mail_code_binding_changed"),
    ],
)
def test_challenge_cannot_authorize_other_file_or_address(changes, error):
    with code_client() as (client, _app, codes, sent):
        identifier = request_code(client).json()["challenge_id"]
        result = send_code(client, identifier, codes[-1][1], **changes)
        assert result.status_code == 409 and result.json()["error"] == error and not sent


def test_five_wrong_attempts_block_even_the_correct_code():
    with code_client() as (client, _app, codes, sent):
        identifier = request_code(client).json()["challenge_id"]
        code = codes[-1][1]
        wrong = "999999" if code != "999999" else "000000"
        for _ in range(4):
            assert send_code(client, identifier, wrong).json()["error"] == "mail_code_invalid"
        assert send_code(client, identifier, wrong).json()["error"] == "mail_code_attempts"
        assert send_code(client, identifier, code).json()["error"] == "mail_code_attempts"
        assert not sent


def test_expired_code_is_removed_and_cannot_send():
    with code_client() as (client, app, codes, sent):
        identifier = request_code(client).json()["challenge_id"]
        app.state.mailer.codes.jobs[identifier].expires = time.monotonic() - 1
        assert send_code(client, identifier, codes[-1][1]).status_code == 410
        assert identifier not in app.state.mailer.codes.jobs and not sent


@pytest.mark.parametrize(
    "settings",
    [
        {"mail_code_enabled": False},
        {"mail_enabled": False},
        {"smtp_password": ""},
        {"smtp_starttls": False, "smtp_port": 587},
    ],
)
def test_opt_in_and_secure_smtp_required(settings):
    with code_client(**settings) as (client, _app, codes, sent):
        assert request_code(client).status_code == 503 and not codes and not sent
        assert client.get("/healthz").status_code == 200


def test_existing_provider_auth_and_origin_guard_are_preserved():
    with code_client(auth_token="existing-provider-key") as (client, _app, codes, _sent):
        assert request_code(client).status_code == 401
        auth = {**HEADERS, "Authorization": "Bearer existing-provider-key"}
        assert (
            request_code(client, headers={**auth, "Origin": "https://evil.example"}).status_code
            == 403
        )
        assert request_code(client, headers=auth).status_code == 200 and len(codes) == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"email": "reader@kindle.com"},
        {"email": "a@example.org\r\nBcc: b@example.org"},
        {"recipient": "victim@example.org"},
        {"filename": "book.kepub.epub"},
    ],
)
def test_invalid_email_unverified_normal_recipient_and_kepub_rejected(changes):
    with code_client() as (client, _app, codes, sent):
        assert request_code(client, **changes).status_code == 422 and not codes and not sent


def test_recipient_allowlist_is_preserved():
    with code_client(mail_allowed_recipients="allowed@kindle.com") as (client, _app, codes, _sent):
        assert request_code(client).status_code == 403 and not codes


def test_code_request_cooldown_prevents_spam():
    with code_client() as (client, _app, codes, _sent):
        assert request_code(client).status_code == 200
        result = request_code(client, request_id="2" * 32)
        assert result.status_code == 429 and int(result.headers["retry-after"]) > 0
        assert len(codes) == 1


def test_code_and_book_share_daily_smtp_budget():
    with code_client(mail_daily_limit=2) as (client, _app, codes, sent):
        identifier = request_code(client).json()["challenge_id"]
        assert send_code(client, identifier, codes[-1][1]).status_code == 200
        result = request_code(client, email="second@example.org", request_id="2" * 32)
        assert result.status_code == 429 and len(codes) == len(sent) == 1


def test_unknown_delivery_consumes_code_without_automatic_retry():
    with code_client() as (client, app, codes, sent):
        identifier = request_code(client).json()["challenge_id"]

        def fail(*args):
            sent.append(args)
            raise ProviderError("mail_delivery_unknown", 502)

        app.state.mail_sender = fail
        assert send_code(client, identifier, codes[-1][1]).status_code == 502
        assert send_code(client, identifier, codes[-1][1]).status_code == 409 and len(sent) == 1


def test_code_email_unknown_result_is_explicit_and_arrived_code_still_works():
    with code_client() as (client, app, codes, sent):

        def ambiguous(*args):
            codes.append(args)
            raise ProviderError("mail_delivery_unknown", 502)

        app.state.mail_code_sender = ambiguous
        result = request_code(client).json()
        assert result["delivery"] == "unknown"
        assert send_code(client, result["challenge_id"], codes[-1][1]).status_code == 200
        assert len(sent) == 1


def test_concurrent_requests_send_one_book_only():
    with code_client() as (client, app, codes, sent):
        identifier = request_code(client).json()["challenge_id"]

        def slow(*args):
            time.sleep(0.1)
            sent.append(args)

        app.state.mail_sender = slow
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = [pool.submit(send_code, client, identifier, codes[-1][1]) for _ in range(2)]
            statuses = sorted(item.result().status_code for item in results)
        assert statuses[0] == 200 and statuses[1] in (409, 429) and len(sent) == 1


def test_new_code_supersedes_old_code_and_store_is_bounded():
    store = MailCodes()
    a, code_a = store.issue("1", "reader@example.org", "reader@kindle.com", SAMPLE)
    a.state = "issued"
    b, code_b = store.issue("2", a.email, a.recipient, SAMPLE)
    b.state = "issued"
    with pytest.raises(ProviderError):
        store.verify(a.identifier, code_a, a.email, a.recipient, SAMPLE)
    assert store.verify(b.identifier, code_b, b.email, b.recipient, SAMPLE) is b
    for index in range(62):
        store.issue(str(index), str(index) + "@example.org", a.recipient, SAMPLE)
    with pytest.raises(ProviderError):
        store.issue("next", "another@example.org", a.recipient, SAMPLE)
    store.close()
    assert not store.jobs


def test_short_and_legacy_reader_paths_and_hashed_assets():
    with code_client() as (client, _app, _codes, _sent):
        short, long = client.get("/k"), client.get("/receive")
        assert short.status_code == long.status_code == 200 and short.content == long.content
        assert (
            short.headers["x-frame-options"] == "DENY"
            and short.headers["cache-control"] == "no-store"
        )
        assert "__ASSET_TAG__" not in short.text and "/assets/receive.js?v=" in short.text
        assert "/assets/app.js?v=" in client.get("/").text


def test_asset_url_changes_when_bundle_changes(tmp_path, monkeypatch):
    from app import assets

    (tmp_path / "index.html").write_text("/assets/app.js?v=__ASSET_TAG__", encoding="utf-8")
    script = tmp_path / "app.js"
    script.write_text("const version = 1;", encoding="utf-8")
    monkeypatch.setattr(assets, "STATIC", tmp_path)
    before = assets.render_html("index.html")
    script.write_text("const version = 2;", encoding="utf-8")
    assert before != assets.render_html("index.html")
