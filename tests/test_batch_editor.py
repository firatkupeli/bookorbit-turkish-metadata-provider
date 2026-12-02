import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.config import Settings


def test_batch_state_and_zip_with_real_node_and_python_zipfile(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is required for the browser editor regression test")
    root = Path(__file__).resolve().parents[1]
    archive_path = tmp_path / "books.zip"
    result = subprocess.run(
        [node, str(root / "tools/test_batch_editor.mjs"), str(archive_path)],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.testzip() is None
        assert archive.namelist() == [
            "Şehit-kunye.epub",
            "Şehit (2)-kunye.epub",
            "Şehit-kunye.kepub.epub",
        ]
        assert [archive.read(name) for name in archive.namelist()] == [
            b"first EPUB",
            b"second EPUB",
            b"Kobo EPUB",
        ]


def test_batch_assets_are_served_and_bookorbit_contract_is_preserved():
    with TestClient(create_app(Settings(_env_file=None))) as client:
        home = client.get("/")
        assert home.status_code == 200
        for marker in ('id="tab-edit"', 'id="tab-send"', 'id="batch-cover"', " multiple "):
            assert marker in home.text
        for asset in ("queue.js", "zip.js"):
            assert client.get("/assets/" + asset).status_code == 200
        assert client.get("/provider/info").json()["key"] == "turkish-metadata"
