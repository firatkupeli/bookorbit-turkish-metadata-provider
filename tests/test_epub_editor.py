import base64
import io
import json
import zipfile
from xml.etree.ElementTree import ParseError

import httpx
import pytest
from defusedxml.common import DefusedXmlException
from fastapi.testclient import TestClient

from app.api import create_app
from app.config import Settings
from app.epub import DC, OPF, EpubDocument, EpubError, EpubMetadata
from app.models import Book

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII="
)
HEADERS = {"X-BookOrbit-Web": "1"}


def make_epub(version="3.0", *, cover=True, drm=False, extra=None):
    out = io.BytesIO()
    role = (
        '<meta refines="#trl" property="role" scheme="marc:relators">trl</meta>'
        if version.startswith("3")
        else ""
    )
    attribute = 'opf:role="trl"' if version.startswith("2") else ""
    opf = f'''<?xml version="1.0" encoding="UTF-8"?>
    <package xmlns="{OPF}" xmlns:dc="{DC}" xmlns:opf="{OPF}"
      xmlns:unused="urn:preserve-me" version="{version}" unique-identifier="uid">
      <metadata><dc:title id="title">Eski Başlık</dc:title><dc:creator>Eski Yazar</dc:creator>
      <dc:identifier id="uid">urn:uuid:stay-the-same</dc:identifier>
      <dc:identifier id="isbn">9786255539007</dc:identifier>
      <dc:language>tr</dc:language><dc:publisher>Eski Yayınevi</dc:publisher>
      <dc:date>2020-01-01</dc:date>
      <dc:contributor id="trl" {attribute}>Eski Çevirmen</dc:contributor>{role}
      <dc:contributor opf:role="edt">Editör Korunur</dc:contributor>
      <meta name="custom" content="koru"/>
      {'<meta name="cover" content="cover"/>' if cover else ""}</metadata>
      <manifest><item id="chapter" href="text/chapter.xhtml" media-type="application/xhtml+xml"/>
      {
        (
            '<item id="cover" href="images/cover.png" media-type="image/png" '
            'properties="cover-image"/>'
        )
        if cover
        else ""
    }
      <item id="font" href="font.otf" media-type="font/otf"/></manifest>
      <spine><itemref idref="chapter"/></spine></package>'''
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr(
            "META-INF/container.xml",
            '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">'
            '<rootfiles><rootfile full-path="OEBPS/content.opf" '
            'media-type="application/oebps-package+xml"/></rootfiles></container>',
        )
        z.writestr("OEBPS/content.opf", opf)
        z.writestr(
            "OEBPS/text/chapter.xhtml",
            '<html xmlns="http://www.w3.org/1999/xhtml"><body>İçerik: ş ğ ı İ ö ü ç</body></html>',
        )
        z.writestr("OEBPS/font.otf", b"UNCHANGED-OBFUSCATED-FONT")
        if cover:
            z.writestr("OEBPS/images/cover.png", PNG)
        if drm:
            z.writestr(
                "META-INF/encryption.xml",
                '<encryption xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">'
                '<EncryptionMethod xmlns="http://www.w3.org/2001/04/xmlenc#" '
                'Algorithm="http://www.idpf.org/2008/embedding"/></encryption>',
            )
    if extra:
        entries = contents(out.getvalue())
        entries.update(extra)
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for name, data in entries.items():
                z.writestr(name, data)
    return out.getvalue()


def contents(payload):
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        assert z.testzip() is None
        return {name: z.read(name) for name in z.namelist()}


@pytest.mark.parametrize("version", ["2.0", "3.0", "3.3"])
def test_roundtrip_preserves_book_and_roles(version):
    original = make_epub(version, drm=True)
    before = contents(original)
    with EpubDocument(original) as book:
        data = book.metadata_dict()
        assert data["translators"] == ["Eski Çevirmen"]
        data.update(
            title="Şehit! & Öyküler <2026>",
            authors=["Kaveh Akbar", "İlhan Şahin"],
            translators=["Berkan M. Şimşek"],
            description="Birinci paragraf.\n\nİkinci paragraf.",
            publisher="Holden Kitap",
            published_date="2025-02-27",
        )
        result = book.write(EpubMetadata(**data))
    after = contents(result)
    assert set(before) == set(after)
    assert all(before[name] == after[name] for name in before if name != "OEBPS/content.opf")
    assert b'xmlns:unused="urn:preserve-me"' in after["OEBPS/content.opf"]
    assert "Editör Korunur" in after["OEBPS/content.opf"].decode()
    with EpubDocument(result) as book:
        assert book.metadata_dict() == data
        assert book.original_primary == "urn:uuid:stay-the-same"
    with zipfile.ZipFile(io.BytesIO(result)) as z:
        assert z.infolist()[0].filename == "mimetype"
        assert z.infolist()[0].compress_type == zipfile.ZIP_STORED


