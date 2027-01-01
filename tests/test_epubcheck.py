import json

import pytest

from app.epubcheck import parse_report
from tests.test_epub_editor import HEADERS
from tests.test_epub_upgrade import sample_epub


def test_optional_epubcheck_reports_unavailable_and_requires_web_guard(client):
    test_client = client[0]
    files = {"file": ("book.epub", sample_epub(duplicate_cover=False))}
    assert test_client.post("/web/epub/epubcheck", files=files).status_code == 403
    reply = test_client.post("/web/epub/epubcheck", files=files, headers=HEADERS)
    assert reply.status_code == 503
    assert reply.json()["error"] == "epubcheck_unavailable"


def test_standard_result_keeps_diagnostics_separate_and_excludes_local_paths():
    payload = {
        "checker": {
            "checkerVersion": "5.4.0",
            "nFatal": 0,
            "nError": 1,
            "nWarning": 0,
            "nUsage": 0,
            "path": "/local/private/temp/book.epub",
        },
        "messages": [
            {
                "ID": "RSC-012",
                "severity": "ERROR",
                "message": "Fragment identifier is not defined.",
                "locations": [
                    {"path": "/local/private/temp/book.epub", "line": -1, "column": -1},
                    {"path": "OPS/B%C3%B6l%C3%BCm.xhtml", "line": 23, "column": 5},
                ],
            }
        ],
    }
    report = parse_report(json.dumps(payload).encode(), {"OPS/Bölüm.xhtml"}, 1)
    assert report["version"] == "5.4.0" and not report["passed"]
    assert report["errors"] == 1 and report["issues"][0]["file"] == "OPS/Bölüm.xhtml"
    assert report["issues"][0]["line"] == 23 and "/local/private" not in json.dumps(report)
    with pytest.raises(ValueError, match="Incomplete"):
        parse_report(json.dumps(payload).encode(), {}, 0)
