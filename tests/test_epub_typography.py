import json

from fastapi.testclient import TestClient

from app.api import create_app
from app.config import Settings
from app.epub import EpubDocument
from app.epub_typography import scan_typography
from tests.test_epub_editor import HEADERS, contents, make_epub, repack

CHAPTER = "OEBPS/text/chapter.xhtml"
BEFORE = '<p id="d1">Yazar  "Geldim !" dedi .</p>'
AFTER = '<p id="d1">Yazar “Geldim!” dedi.</p>'
PROTECTED = (
    '<section class="şiir"><div><p>Dize  korunur !</p></div></section>'
    '<div class="mektup"><p>Sayın  okur !</p></div>'
    "<blockquote><p>Bu  bir alıntı !</p></blockquote>"
    '<p style="white-space: pre">Yerleşim  korunur !</p>'
    "<p>Satır <em>biçimi</em>  korunur !</p>"
    "<p>İzmir'in tarihi 3,14 ve 1.000.000</p>"
    '<p id="page">54</p><p>Bölü-\nnüyor.</p><p>Sözcü-<br/>ğün sonu.</p>'
)
EMPTY = "<p> </p>\n<p>  </p>"
UNCHECKED = "<p>Bu  seçim uygulanmadı !</p>"


def book_with_chapter(body):
    chapter = '<html xmlns="http://www.w3.org/1999/xhtml"><body>' + body + "</body></html>"
    files = contents(make_epub())
    files[CHAPTER] = chapter.encode()
    return repack(files)


def test_typography_previews_selective_changes_and_preserves_other_members():
    original = book_with_chapter(BEFORE + PROTECTED + EMPTY + UNCHECKED)
    endpoint = "/web/epub/typography"
    uploaded = {"file": ("book.epub", original)}
    with TestClient(create_app(Settings(_env_file=None))) as client:
        scan = client.post(endpoint, headers=HEADERS, files=uploaded)
        assert scan.status_code == 200, scan.text
        report = scan.json()
        findings = report["findings"]
        assert [item["rules"] for item in findings] == [
            ["spaces", "punctuation", "quotes"],
            ["page_number"],
            ["split_word"],
            ["split_word"],
            ["empty_paragraph"],
            ["spaces", "punctuation"],
        ]
        assert findings[0]["before"] == 'Yazar  "Geldim !" dedi .'
        assert findings[0]["after"] == "Yazar “Geldim!” dedi."
        assert findings[1]["after"] is None
        for revision, selected in (
            ("0" * 64, [1]),
            (report["revision"], [2]),
            (report["revision"], [1, 1]),
        ):
            rejected = client.post(
                endpoint,
                headers=HEADERS,
                files=uploaded,
                data={"options": json.dumps({"revision": revision, "selected": selected})},
            )
            assert rejected.status_code == 422
        result = client.post(
            endpoint,
            headers=HEADERS,
            files=uploaded,
            data={"options": json.dumps({"revision": report["revision"], "selected": [5, 1]})},
        )
        assert result.status_code == 200, result.text
    before, after = contents(original), contents(result.content)
    assert before.keys() == after.keys()
    assert {path for path in before if before[path] != after[path]} == {CHAPTER}
    expected = before[CHAPTER].decode().replace(BEFORE, AFTER).replace(EMPTY, "<p> </p>\n")
    assert after[CHAPTER].decode() == expected
    with EpubDocument(result.content) as book:
        rescan, _ = scan_typography(book)
    assert [item.rules for item in rescan] == [
        ("page_number",),
        ("split_word",),
        ("split_word",),
        ("spaces", "punctuation"),
    ]


def test_typography_skips_internal_dtd_and_non_utf8_xml():
    fixtures = [
        b'<!DOCTYPE html [<!ENTITY sample "Test">]>',
        b'<?xml version="1.0" encoding="iso-8859-9"?>',
    ]
    for prefix in fixtures:
        files = contents(book_with_chapter(BEFORE))
        files[CHAPTER] = prefix + files[CHAPTER]
        with EpubDocument(repack(files)) as book:
            findings, stats = scan_typography(book)
        assert findings == []
        assert stats == {"checked": 0, "skipped": 1, "limited": False}

    files = contents(book_with_chapter(BEFORE))
    files[CHAPTER] = files[CHAPTER].replace(b"<html ", b'<html xml:space="preserve" ', 1)
    with EpubDocument(repack(files)) as book:
        findings, _ = scan_typography(book)
    assert findings == []