@pytest.mark.parametrize("has_cover", [False, True])
@pytest.mark.parametrize("version", ["2.0", "3.0"])
def test_cover_is_embedded_without_changing_chapters(has_cover, version):
    original = make_epub(version, cover=has_cover)
    with EpubDocument(original) as book:
        result = book.write(EpubMetadata(**book.metadata_dict()), PNG)
    assert (
        contents(original)["OEBPS/text/chapter.xhtml"]
        == contents(result)["OEBPS/text/chapter.xhtml"]
    )
    with EpubDocument(result) as book:
        assert book.current_cover() is not None
        assert book.preview().startswith("data:image/png;base64,")


@pytest.mark.parametrize(
    "extra",
    [
        {"../outside": b"no"},
        {"C:/outside": b"no"},
        {"META-INF/signatures.xml": b"signed"},
        {"META-INF/container.xml": '<!DOCTYPE x [<!ENTITY y "attack">]><container>&y;</container>'},
        {"META-INF/container.xml": "<container"},
        {
            "META-INF/encryption.xml": '<x xmlns="http://www.w3.org/2001/04/xmlenc#">'
            '<EncryptionMethod Algorithm="DRM"/></x>'
        },
    ],
)
def test_unsafe_archive_rejected(extra):
    with pytest.raises((EpubError, DefusedXmlException, ParseError)):
        with EpubDocument(make_epub(extra=extra)):
            pass


@pytest.mark.parametrize("value", ["0000000000", "9786255539008", "１２３４５６７８９０"])
def test_invalid_isbn_not_written(value):
    with pytest.raises(ValueError):
        EpubMetadata(title="Kitap", isbn=value)


def test_unique_identifier_is_never_rewritten():
    original = make_epub()
    parts = contents(original)
    parts["OEBPS/content.opf"] = parts["OEBPS/content.opf"].replace(
        b"urn:uuid:stay-the-same", b"urn:isbn:9786255539007"
    )
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)
    with EpubDocument(out.getvalue()) as book:
        data = book.metadata_dict()
        data["isbn"] = "9786052957929"
        with pytest.raises(EpubError, match="ana kimli"):
            book.write(EpubMetadata(**data))


def test_web_upload_export_and_same_origin(client):
    api, _ = client
    original = make_epub()
    read = api.post("/web/epub/read", files={"file": ("kitap.epub", original)}, headers=HEADERS)
    assert read.status_code == 200, read.text
    data = read.json()["metadata"]
    data["title"] = "Yeni Türkçe Başlık"
    exported = api.post(
        "/web/epub/export",
        files={"file": ("kitap.epub", original)},
        data={"options": json.dumps({"metadata": data})},
        headers=HEADERS,
    )
    assert exported.status_code == 200, exported.text
    assert exported.headers["content-type"] == "application/epub+zip"
    assert exported.headers["cache-control"] == "no-store"
    with EpubDocument(exported.content) as book:
        assert book.metadata_dict()["title"] == data["title"]
    assert api.post("/web/epub/read", files={"file": ("kitap.epub", original)}).status_code == 403
    assert (
        api.post(
            "/web/epub/read",
            files={"file": ("kitap.epub", original)},
            headers={**HEADERS, "Origin": "https://evil.example"},
        ).status_code
        == 403
    )


def test_unauthorized_web_is_rejected_before_reading_upload():
    with TestClient(create_app(Settings(_env_file=None, auth_token="secret"))) as api:
        assert api.post("/web/epub/read", headers=HEADERS, content=b"junk").status_code == 401
        assert api.get("/").status_code == 200
        assert api.get("/assets/app.js").status_code == 200
        assert api.get("/assets/config.py").status_code == 404


