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


def misplaced_links():
    files = contents(sample_epub(duplicate_cover=False))
    wrong = b"titlepage.xhtml#"
    links = b"".join(
        b"<p><a href='" + wrong + f"nsunus{number}'>{number}</a></p>".encode()
        for number in range(1, 5)
    )
    links += b'<p><a title="href inside a title" href="titlepage.xhtml#b%C3%B6l%C3%BCm">5</a></p>'
    links += b'<!-- <a href="titlepage.xhtml#nsunus1">comment</a> -->'
    links += b'<p><a href="https://example.invalid/#nsunus1">external</a></p>'
    files["OPS/chapter.xhtml"] = files["OPS/chapter.xhtml"].replace(b"</body>", links + b"</body>")
    targets = "".join(f'<p id="nsunus{i}">Not {i}</p>' for i in range(1, 5))
    files["OPS/ek bölüm.xhtml"] = (
        f'<html xmlns="{XHTML}"><head><title>Ek</title></head><body>'
        f'{targets}<p><a name="bölüm">Ek not</a></p></body></html>'
    ).encode()
    files["OPS/book.opf"] = (
        files["OPS/book.opf"]
        .replace(
            b"</manifest>",
            b'<item id="extras" href="ek%20b%C3%B6l%C3%BCm.xhtml" '
            b'media-type="application/xhtml+xml"/></manifest>',
        )
        .replace(b"</spine>", b'<itemref idref="extras"/></spine>')
    )
    return files


def test_repair_retargets_unique_anchors_and_preserves_all_other_bytes():
    files = misplaced_links()
    payload = repack(files)
    assert report(payload)["errors"] == 5
    with TestClient(create_app(Settings(_env_file=None))) as client:
        response = client.post(
            "/web/epub/repair", headers=HEADERS, files={"file": ("kitap.epub", payload)}
        )
    assert response.status_code == 200, response.text
    assert response.headers["X-Repair-Files"] == "1"
    assert response.headers["X-Repair-Edits"] == "5"
    assert report(response.content)["errors"] == 0
    after = contents(response.content)
    expected = (
        files["OPS/chapter.xhtml"]
        .replace(b"<p><a href='titlepage.xhtml#", b"<p><a href='ek%20b%C3%B6l%C3%BCm.xhtml#")
        .replace(
            b'href="titlepage.xhtml#b%C3%B6l%C3%BCm"',
            b'href="ek%20b%C3%B6l%C3%BCm.xhtml#b%C3%B6l%C3%BCm"',
        )
    )
    assert after == {**files, "OPS/chapter.xhtml": expected}
    with EpubDocument(response.content) as book:
        with pytest.raises(EpubError):
            repair_book(book)


def test_repair_leaves_a_missing_or_ambiguous_target_alone():
    files = misplaced_links()
    files["OPS/ek bölüm.xhtml"] = files["OPS/ek bölüm.xhtml"].replace(b'id="nsunus1"', b"")
    files["OPS/chapter.xhtml"] = files["OPS/chapter.xhtml"].replace(
        b'<h2 id="alt">Alt b', b'<p id="nsunus2">Another target</p><h2 id="alt">Alt b'
    )
    with EpubDocument(repack(files)) as book:
        output, changed, edits = repair_book(book)
    assert (changed, edits) == (1, 3)
    assert report(output)["errors"] == 2
    source = contents(output)["OPS/chapter.xhtml"]
    assert b"href='titlepage.xhtml#nsunus1'" in source
    assert b"href='titlepage.xhtml#nsunus2'" in source


def test_repair_leaves_links_with_custom_document_bases_alone():
    files = misplaced_links()
    files["OPS/chapter.xhtml"] = files["OPS/chapter.xhtml"].replace(
        b"<head>", b'<head><base href="../"/>'
    )
    with EpubDocument(repack(files)) as book:
        with pytest.raises(EpubError, match="tek hedefi"):
            repair_book(book)


