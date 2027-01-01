import httpx
import pytest

from app.release_status import check_releases


@pytest.mark.parametrize(
    ("current", "manifest", "state"),
    [
        ("0.12.1", 200, "available"),
        ("0.12.1", 404, "pending"),
        ("0.13.0", 200, "current"),
        ("0.14.0", 200, "preview"),
    ],
)
async def test_updates_compare_published_prereleases_and_require_image(current, manifest, state):
    calls = []

    def serve(request):
        calls.append(request)
        if request.url.host == "api.github.com":
            assert "authorization" not in request.headers
            return httpx.Response(
                200,
                json=[
                    {"tag_name": "v9.1.0", "draft": True, "published_at": "test"},
                    {"tag_name": "v0.9.0", "draft": False, "published_at": "test"},
                    {
                        "tag_name": "v0.13.0",
                        "draft": False,
                        "published_at": "test",
                        "prerelease": True,
                    },
                ],
            )
        if request.url.path == "/token":
            return httpx.Response(200, json={"token": "test-token"})
        assert request.method == "HEAD" and request.url.path.endswith("/manifests/0.13.0")
        assert request.headers["authorization"] == "Bearer test-token"
        return httpx.Response(manifest, headers={"docker-content-digest": "sha256:" + "a" * 64})

    async with httpx.AsyncClient(transport=httpx.MockTransport(serve)) as client:
        result = await check_releases(client, current)
    assert result["state"] == state
    assert len(calls) == (3 if current == "0.12.1" else 1)
    if state == "available":
        assert result["url"].endswith("/releases/tag/v0.13.0")
    else:
        assert "url" not in result
