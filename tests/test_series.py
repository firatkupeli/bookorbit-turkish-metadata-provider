import json

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api import create_app
from app.config import Settings
from app.epub import EpubDocument, EpubMetadata
from tests.test_epub_editor import HEADERS, contents, make_epub
from tests.test_epub_upgrade import sample_epub


@pytest.mark.parametrize("version", ["2.0", "3.0"])
def test_series_roundtrip_and_keep_preserves_other_resources(version):
    original = make_epub(version)
    with EpubDocument(original) as book:
        metadata = EpubMetadata(
            **{**book.metadata_dict(), "series_name": "Amber Yıllıkları", "series_index": "1,5"}
        )
        edited = book.write(metadata)
    with EpubDocument(edited) as book:
        assert book.metadata_dict()["series_name"] == "Amber Yıllıkları"
        assert book.metadata_dict()["series_index"] == "1.5"
        kept = book.write(EpubMetadata(**book.metadata_dict()))
    before, after = contents(original), contents(kept)
    assert all(before[k] == after[k] for k in before if not k.endswith(".opf"))


def test_existing_collections_and_secondary_series_survive_primary_edit():
    original = make_epub()
    with EpubDocument(original) as book:
        meta = book.metadata_dict()
        first = book.write(EpubMetadata(**{**meta, "series_name": "Birinci", "series_index": "2"}))
    files = contents(first)
    files["OEBPS/content.opf"] = files["OEBPS/content.opf"].replace(
        b"</metadata>",
        b'<meta property="belongs-to-collection" id="other">Second</meta><meta property="collection-type" refines="#other">series</meta><meta property="group-position" refines="#other">3</meta><meta property="belongs-to-collection" id="set">Collection</meta><meta property="collection-type" refines="#set">set</meta></metadata>',  # noqa: E501 -- compact XML fixture
    )
    from tests.test_epub_editor import repack

    with EpubDocument(repack(files)) as book:
        kept_xml = book.document.toxml()
        book.write(EpubMetadata(**book.metadata_dict()))
        assert "Second" in kept_xml
        edited = book.write(
            EpubMetadata(
                **{**book.metadata_dict(), "series_name": "Yeni Seri", "series_index": "4"}
            )
        )
    with EpubDocument(edited) as book:
        assert book.metadata_dict()["series_name"] == "Yeni Seri"
        assert book.metadata_dict()["series_index"] == "4"
        assert 'id="other"' in book.document.toxml() and 'id="set"' in book.document.toxml()


def test_epub3_upgrade_adds_series_collection_and_preserves_chapters():
    original = sample_epub(duplicate_cover=False)
    with EpubDocument(original) as book:
        result = book.write(
            EpubMetadata(
                **{**book.metadata_dict(), "series_name": "Deneme", "series_index": "2.2.1"}
            ),
            upgrade_epub3=True,
        )
    with EpubDocument(result) as book:
        assert book.version == "3.0"
        assert book.metadata_dict()["series_index"] == "2.2.1"
        assert 'property="belongs-to-collection"' in book.document.toxml()
    assert contents(result)["OPS/chapter.xhtml"] == contents(original)["OPS/chapter.xhtml"]


@pytest.mark.parametrize("value", ["-1", "nan", "1e3", "1..2", "4294967296", "<script>"])
def test_bad_sequence_rejected(value):
    with pytest.raises(ValidationError):
        EpubMetadata(title="Book", series_name="Series", series_index=value)


def test_old_export_clients_omitting_series_keep_it():
    with EpubDocument(make_epub()) as book:
        payload = book.write(
            EpubMetadata(**{**book.metadata_dict(), "series_name": "Koru", "series_index": "7"})
        )
    with TestClient(create_app(Settings(_env_file=None))) as client:
        with EpubDocument(payload) as book:
            data = book.metadata_dict()
        data.pop("series_name")
        data.pop("series_index")
        result = client.post(
            "/web/epub/export",
            headers=HEADERS,
            files={"file": ("book.epub", payload)},
            data={"options": json.dumps({"metadata": data})},
        )
        assert result.status_code == 200, result.text
    with EpubDocument(result.content) as book:
        assert book.metadata_dict()["series_index"] == "7"
