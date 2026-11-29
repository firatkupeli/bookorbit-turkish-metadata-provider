"""Give each editor bundle its own URL even when a proxy overrides cache headers."""

import hashlib
from pathlib import Path

STATIC = Path(__file__).parent / "static"


def asset_tag():
    digest = hashlib.sha256()
    for path in sorted(STATIC.iterdir()):
        if path.suffix in (".js", ".css"):
            digest.update(path.name.encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()[:16]


def render_html(filename):
    if filename not in ("index.html", "receive.html"):
        raise ValueError("Unsupported page")
    return (STATIC / filename).read_text(encoding="utf-8").replace("__ASSET_TAG__", asset_tag())