@pytest.mark.parametrize("payload", [b"notzip", b"PK\x03\x04broken"])
def test_bad_upload_is_user_error(client, payload):
    api, _ = client
    assert (
        api.post(
            "/web/epub/read", files={"file": ("book.epub", payload)}, headers=HEADERS
        ).status_code
        == 422
    )


def test_cover_only_fetches_source_selected_host():
    urls = []

    def handler(request):
        urls.append(str(request.url))
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(200, content=PNG, headers={"content-type": "image/png"})

    with TestClient(
        create_app(
            Settings(_env_file=None, source_interval_seconds=0), httpx.MockTransport(handler)
        )
    ) as api:
        service = api.app.state.service
        book = Book(
            providerId="kitapyurdu:711075",
            title="Şehit!",
            url="https://www.kitapyurdu.com/kitap/sehit/711075.html",
            cover="https://img.kitapyurdu.com/example.png",
        )
        service.cache.put(service.cache.books, book.providerId, book)
        assert api.get("/web/cover/kitapyurdu:711075", headers=HEADERS).content == PNG
        book.cover = "https://example.com/private.png"
        service.cache.put(service.cache.books, book.providerId, book)
        assert api.get("/web/cover/kitapyurdu:711075", headers=HEADERS).status_code == 502
        assert not any("example.com" in url for url in urls)


def repack(entries):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def test_namespace_bindings_subtitle_and_author_refinements_are_preserved():
    entries = contents(make_epub())
    opf = entries["OEBPS/content.opf"].decode()
    opf = opf.replace(
        "<metadata>",
        '<metadata xmlns="urn:other-default"><opf:meta name="custom-default" content="keep"/>',
    )
    # Prefix the actual OPF metadata container while leaving a different default namespace.
    opf = opf.replace("<metadata ", "<opf:metadata ").replace("</metadata>", "</opf:metadata>")
    # The original unprefixed role metas need OPF prefixes under this different default.
    opf = opf.replace("<meta ", "<opf:meta ").replace("</meta>", "</opf:meta>")
    opf = opf.replace(
        '<dc:title id="title">',
        '<dc:title id="subtitle">Alt Başlık</dc:title>'
        '<opf:meta refines="#subtitle" property="title-type">subtitle</opf:meta>'
        '<opf:meta refines="#title" property="title-type">main</opf:meta>'
        '<dc:title id="title">',
    )
    entries["OEBPS/content.opf"] = opf.encode()
    with EpubDocument(repack(entries)) as book:
        data = book.metadata_dict()
        assert data["title"] == "Eski Başlık"
        data.update(title="Yeni Başlık", authors=["Yeni Yazar"], translators=["Yeni Çevirmen"])
        result = book.write(EpubMetadata(**data))
    with EpubDocument(result) as book:
        assert book.metadata_dict() == data
        assert "Alt Başlık" in book.document.toxml()
        assert 'xmlns="urn:other-default"' in book.document.toxml()


def test_retained_author_keeps_sort_name():
    entries = contents(make_epub())
    entries["OEBPS/content.opf"] = entries["OEBPS/content.opf"].replace(
        b"<dc:creator>Eski Yazar</dc:creator>",
        b'<dc:creator id="aut1">Eski Yazar</dc:creator>'
        b'<meta refines="#aut1" property="file-as">Yazar, Eski</meta>',
    )
    with EpubDocument(repack(entries)) as book:
        data = book.metadata_dict()
        data["authors"].append("İkinci Yazar")
        result = book.write(EpubMetadata(**data))
    with EpubDocument(result) as book:
        assert "Yazar, Eski" in book.document.toxml()
        assert book.metadata_dict()["authors"] == data["authors"]


def test_cover_cannot_overwrite_chapter_bytes():
    entries = contents(make_epub())
    entries["OEBPS/content.opf"] = entries["OEBPS/content.opf"].replace(
        b'href="images/cover.png"', b'href="text/chapter.xhtml"'
    )
    with EpubDocument(repack(entries)) as book:
        with pytest.raises(EpubError, match="JPEG"):
            book.write(EpubMetadata(**book.metadata_dict()), PNG)


