import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.config import Settings
from app.epub import EpubDocument, EpubError
from app.epub_check import inspect_book
from app.epub_repair import repair_book
from app.epub_structure import XHTML, nodes, xml_document
from tests.test_epub_editor import HEADERS, contents, repack
from tests.test_epub_upgrade import sample_epub


def damaged_book(*, partial=False):
    files = contents(sample_epub(duplicate_cover=False))
    chapter = files["OPS/chapter.xhtml"]
    files["OPS/chapter.xhtml"] = chapter.replace(b"</body>", b"<p>A & B&nbsp;C<br></p></body>")
    files["OPS/chapter-11.xhtml"] = (
        chapter.replace(b"</body>", b"<p>Second &mdash; chapter<br></p></body>")
        if not partial
        else chapter.replace(b"</body>", b"<p>Broken</div></body>")
    )
    files["OPS/book.opf"] = (
        files["OPS/book.opf"]
        .replace(
            b"</manifest>",
            b'<item id="eleven" href="chapter-11.xhtml" '
            b'media-type="application/xhtml+xml"/></manifest>',
        )
        .replace(b"</spine>", b'<itemref idref="eleven"/></spine>')
    )
    files["OPS/font.otf"] = b"unchanged font bytes"
    return repack(files)


def report(payload):
    with EpubDocument(payload) as book:
        return inspect_book(book)


@pytest.mark.parametrize("filename", ["book.epub", "book.kepub.epub"])
def test_repair_api_fixes_two_chapters_without_altering_any_other_member(filename):
    payload = damaged_book()
    before = contents(payload)
    with TestClient(create_app(Settings(_env_file=None))) as client:
        assert report(payload)["errors"] == 2
        loaded = client.post("/web/epub/read", headers=HEADERS, files={"file": (filename, payload)})
        assert loaded.status_code == 200, loaded.text
        assert loaded.json()["metadata"]["title"] == "Künye Deneme"
        response = client.post(
            "/web/epub/repair", headers=HEADERS, files={"file": (filename, payload)}
        )
        assert response.status_code == 200, response.text
        assert response.headers["X-Repair-Files"] == "2"
        assert response.headers["X-Repair-Edits"] == "5"
        assert response.headers["content-type"] == "application/epub+zip"
        assert filename.removesuffix(".epub") in response.headers["content-disposition"].replace(
            "-kunye", ""
        )
        assert (
            client.post("/web/epub/repair", files={"file": (filename, payload)}).status_code == 403
        )
    after = contents(response.content)
    assert set(before) == set(after)
    changed = {name for name in before if before[name] != after[name]}
    assert changed == {"OPS/chapter.xhtml", "OPS/chapter-11.xhtml"}
    assert report(response.content)["errors"] == 0
    assert before["OPS/book.opf"] == after["OPS/book.opf"]
    with EpubDocument(response.content) as book:
        document = xml_document(book, after["OPS/chapter.xhtml"])
        try:
            assert any(
                node.firstChild and node.firstChild.nodeValue == "A & B\xa0C"
                for node in nodes(document, XHTML, "p")
            )
            assert nodes(document, XHTML, "br")
        finally:
            document.unlink()


def test_partial_repair_keeps_unrepairable_chapter_and_reports_remaining_error():
    payload = damaged_book(partial=True)
    with EpubDocument(payload) as book:
        output, changed, _edits = repair_book(book)
    assert changed == 1
    assert report(output)["errors"] == 1
    assert contents(output)["OPS/chapter-11.xhtml"] == contents(payload)["OPS/chapter-11.xhtml"]


@pytest.mark.parametrize(
    "extra",
    [
        b"<p>Mismatched</div>",
        b"<p>Unknown &unknownCustomEntity;</p>",
        b"<p>Bad &#xGG;</p>",
        b"<p>Bad &#0;</p>",
    ],
)
def test_ambiguous_or_invalid_content_is_not_guessed_or_discarded(extra):
    files = contents(sample_epub(duplicate_cover=False))
    files["OPS/chapter.xhtml"] = files["OPS/chapter.xhtml"].replace(b"</body>", extra + b"</body>")
    with EpubDocument(repack(files)) as book:
        with pytest.raises(EpubError, match="Desteklenen basit"):
            repair_book(book)


def test_entity_declarations_are_never_expanded_or_removed_to_make_a_book_pass():
    files = contents(sample_epub(duplicate_cover=False))
    files["OPS/chapter.xhtml"] = (
        b'<!DOCTYPE html [<!ENTITY secret SYSTEM "file:///not-read">]>'
        + files["OPS/chapter.xhtml"].replace(b"</body>", b"<p>&secret;&nbsp;<br></p></body>")
    )
    with EpubDocument(repack(files)) as book:
        with pytest.raises(EpubError):
            repair_book(book)


def test_comments_cdata_and_quoted_attributes_stay_byte_identical():
    files = contents(sample_epub(duplicate_cover=False))
    untouched = (
        b'<!-- <br>&nbsp; & --> <![CDATA[<br>&nbsp; &]]><p title="1 > 0">quoted</p><br></br>'
    )
    files["OPS/chapter.xhtml"] = files["OPS/chapter.xhtml"].replace(
        b"</body>", untouched + b"<p>Real&nbsp;fix</p></body>"
    )
    with EpubDocument(repack(files)) as book:
        output, count, edits = repair_book(book)
    assert count == edits == 1
    assert untouched in contents(output)["OPS/chapter.xhtml"]
    assert report(output)["errors"] == 0


def test_external_doctype_is_preserved_without_network_retrieval(monkeypatch):
    import urllib.request

    def forbidden(*_args, **_kwargs):
        raise AssertionError("Repair must never retrieve a DTD")

    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    files = contents(sample_epub(duplicate_cover=False))
    doctype = b'<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Strict//EN" "https://example.invalid/schema.dtd">'
    files["OPS/chapter.xhtml"] = doctype + files["OPS/chapter.xhtml"].replace(
        b"</body>", b"<p>Safe&nbsp;fix</p></body>"
    )
    with EpubDocument(repack(files)) as book:
        output, _count, _edits = repair_book(book)
    assert contents(output)["OPS/chapter.xhtml"].startswith(doctype)
    assert report(output)["errors"] == 0


def test_valid_book_is_not_rewritten_and_diagnostics_include_parse_position():
    with EpubDocument(sample_epub(duplicate_cover=False)) as book:
        with pytest.raises(EpubError):
            repair_book(book)
    issue = next(i for i in report(damaged_book())["issues"] if i["code"] == "invalid_xml")
    assert "Satır" in issue["message"] and "sütun" in issue["message"]