def test_repair_corrects_proven_file_and_fragment_case_only():
    files = contents(sample_epub(duplicate_cover=False))
    old = b'<a href="#dipnot">Dipnot</a>'
    links = b'<a href="Chapter.xhtml#dipnot">Dosya</a><a href="#DIPNOT">Hedef</a>'
    files["OPS/chapter.xhtml"] = files["OPS/chapter.xhtml"].replace(old, links)
    source = repack(files)
    assert report(source)["errors"] == 2
    with EpubDocument(source) as book:
        fixed, changed, edits = repair_book(book)
    assert (changed, edits) == (1, 2)
    assert report(fixed)["errors"] == 0
    assert contents(fixed) == {
        **files,
        "OPS/chapter.xhtml": files["OPS/chapter.xhtml"].replace(
            links, b'<a href="#dipnot">Dosya</a><a href="#dipnot">Hedef</a>'
        ),
    }


def test_repair_uses_unique_reciprocal_targets_and_keeps_unresolved_links():
    files = contents(sample_epub(duplicate_cover=False))
    references = (
        b'<p><sup><a id="ref-1" href="titlepage.xhtml#old-1">1</a></sup></p>'
        b'<p id="ref-2"><a href="titlepage.xhtml#old-2">2</a></p>'
        b'<p><a id="ref-3" href="titlepage.xhtml#old-3">3</a></p>'
        b'<p><a id="ref-4" href="titlepage.xhtml#old-4">4</a></p>'
    )
    notes = (
        b'<p id="note-1">Note 1 <a href="chapter.xhtml#ref-1">Back</a></p>'
        b'<p><a id="note-2" href="chapter.xhtml#ref-2">Back 2</a></p>'
        b'<p id="candidate-a"><a href="chapter.xhtml#ref-3">Back 3</a></p>'
        b'<p id="candidate-b"><a href="chapter.xhtml#ref-3">Also back 3</a></p>'
        b'<p id="unlinked">Note with no return link</p>'
    )
    files["OPS/chapter.xhtml"] = files["OPS/chapter.xhtml"].replace(
        b"</body>", references + b"</body>"
    )
    files["OPS/titlepage.xhtml"] = files["OPS/titlepage.xhtml"].replace(
        b"</body>", notes + b"</body>"
    )
    original = repack(files)
    assert report(original)["errors"] == 4
    with EpubDocument(original) as book:
        repaired, changed, edits = repair_book(book)
    assert (changed, edits) == (1, 2)
    assert contents(repaired) == {
        **files,
        "OPS/chapter.xhtml": files["OPS/chapter.xhtml"]
        .replace(b"titlepage.xhtml#old-1", b"titlepage.xhtml#note-1")
        .replace(b"titlepage.xhtml#old-2", b"titlepage.xhtml#note-2"),
    }
    assert report(repaired)["errors"] == 2
    with EpubDocument(repaired) as book:
        with pytest.raises(EpubError, match="tek hedefi"):
            repair_book(book)


def test_repair_uses_same_chapter_return_link_for_ids_repeated_in_other_chapters():
    files = misplaced_links()
    chapter = files["OPS/chapter.xhtml"]
    files["OPS/chapter.xhtml"] = chapter.replace(
        b"<a href='titlepage.xhtml#nsunus1'", b"<a id='ref1' href='titlepage.xhtml#nsunus1'"
    ).replace(
        b"</body>",
        b'<p id="nsunus1"><a href="#ref1">Back 1</a></p>'
        b'<p id="nsunus2">No matching return link</p></body>',
    )
    original = repack(files)
    with EpubDocument(original) as book:
        repaired, changed, edits = repair_book(book)
    assert (changed, edits) == (1, 4)
    assert report(repaired)["errors"] == 1
    after = contents(repaired)
    assert after["OPS/ek bölüm.xhtml"] == files["OPS/ek bölüm.xhtml"]
    assert b"<a id='ref1' href='#nsunus1'" in after["OPS/chapter.xhtml"]
    assert b"<a href='titlepage.xhtml#nsunus2'" in after["OPS/chapter.xhtml"]
    assert b'<p id="nsunus1"><a href="#ref1">Back 1</a></p>' in after["OPS/chapter.xhtml"]