def test_unknown_encryption_cannot_hide_without_algorithm():
    with pytest.raises(EpubError, match="DRM"):
        EpubDocument(make_epub(extra={"META-INF/encryption.xml": "<encryption/>"}))


def test_expanded_size_and_file_count_limits(monkeypatch):
    monkeypatch.setattr("app.epub.MAX_EXPANDED", 100)
    with pytest.raises(EpubError, match="128 MiB"):
        EpubDocument(make_epub())


def test_oversized_upload_is_rejected(client, monkeypatch):
    api, _ = client
    monkeypatch.setattr("app.web.MAX_UPLOAD", 100)
    assert (
        api.post(
            "/web/epub/read", files={"file": ("book.epub", b"x" * 101)}, headers=HEADERS
        ).status_code
        == 413
    )


@pytest.mark.parametrize("origin", ["https://[broken", "null", "https://evil.example"])
def test_invalid_origins_are_rejected(client, origin):
    api, _ = client
    assert (
        api.post(
            "/web/epub/read", content=b"not-read", headers={**HEADERS, "Origin": origin}
        ).status_code
        == 403
    )


@pytest.mark.parametrize(
    "date",
    [
        "2026-02-30",
        "2026-13",
        "2026/01/01",
        "2026-02-30T00:00:00Z",
        "2026-01-01T25:00:00Z",
        "2026-01-01T00:00:00+05:90",
        "2026-01-01T00:00:00+24:00",
    ],
)
def test_invalid_dates_rejected(date):
    with pytest.raises(ValueError):
        EpubMetadata(title="Kitap", published_date=date)


@pytest.mark.parametrize("version", ["2.0", "3.0"])
@pytest.mark.parametrize(
    "date",
    [
        "2020",
        "2020-01",
        "2020-01-01T00:00:00Z",
        "2020-01-01T00:00:00+00:00",
        "2020-01-01T12:30:45+03:00",
        "2020-01-01T12:30:45-05:30",
        "2020-01-01T12:30:45.123456789+03:00",
        "2020-01-01T12:30Z",
        "2020-01-01T12:30:45",
    ],
)
def test_web_export_preserves_kept_publication_date(client, version, date):
    api, _ = client
    entries = contents(make_epub(version))
    entries["OEBPS/content.opf"] = entries["OEBPS/content.opf"].replace(
        b"<dc:date>2020-01-01</dc:date>", f"<dc:date>{date}</dc:date>".encode()
    )
    original = repack(entries)
    response = api.post("/web/epub/read", files={"file": ("book.epub", original)}, headers=HEADERS)
    assert response.status_code == 200
    metadata = response.json()["metadata"]
    metadata["publisher"] = "Yeni Yayınevi"
    response = api.post(
        "/web/epub/export",
        files={"file": ("book.epub", original)},
        data={"options": json.dumps({"metadata": metadata})},
        headers=HEADERS,
    )
    assert response.status_code == 200
    with EpubDocument(response.content) as book:
        assert book.metadata_dict()["published_date"] == date
        assert book.metadata_dict()["publisher"] == "Yeni Yayınevi"
    after = contents(response.content)
    assert all(after[name] == data for name, data in entries.items() if name != "OEBPS/content.opf")


