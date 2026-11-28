# Künye — EPUB & KEPUB Workshop

[Türkçe kurulum ve Field Rules rehberi](README.md)

> **0.4.2 / early beta release candidate.**
> Compare existing and proposed fields and covers with **Keep / Use** controls.
> **Fill empty**, **Use all** and a change summary share the editor screen.
> **Apply and download** exports and checks the selected EPUB/KEPUB in one action.
> Manual JPG/PNG covers, actual image dimensions and optional EPUB 3 remain available.
> See [workflow and test scope](docs/COMPARE-0.4.2.md).

An independent MIT-licensed Python 3.12 / FastAPI metadata provider and web editor
for BookOrbit. This is not an official product of BookOrbit or the metadata sources.

New searches query **Kitapyurdu** and experimental **Kitapseç** within a shared
deadline, interleaving ranked results. If a source fails, available matches return
with `partial: true`. The web editor also supports single-source searches.
1000Kitap was removed from new searches and source selection; previously saved
`/book/1000kitap:<id>` records retain lookup-only compatibility. The provider key
`turkish-metadata`, API routes, `kitapyurdu:<id>` and `kitapsec:<ISBN-13>` IDs remain compatible.

**Validation:** 209 automated tests, Ruff, JavaScript syntax and dependency lock
checks passed. Browser-downloaded EPUB 3 and KEPUB samples passed EPUBCheck 5.4.0
with zero errors and warnings. The installer reported that the 0.4.2 NAS update
and tests passed. This is limited user acceptance testing, not a guarantee for
every book or device; physical ARM64/Kobo testing was not independently confirmed.

Windows Application Control blocked the official BookOrbit checker locally;
the GitHub CI workflow runs it on Ubuntu. **The 0.4.2 GitHub Tests and Publish
container results were not yet verified when this package was prepared.**
Before pulling the registry image, verify successful publication and Public visibility.
See [verification record](docs/preview-verification-0.4.2.json) and [changelog](CHANGELOG.md).

## Source access and content rights

This is an HTML adapter, not a client for an official Kitapyurdu metadata API.
Only observed search/product HTML routes and cover URLs are used. The adapter
checks robots.txt during operation and does not bypass access controls.

Explicit permission for automated metadata access, content reuse or redistribution
has **not been verified**. robots.txt does not grant these rights. The MIT license
covers project code, not third-party descriptions, metadata or cover art.
See [source access review](docs/SOURCE_ACCESS.md) and
[third-party notices](THIRD_PARTY_NOTICES.md).

## Installation — 0.4.2

Docker Engine and Compose v2 are required. Network/IP fields are supplied by
the operator; no personal network settings or credentials are included.

### Build from source

1. Extract the source files into one directory; `Dockerfile`, `app` and
   `main.py` must share the same root.
2. Copy `.env.example` to `.env`.
3. Fill the empty `BOOKORBIT_NETWORK` field with an existing Docker network
   reachable from the BookOrbit server container.
4. Leave `PROVIDER_IMAGE` empty and run:

   ```sh
   docker compose config --quiet
   docker compose up -d --build
   docker compose ps
   ```

The service exposes port 8080 to its Docker network. The web editor is at `/`
on the same service as the BookOrbit API.

### Use the 0.4.2 registry image

Use this method after the **v0.4.2 Publish container** workflow has succeeded
and its package is Public. Set this value in your own `.env` file:

```dotenv
PROVIDER_IMAGE=ghcr.io/firatkupeli/bookorbit-turkish-metadata-provider:0.4.2
```

Then run:

```sh
docker compose config --quiet
docker compose pull
docker compose up -d --no-build
docker compose ps
```

A published Public image can be pulled without GHCR login or a personal token.
The general Compose file uses native architecture. The optional
[Synology macvlan example](docs/SYNOLOGY.md) targets DS224+ / amd64 and requires
the operator's own existing network and unused static IP. Keep only the
selected configuration as `docker-compose.yml` in the NAS installation copy.
The publishing workflow targets amd64/arm64; physical ARM64 runtime testing
has not been performed.

## Connect to BookOrbit

In BookOrbit, add an external provider at `http://turkish-metadata:8080`
on the shared Docker network. For macvlan, use the static IP chosen for
your own installation with port 8080.

Enable **Allow private address** and use a timeout of at least 15 seconds.
Leave Authorization empty unless you set `AUTH_TOKEN`; then enter
`Bearer <your-token>`. Test the connection and review the correct ISBN/edition
in a manual single-book search before configuring automatic metadata.

## Fields and matching

Supported: title, authors, Turkish description, cover, publisher, publication
date/year, page count, source language, ISBN-13 and ISBN-10.
`translators` is an extension that BookOrbit currently does not import.
Subtitle, first publication, series, genres, ratings and audiobook fields
are not advertised.

Search accepts title, author and ISBN. Supplied ISBNs require an exact match.
Without ISBN, known different authors are excluded before and after detail
lookup. The source's ISBN index is incomplete: send title and author alongside
ISBN for a cold cache. An invalid ISBN falls back to supplied title/author text;
invalid ISBN-only requests return 400. Without ISBN, author aliases in another
language may not match; use a validated ISBN in that case. Missing data is
omitted, never fabricated.

For automatic metadata, add the provider first in **Field Rules** for supported
fields. Start with **Fill gaps** to preserve existing values. For Description,
**If provided** can replace an existing description with the Turkish result.
Review a single-book Auto-fill result before saving or applying changes broadly.

## Operation and development

In-memory bounded cache, source pacing, request deadlines, API throttling,
UTF-8, non-root/read-only container, one worker and 256 MiB memory limit.
Settings are in `.env.example`; the EPUB web editor is at `/`.
`/healthz` checks process health, `/docs` provides interactive API documentation.

[Development / offline tests](CONTRIBUTING.md) ·
[Security](SECURITY.md) · [Publishing](docs/PUBLISHING.md) ·
[Changelog](CHANGELOG.md)

[MIT license](LICENSE) for project code. This project is not affiliated with
or endorsed by BookOrbit or Kitapyurdu.
