import asyncio
import math
import re
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin, urlsplit

import httpx

from app.config import Settings
from app.errors import ProviderError, SourceNotFound
from app.robots import RobotsPolicy

SITE = "https://www.kitapyurdu.com"
MAX_BODY = 2 * 1024 * 1024


def retry_seconds(value: str | None) -> int:
    try:
        seconds = int(value or "")
    except ValueError:
        try:
            stamp = parsedate_to_datetime(value or "")
            seconds = math.ceil((stamp - datetime.now(UTC)).total_seconds())
        except (ValueError, TypeError, OverflowError):
            seconds = 60
    return max(1, min(seconds, 86400))


def validate_url(url: str, site: str = SITE) -> None:
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or parsed.netloc != urlsplit(site).netloc
        or parsed.username
        or parsed.fragment
    ):
        raise ProviderError("unsafe_source_url")


class SourceHttpClient:
    def __init__(
        self,
        settings: Settings,
        client: httpx.AsyncClient,
        site=SITE,
        images=False,
        text_encoding="utf-8",
        allow_missing_robots=False,
        json_data=False,
    ):
        self.settings = settings
        self.client = client
        self.site = site
        self.images = images
        self.json_data = json_data
        self.text_encoding = text_encoding
        self.allow_missing_robots = images and allow_missing_robots
        self._lock = asyncio.Lock()
        self._robots_lock = asyncio.Lock()
        self._policy: RobotsPolicy | None = None
        self._robots_expires = 0.0
        self._next_start = 0.0
        self._paused_until = 0.0
        self._crawl_delay = 0.0

    def _check_pause(self) -> None:
        remaining = self._paused_until - time.monotonic()
        if remaining > 0:
            raise ProviderError("source_rate_limited", 429, math.ceil(remaining))

    async def _raw(self, url: str, robots: bool = False) -> str | bytes:
        babil_asset = self.images and self.site == "https://babil.com" and not robots
        if babil_asset:
            if not re.fullmatch(
                r"https://babil\.com/catalog-api/bucket/bookCovers/download/"
                r"catalog%2[Ff]book-covers%2[Ff][\w-]+\.(?:jpg|jpeg|png)",
                url,
            ):
                raise ProviderError("unsafe_source_url")
        for _ in range(4):
            parsed = urlsplit(url)
            signed_asset = (
                babil_asset and parsed.netloc == "mindbricks-babil-eu.s3.eu-central-1.amazonaws.com"
            )
            if signed_asset:
                if (
                    parsed.scheme != "https"
                    or parsed.fragment
                    or not re.fullmatch(
                        r"/catalog/book-covers/[\w-]+\.(?:jpg|jpeg|png)", parsed.path
                    )
                ):
                    raise ProviderError("unsafe_source_url")
            else:
                validate_url(url, self.site)
                if babil_asset and not re.fullmatch(
                    r"https://babil\.com/catalog-api/bucket/bookCovers/download/"
                    r"catalog%2[Ff]book-covers%2[Ff][\w-]+\.(?:jpg|jpeg|png)",
                    url,
                ):
                    raise ProviderError("unsafe_source_url")
            if not robots and not signed_asset and self._policy is not None:
                if not self._policy.can_fetch(self.settings.user_agent, url):
                    raise ProviderError("source_robots_disallowed", 503)
            async with self._lock:
                self._check_pause()
                # Windows event loops can wake a sleep before its requested deadline.
                while (remaining := self._next_start - time.monotonic()) > 0:  # noqa: ASYNC110
                    await asyncio.sleep(remaining)
                self._check_pause()
                self._next_start = time.monotonic() + max(
                    self.settings.source_interval_seconds, self._crawl_delay
                )
                try:
                    headers = (
                        {"Accept": "application/json"} if self.json_data and not robots else {}
                    )
                    async with self.client.stream("GET", url, headers=headers) as response:
                        # Pace from received headers too: a busy event loop may delay dispatch.
                        self._next_start = time.monotonic() + max(
                            self.settings.source_interval_seconds, self._crawl_delay
                        )
                        if response.status_code == 429:
                            delay = retry_seconds(response.headers.get("Retry-After"))
                            self._paused_until = time.monotonic() + delay
                            raise ProviderError("source_rate_limited", 429, delay)
                        if response.is_redirect:
                            target = response.headers.get("location")
                            if not target:
                                raise ProviderError("invalid_source_redirect")
                            url = urljoin(url, target)
                            continue
                        if response.status_code == 404:
                            raise SourceNotFound()
                        if response.status_code != 200:
                            code = (
                                "source_access_refused"
                                if response.status_code in (401, 403)
                                else "source_http_error"
                            )
                            raise ProviderError(code)
                        if not robots:
                            kind = response.headers.get("content-type", "").split(";")[0]
                            valid = (
                                kind in ("image/jpeg", "image/png")
                                if self.images
                                else kind == ("application/json" if self.json_data else "text/html")
                            )
                            if not valid:
                                raise ProviderError("source_invalid_content_type")
                        limit = 5 * 1024 * 1024 if self.images and not robots else MAX_BODY
                        body = bytearray()
                        async for chunk in response.aiter_bytes():
                            if len(body) + len(chunk) > limit:
                                raise ProviderError("source_response_too_large")
                            body.extend(chunk)
                        if self.images and not robots:
                            return bytes(body)
                        encoding = response.charset_encoding or self.text_encoding
                        if encoding.lower() not in ("utf-8", "windows-1254", "iso-8859-9"):
                            encoding = self.text_encoding
                        return body.decode(encoding, errors="replace")
                except httpx.TimeoutException:
                    raise ProviderError("source_timeout", 503) from None
                except httpx.HTTPError:
                    raise ProviderError("source_network_error", 502) from None
        raise ProviderError("too_many_source_redirects")

    async def _ensure_robots(self) -> None:
        async with self._robots_lock:
            if self._policy is not None and time.monotonic() < self._robots_expires:
                return
            try:
                text = await self._raw(self.site + "/robots.txt", robots=True)
            except SourceNotFound:
                # RFC 9309 section 2.3.1.3 permits crawling when robots is absent.
                # Opt in only for the fixed cover CDN; 403/429/5xx still stop access.
                if not self.allow_missing_robots:
                    raise ProviderError("source_robots_unavailable", 503) from None
                text = "User-agent: *\nDisallow:\n"
            except ProviderError as error:
                if error.status == 429:
                    raise
                raise ProviderError("source_robots_unavailable", 503) from None
            if "user-agent:" not in text.lower():
                raise ProviderError("source_robots_invalid", 503)
            policy = RobotsPolicy(self.site + "/robots.txt")
            policy.parse(text.splitlines())
            self._policy = policy
            self._robots_expires = time.monotonic() + 3600
            self._crawl_delay = float(policy.crawl_delay(self.settings.user_agent) or 0)
            rate = policy.request_rate(self.settings.user_agent)
            if rate and rate.requests:
                self._crawl_delay = max(self._crawl_delay, rate.seconds / rate.requests)

    async def get(self, url: str) -> str | bytes:
        validate_url(url, self.site)
        self._check_pause()
        await self._ensure_robots()
        return await self._raw(url)
