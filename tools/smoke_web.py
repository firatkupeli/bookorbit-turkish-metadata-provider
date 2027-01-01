"""CI-only HTTP roundtrip against an already running container."""

import io
import json
import sys
from zipfile import ZIP_STORED, ZipFile

import httpx

from app.epub import EpubDocument
from tests.test_epub_editor import contents, make_epub


def epubcheck_sample():
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_STORED) as book:
        book.writestr("mimetype", b"application/epub+zip")
        book.writestr(
            "META-INF/container.xml",
            '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">'
            '<rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/>'
            "</rootfiles></container>",
        )
        book.writestr(
            "book.opf",
            '<package xmlns="http://www.idpf.org/2007/opf" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" version="3.0" unique-identifier="book-id">'
            '<metadata><dc:identifier id="book-id">urn:example:ci</dc:identifier>'
            "<dc:title>CI sample</dc:title><dc:language>en</dc:language>"
            '<meta property="dcterms:modified">2026-01-01T00:00:00Z</meta></metadata>'
            '<manifest><item id="navigation" href="navigation.xhtml" '
            'properties="nav" media-type="application/xhtml+xml"/>'
            '<item id="chapter" href="chapter.xhtml" media-type="application/xhtml+xml"/>'
            '</manifest><spine><itemref idref="chapter"/></spine></package>',
        )
        book.writestr(
            "navigation.xhtml",
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" '
            'lang="en"><head><title>Contents</title></head><body>'
            '<nav epub:type="toc"><ol><li><a href="chapter.xhtml">Chapter</a></li></ol></nav>'
            "</body></html>",
        )
        book.writestr(
            "chapter.xhtml",
            '<html xmlns="http://www.w3.org/1999/xhtml" lang="en">'
            '<head><title>Chapter</title></head><body><p><a href="#NOTE">Note</a></p>'
            '<p id="note">A short note for validation.</p></body></html>',
        )
    return buffer.getvalue()


def smoke_epubcheck(client, headers):
    original = epubcheck_sample()
    broken = (
        client.post("/web/epub/epubcheck", files={"file": ("ci.epub", original)}, headers=headers)
        .raise_for_status()
        .json()
    )
    assert not broken["passed"] and any(issue["code"] == "RSC-012" for issue in broken["issues"])
    repaired = client.post(
        "/web/epub/repair", files={"file": ("ci.epub", original)}, headers=headers
    ).raise_for_status()
    assert repaired.headers["X-Repair-Edits"] == "1"
    clean = (
        client.post(
            "/web/epub/epubcheck", files={"file": ("ci.epub", repaired.content)}, headers=headers
        )
        .raise_for_status()
        .json()
    )
    assert clean["version"] == "5.4.0" and clean["passed"] and clean["warnings"] == 0, clean
    print("EPUBCheck 5.4.0 verified a failed original and the repaired EPUB.")


def main():
    original = make_epub(cover=False)
    headers = {"X-BookOrbit-Web": "1"}
    with httpx.Client(base_url=sys.argv[1], timeout=60) as client:
        page = client.get("/").raise_for_status().text
        assert 'id="typography-title"' in page and 'id="reader-preview"' in page
        assert 'class="preview-banner"' not in page and "0.15.0 ÖNİZLEME" not in page
        assert client.get("/preview/sample.epub").status_code == 404
        assert client.get("/assets/app.js").status_code == 200
        read = client.post("/web/epub/read", files={"file": ("ci.epub", original)}, headers=headers)
        read.raise_for_status()
        metadata = read.json()["metadata"]
        metadata["title"] = "Türkçe — EPUB denemesi"
        result = client.post(
            "/web/epub/export",
            files={"file": ("ci.epub", original)},
            data={"options": json.dumps({"metadata": metadata})},
            headers=headers,
        )
        result.raise_for_status()
        smoke_epubcheck(client, headers)
    before, after = contents(original), contents(result.content)
    with EpubDocument(result.content) as book:
        assert book.metadata_dict()["title"] == metadata["title"]
        assert all(before[name] == after[name] for name in before if name != book.opf_path)
    print("Web upload/export roundtrip passed; book content preserved.")


if __name__ == "__main__":
    main()
