import json

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api import create_app
from app.config import Settings
from app.epub import DC, OPF, EpubDocument, EpubMetadata, children, text
from tests.test_epub_editor import HEADERS, contents, make_epub


def tagged_epub(version):
    payload = make_epub(version)
    opf = contents(payload)["OEBPS/content.opf"].decode()
    subjects = (
        '<dc:subject id="roman" xml:lang="tr">Roman</dc:subject>'
        '<meta refines="#roman" property="authority">Test</meta>'
        '<dc:subject id="old">Eski</dc:subject>'
        '<meta refines="#old" property="term">old</meta>'
        "<dc:subject>Roman</dc:subject>"
    )
    return make_epub(
        version,
        extra={"OEBPS/content.opf": opf.replace("</metadata>", subjects + "</metadata>").encode()},
    )


@pytest.mark.parametrize("version", ["2.0", "3.0"])
def test_subjects_read_and_keep_preserves_subject_attributes_and_refinements(version):
    payload = tagged_epub(version)
    with TestClient(create_app(Settings(_env_file=None))) as client:
        read = client.post(
            "/web/epub/read", headers=HEADERS, files={"file": ("book.epub", payload)}
        )
        data = read.json()["metadata"]
        assert data["tags"] == ["Roman", "Eski", "Roman"]
        data.update(title="Değişen başlık", tags=["Uygulanmayacak"])
        result = client.post(
            "/web/epub/export",
            headers=HEADERS,
            files={"file": ("book.epub", payload)},
            data={"options": json.dumps({"metadata": data, "preserve_tags": True})},
        )
        assert result.status_code == 200, result.text
    before, after = contents(payload), contents(result.content)
    with EpubDocument(payload) as original, EpubDocument(result.content) as edited:
        assert edited.metadata_dict()["title"] == "Değişen başlık"
        assert [n.toxml() for n in children(original.metadata, DC, "subject")] == [
            n.toxml() for n in children(edited.metadata, DC, "subject")
        ]
        assert [
            n.toxml()
            for n in children(original.metadata, OPF, "meta")
            if n.getAttribute("refines") in ("#roman", "#old")
        ] == [
            n.toxml()
            for n in children(edited.metadata, OPF, "meta")
            if n.getAttribute("refines") in ("#roman", "#old")
        ]
    assert all(before[name] == after[name] for name in before if name != "OEBPS/content.opf")


@pytest.mark.parametrize("version", ["2.0", "3.0"])
def test_tags_edit_deduplicates_and_only_removes_deleted_subject_refinements(version):
    payload = tagged_epub(version)
    with EpubDocument(payload) as book:
        metadata = book.metadata_dict()
        metadata["tags"] = [" Roman ", "roman", " Bilim   kurgu ", "", "<etiket>"]
        output = book.write(EpubMetadata(**metadata))
    with EpubDocument(output) as book:
        assert book.metadata_dict()["tags"] == ["Roman", "Bilim kurgu", "<etiket>"]
        roman = children(book.metadata, DC, "subject")[0]
        assert roman.getAttribute("id") == "roman" and roman.getAttribute("xml:lang") == "tr"
        refs = [m.getAttribute("refines") for m in children(book.metadata, OPF, "meta")]
        assert "#roman" in refs and "#old" not in refs
        assert all(text(node) for node in children(book.metadata, DC, "subject"))


def test_explicit_empty_tags_clear_but_omitted_tags_preserve_older_clients():
    payload = tagged_epub("3.0")
    for tags, expected in [(None, ["Roman", "Eski", "Roman"]), ([], [])]:
        with EpubDocument(payload) as book:
            metadata = book.metadata_dict()
            metadata.pop("tags")
            if tags is not None:
                metadata["tags"] = tags
            output = book.write(EpubMetadata(**metadata))
        with EpubDocument(output) as book:
            assert book.metadata_dict()["tags"] == expected


@pytest.mark.parametrize(
    "tags", [["x" * 301], [str(i) for i in range(201)], ["bad\x01text"], "Roman"]
)
def test_tag_limits_and_xml_characters(tags):
    with pytest.raises(ValidationError):
        EpubMetadata(title="Test", tags=tags)


def test_subjects_survive_epub3_upgrade():
    from tests.test_epub_upgrade import sample_epub

    with EpubDocument(sample_epub(duplicate_cover=False)) as book:
        metadata = book.metadata_dict()
        metadata["tags"] = ["Roman", "Çağdaş"]
        output = book.write(EpubMetadata(**metadata), upgrade_epub3=True)
    with EpubDocument(output) as book:
        assert book.version.startswith("3.")
        assert book.metadata_dict()["tags"] == ["Roman", "Çağdaş"]
