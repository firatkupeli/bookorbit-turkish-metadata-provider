import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest
from bs4 import BeautifulSoup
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
    with zipfile.ZipFile(str(archive_path) + ".kepub.zip") as archive:
        assert archive.testzip() is None
        assert archive.namelist() == ["Toplu A-kunye.kepub.epub", "Toplu B-kunye.kepub.epub"]
        assert all(b'"format":"kepub"' in archive.read(name) for name in archive.namelist())


def test_batch_assets_are_served_and_bookorbit_contract_is_preserved():
    with TestClient(create_app(Settings(_env_file=None))) as client:
        home = client.get("/")
        assert home.status_code == 200
        for marker in ('id="tab-books"', 'id="tab-edit"', 'id="tab-send"', 'id="batch-cover"'):
            assert marker in home.text
        page = BeautifulSoup(home.text, "html.parser")
        assert page.find(id="file").has_attr("multiple")
        assert page.find(id="tab-books")["aria-selected"] == "true"
        assert page.find(id="tab-edit").has_attr("disabled")
        for view in ("books", "edit", "send"):
            assert page.find(id=view + "-pane")["aria-labelledby"] == "tab-" + view
        assert page.find(id="queue-panel").find_parent(id="books-pane")
        assert page.find(id="search-form").find_parent(id="edit-pane")
        assert page.find(id="book-thumb").find_parent(id="selected-book-context")
        assert page.find(class_="work-panel").find_previous(id="workspace")
        assert page.find(class_="work-panel").find_next(class_="page-footer")
        assert page.find(id="reveal-all")
        identifiers = [element["id"] for element in page.select("[id]")]
        assert len(identifiers) == len(set(identifiers))
        for asset in ("queue.js", "zip.js", "work.js", "work-store.js", "repair.js"):
            assert client.get("/assets/" + asset).status_code == 200
        assert client.get("/provider/info").json()["key"] == "turkish-metadata"


def test_work_store_transactions_with_real_node():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is required for browser work storage tests")
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [node, str(root / "tools/test_work_store.mjs")],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