@pytest.mark.parametrize(
    ("updates", "messages"),
    [
        ({"isbn": "9786255539008"}, ["ISBN:", "kontrol basamağı"]),
        ({"published_date": "2026/01/01"}, ["Yayın tarihi:", "ISO 8601"]),
        ({"published_date": "2026-02-30"}, ["Yayın tarihi:", "Takvimde geçerli"]),
        ({"language": "tr_TR"}, ["Dil kodu:", "tr veya tr-TR"]),
        ({"title": " "}, ["Kitap adı:", "boş bırakılamaz"]),
        ({"description": "x" * 50001}, ["Açıklama:", "50000 karakter"]),
        ({"authors": ["x" * 301]}, ["Yazarlar:", "1–300 karakter"]),
        (
            {"isbn": "bad-isbn", "language": "tr_TR"},
            ["ISBN:", "Dil kodu:"],
        ),
    ],
)
def test_web_export_reports_specific_invalid_metadata_fields(client, updates, messages):
    api, _ = client
    original = make_epub()
    with EpubDocument(original) as book:
        metadata = book.metadata_dict()
    metadata.update(updates)
    response = api.post(
        "/web/epub/export",
        files={"file": ("book.epub", original)},
        data={"options": json.dumps({"metadata": metadata})},
        headers=HEADERS,
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "invalid_epub"
    assert all(message in body["message"] for message in messages)
    assert "bad-isbn" not in body["message"]
    assert "Value error," not in body["message"]


@pytest.mark.parametrize("version", ["2.0", "3.0"])
@pytest.mark.parametrize(
    ("date", "expected"),
    [
        ("27.02.2025", "2025-02-27"),
        ("3.5.2025", "2025-05-03"),
        ("01.02.2025", "2025-02-01"),
        ("29.02.2024", "2024-02-29"),
        ("29.02.2000", "2000-02-29"),
        ("01.01.0001", "0001-01-01"),
        (" 27.02.2025 ", "2025-02-27"),
    ],
)
def test_web_export_normalizes_selected_dotted_date(client, version, date, expected):
    api, _ = client
    original = make_epub(version)
    with EpubDocument(original) as book:
        metadata = book.metadata_dict()
    metadata["published_date"] = date
    result = api.post(
        "/web/epub/export",
        files={"file": ("book.epub", original)},
        data={"options": json.dumps({"metadata": metadata, "preserve_published_date": False})},
        headers=HEADERS,
    )
    assert result.status_code == 200
    with EpubDocument(result.content) as book:
        assert book.metadata_dict()["published_date"] == expected
    before, after = contents(original), contents(result.content)
    assert all(before[name] == after[name] for name in before if name != "OEBPS/content.opf")


@pytest.mark.parametrize(
    "date",
    [
        "31.02.2025",
        "29.02.2025",
        "29.02.1900",
        "00.01.2025",
        "01.00.2025",
        "01.13.2025",
        "32.01.2025",
        "01.01.0000",
        "01.02.25",
        "1/2/2025",
    ],
)
def test_web_export_does_not_guess_or_roll_over_invalid_dates(client, date):
    api, _ = client
    original = make_epub()
    with EpubDocument(original) as book:
        metadata = book.metadata_dict()
    metadata["published_date"] = date
    result = api.post(
        "/web/epub/export",
        files={"file": ("book.epub", original)},
        data={"options": json.dumps({"metadata": metadata, "preserve_published_date": False})},
        headers=HEADERS,
    )
    assert result.status_code == 422
    assert "Yayın tarihi:" in result.json()["message"]


@pytest.mark.parametrize("version", ["2.0", "3.0"])
@pytest.mark.parametrize("preserve", [True, False])
def test_keep_and_use_are_distinct_for_an_original_dotted_date(client, version, preserve):
    api, _ = client
    entries = contents(make_epub(version))
    entries["OEBPS/content.opf"] = entries["OEBPS/content.opf"].replace(
        b"<dc:date>2020-01-01</dc:date>", b"<dc:date>27.02.2025</dc:date>"
    )
    original = repack(entries)
    with EpubDocument(original) as book:
        metadata = book.metadata_dict()
    metadata["publisher"] = "Yeni Yayınevi"
    result = api.post(
        "/web/epub/export",
        files={"file": ("book.epub", original)},
        data={"options": json.dumps({"metadata": metadata, "preserve_published_date": preserve})},
        headers=HEADERS,
    )
    assert result.status_code == 200
    with EpubDocument(result.content) as book:
        assert book.metadata_dict()["published_date"] == (
            "27.02.2025" if preserve else "2025-02-27"
        )
        assert book.metadata_dict()["publisher"] == "Yeni Yayınevi"


@pytest.mark.parametrize("original_date", ["31.02.2025", "yaklaşık 2025"])
@pytest.mark.parametrize("preserve", [True, False])
def test_only_keep_can_retain_unvalidated_original_date(client, original_date, preserve):
    api, _ = client
    entries = contents(make_epub())
    entries["OEBPS/content.opf"] = entries["OEBPS/content.opf"].replace(
        b"<dc:date>2020-01-01</dc:date>", f"<dc:date>{original_date}</dc:date>".encode()
    )
    original = repack(entries)
    with EpubDocument(original) as book:
        metadata = book.metadata_dict()
    result = api.post(
        "/web/epub/export",
        files={"file": ("book.epub", original)},
        data={"options": json.dumps({"metadata": metadata, "preserve_published_date": preserve})},
        headers=HEADERS,
    )
    assert result.status_code == (200 if preserve else 422)
    if preserve:
        with EpubDocument(result.content) as book:
            assert book.metadata_dict()["published_date"] == original_date


def test_kept_date_is_read_from_book_not_client_claim(client):
    api, _ = client
    original = make_epub()
    with EpubDocument(original) as book:
        metadata = book.metadata_dict()
    metadata["published_date"] = "client supplied date"
    result = api.post(
        "/web/epub/export",
        files={"file": ("book.epub", original)},
        data={"options": json.dumps({"metadata": metadata, "preserve_published_date": True})},
        headers=HEADERS,
    )
    assert result.status_code == 200
    with EpubDocument(result.content) as book:
        assert book.metadata_dict()["published_date"] == "2020-01-01"


def test_keep_flag_must_be_boolean_and_does_not_skip_other_validation(client):
    api, _ = client
    original = make_epub()
    with EpubDocument(original) as book:
        metadata = book.metadata_dict()
    for options in (
        {"metadata": metadata, "preserve_published_date": "true"},
        {"metadata": {**metadata, "language": "tr_TR"}, "preserve_published_date": True},
        {"metadata": {**metadata, "title": "bad\x00title"}, "preserve_published_date": True},
    ):
        result = api.post(
            "/web/epub/export",
            files={"file": ("book.epub", original)},
            data={"options": json.dumps(options)},
            headers=HEADERS,
        )
        assert result.status_code == 422


@pytest.mark.parametrize(
    ("original_date", "submitted", "expected"),
    [
        ("2020-01-01T00:00:00Z", "2020-01-01T00:00:00Z", "2020-01-01T00:00:00Z"),
        ("27.02.2025", "27.02.2025", "27.02.2025"),
        ("2020-01-01", "27.02.2025", "2025-02-27"),
    ],
)
def test_older_clients_retain_unchanged_dates_and_normalize_changed_dates(
    client, original_date, submitted, expected
):
    api, _ = client
    entries = contents(make_epub())
    entries["OEBPS/content.opf"] = entries["OEBPS/content.opf"].replace(
        b"<dc:date>2020-01-01</dc:date>", f"<dc:date>{original_date}</dc:date>".encode()
    )
    original = repack(entries)
    with EpubDocument(original) as book:
        metadata = book.metadata_dict()
    metadata["published_date"] = submitted
    result = api.post(
        "/web/epub/export",
        files={"file": ("book.epub", original)},
        data={"options": json.dumps({"metadata": metadata})},
        headers=HEADERS,
    )
    assert result.status_code == 200
    with EpubDocument(result.content) as book:
        assert book.metadata_dict()["published_date"] == expected


def test_invalid_xml_and_control_characters_are_user_errors(client):
    api, _ = client
    broken = make_epub(extra={"OEBPS/content.opf": "<package"})
    assert (
        api.post(
            "/web/epub/read", files={"file": ("book.epub", broken)}, headers=HEADERS
        ).status_code
        == 422
    )
    data = EpubMetadata(title="Kitap").model_dump()
    data["title"] = "bad\x00title"
    assert (
        api.post(
            "/web/epub/export",
            files={"file": ("book.epub", make_epub())},
            data={"options": json.dumps({"metadata": data})},
            headers=HEADERS,
        ).status_code
        == 422
    )


@pytest.mark.parametrize("policy", ["User-agent: *\nDisallow: /", "<html>Challenge</html>"])
def test_image_robots_is_fail_closed(policy):
    calls = []

    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(200, text=policy)

    with TestClient(
        create_app(
            Settings(_env_file=None, source_interval_seconds=0), httpx.MockTransport(handler)
        )
    ) as api:
        book = Book(
            providerId="kitapyurdu:711075",
            title="Kitap",
            url="https://www.kitapyurdu.com/kitap/x/711075.html",
            cover="https://img.kitapyurdu.com/cover.png",
        )
        api.app.state.service.cache.put(api.app.state.service.cache.books, book.providerId, book)
        assert api.get("/web/cover/" + book.providerId, headers=HEADERS).status_code == 503
        assert calls == ["/robots.txt"]
