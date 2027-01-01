import json

from tests.test_epub_editor import HEADERS, contents, repack
from tests.test_epub_upgrade import sample_epub


def test_reader_preview_preserves_spine_order_and_ignores_active_markup(client):
    files = contents(sample_epub(duplicate_cover=False))
    files["OPS/chapter.xhtml"] = files["OPS/chapter.xhtml"].replace(
        b"</body>",
        b'<p><em>Formatted sample</em> <a href="https://example.invalid">Link label</a></p>'
        b"<script>Script marker</script><style>Style marker</style></body>",
    )
    upload = {"file": ("sample.epub", repack(files))}
    app = client[0]
    assert app.post("/web/epub/preview", files=upload).status_code == 403
    reply = app.post("/web/epub/preview", files=upload, headers=HEADERS)
    assert reply.status_code == 200, reply.text
    chapters = reply.json()["chapters"]
    assert chapters[0]["number"] == 1 and chapters[0]["title"] == "Kapak"
    assert chapters[1]["title"] == "Birinci bölüm"
    sample = json.dumps(chapters[1]["content"])
    assert '["em", ["Formatted sample"]]' in sample
    assert "Link label" in sample
    assert "example.invalid" not in sample and "marker" not in sample


def test_reader_preview_limits_large_text(client):
    files = contents(sample_epub(duplicate_cover=False))
    files["OPS/chapter.xhtml"] = files["OPS/chapter.xhtml"].replace(
        b"</body>", b"<p>" + b"a" * 10000 + b"</p><p>Preview stops here</p></body>"
    )
    response = client[0].post(
        "/web/epub/preview", files={"file": ("sample.epub", repack(files))}, headers=HEADERS
    )
    assert response.status_code == 200, response.text
    chapter = response.json()["chapters"][1]
    assert chapter["clipped"] and "Preview stops here" not in json.dumps(chapter["content"])
