import hashlib
import json

from app.epub import EpubDocument
from tests.test_epub_editor import HEADERS, make_epub


def test_original_cover_digest_matches_read_bytes_and_kept_metadata_survives_export(client):
    api, _ = client
    original = make_epub()
    read = api.post("/web/epub/read", files={"file": ("test.epub", original)}, headers=HEADERS)
    assert read.status_code == 200
    data = read.json()
    with EpubDocument(original) as epub:
        assert data["cover_sha256"] == hashlib.sha256(epub.cover_data()).hexdigest()
    metadata = data["metadata"]
    metadata["publisher"] = "Elle düzenlenen yayınevi"
    exported = api.post(
        "/web/epub/export",
        files={"file": ("test.epub", original)},
        data={"options": json.dumps({"metadata": metadata})},
        headers=HEADERS,
    )
    assert exported.status_code == 200
    with EpubDocument(exported.content) as epub:
        assert epub.metadata_dict()["publisher"] == "Elle düzenlenen yayınevi"
        assert epub.metadata_dict()["title"] == data["metadata"]["title"]
        assert hashlib.sha256(epub.cover_data()).hexdigest() == data["cover_sha256"]


def test_removed_source_cannot_be_selected_as_a_new_cover(client):
    api, _ = client
    original = make_epub()
    read = api.post("/web/epub/read", files={"file": ("test.epub", original)}, headers=HEADERS)
    response = api.post(
        "/web/epub/export",
        files={"file": ("test.epub", original)},
        data={
            "options": json.dumps(
                {"metadata": read.json()["metadata"], "cover_provider_id": "1000kitap:488817"}
            )
        },
        headers=HEADERS,
    )
    assert response.status_code == 422
