"""Cached checks for published Künye releases and their public images."""

import asyncio
import json
import re
import ssl
import time

import httpx

REPOSITORY = "firatkupeli/bookorbit-turkish-metadata-provider"
RELEASES = f"https://api.github.com/repos/{REPOSITORY}/releases"
REGISTRY = "https://ghcr.io"
TAG = re.compile(r"v?(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})", re.ASCII)
IMAGE_TYPES = (
    "application/vnd.oci.image.index.v1+json, "
    "application/vnd.docker.distribution.manifest.list.v2+json"
)
MAX_REPLY = 384 * 1024


def version_parts(tag):
    match = TAG.fullmatch(tag) if isinstance(tag, str) else None
    return tuple(map(int, match.groups())) if match else None


async def read_json(client, url, **options):
    async with client.stream("GET", url, **options) as response:
        response.raise_for_status()
        data = bytearray()
        async for chunk in response.aiter_bytes():
            if len(data) + len(chunk) > MAX_REPLY:
                raise ValueError("Release response is too large")
            data.extend(chunk)
    return json.loads(data)


async def image_available(client, version):
    reply = await read_json(
        client,
        REGISTRY + "/token",
        params={"service": "ghcr.io", "scope": f"repository:{REPOSITORY}:pull"},
    )
    token = reply.get("token") if isinstance(reply, dict) else None
    if not isinstance(token, str) or not re.fullmatch(r"[a-zA-Z0-9_.~+/=-]{1,4096}", token):
        raise ValueError("Invalid registry token")
    response = await client.head(
        f"{REGISTRY}/v2/{REPOSITORY}/manifests/{version}",
        headers={"Authorization": f"Bearer {token}", "Accept": IMAGE_TYPES},
    )
    if response.status_code == 404:
        return False
    response.raise_for_status()
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", response.headers.get("Docker-Content-Digest", "")):
        raise ValueError("Invalid registry manifest")
    return True


async def check_releases(client, current):
    releases = await read_json(
        client,
        RELEASES,
        params={"per_page": 10},
        headers={"Accept": "application/vnd.github+json"},
    )
    if not isinstance(releases, list):
        raise ValueError("Invalid release list")
    published = []
    for release in releases:
        if not isinstance(release, dict) or release.get("draft") is not False:
            continue
        tag = release.get("tag_name")
        if release.get("published_at") and (parts := version_parts(tag)):
            published.append((parts, tag))
    if not published or not (installed := version_parts(current)):
        raise ValueError("Release version is unavailable")
    latest, tag = max(published)
    if latest <= installed:
        return {"state": "current" if latest == installed else "preview", "current": current}
    version = ".".join(map(str, latest))
    if not await image_available(client, version):
        return {"state": "pending", "current": current}
    return {
        "state": "available",
        "current": current,
        "version": version,
        "url": f"https://github.com/{REPOSITORY}/releases/tag/{tag}",
    }


class ReleaseStatus:
    def __init__(self, version):
        self.version = version
        self.result = {"state": "unavailable", "current": version}
        self.expires = 0.0
        self.lock = asyncio.Lock()

    async def get(self):
        async with self.lock:
            if time.monotonic() >= self.expires:
                try:
                    async with (
                        asyncio.timeout(10),
                        httpx.AsyncClient(
                            verify=ssl.create_default_context(),
                            trust_env=False,
                            timeout=4,
                            headers={"User-Agent": f"Kunye/{self.version}"},
                        ) as client,
                    ):
                        self.result = await check_releases(client, self.version)
                except (ValueError, httpx.HTTPError, TimeoutError):
                    self.result = {"state": "unavailable", "current": self.version}
                ttl = 600 if self.result["state"] in ("unavailable", "pending") else 21600
                self.expires = time.monotonic() + ttl
        return self.result
