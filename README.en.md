# Künye — EPUB & KEPUB Workshop

[Türkçe kurulum ve Field Rules rehberi](README.md)

> **0.6.0 / early beta release candidate.** Code/QR reader transfer with short `/k`
> path, per-file single-use email codes through optional Gmail SMTP, light/dark
> blue themes and larger text. Date editing includes examples, a calendar and
> original timestamp details. [Delivery setup](docs/SENDING-0.6.0.md) (Turkish).

An independent MIT-licensed Python 3.12 / FastAPI metadata provider and web editor
for BookOrbit. This is not an official product of BookOrbit or the metadata sources.

New searches query **Kitapyurdu** and experimental **Kitapseç** within a shared
deadline, interleaving ranked results. Available matches return with `partial: true`
when a source fails. The web editor also supports single-source searches.
1000Kitap remains lookup-only for previously saved records. The provider key
`turkish-metadata`, API routes, `kitapyurdu:<id>` and `kitapsec:<ISBN-13>` remain compatible.

**Validation:** 330 local automated tests, Ruff, JavaScript syntax, editor date
serialization and dependency-lock checks passed. The installer reported a successful
0.6.0 NAS update and tests. Runtime sources match that NAS bundle. This is limited
user acceptance; delivery to a physical Kindle and physical ARM64 testing remain
unverified. **0.6.0 GitHub CI and image publication are pending as this package is
prepared.** The official API checker and container checks run in Ubuntu CI.
See [verification record](docs/preview-verification-0.6.0.json) and [changelog](CHANGELOG.md).

## Source access and content rights

This is an HTML adapter, not a client for an official Kitapyurdu metadata API.
Only observed search/product HTML routes and cover URLs are used. The adapter
checks robots.txt during operation and does not bypass access controls.

Explicit permission for automated metadata access, content reuse or redistribution
has **not been verified**. robots.txt does not grant these rights. The MIT license
covers project code, not third-party descriptions, metadata or cover art.
See [source access review](docs/SOURCE_ACCESS.md) and
[third-party notices](THIRD_PARTY_NOTICES.md).

## Installation — 0.6.0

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

### Use the 0.6.0 registry image

Use this method after the **v0.6.0 Publish container** workflow has succeeded
and its package is Public. Set this value in your own `.env` file:

```dotenv
PROVIDER_IMAGE=ghcr.io/firatkupeli/bookorbit-turkish-metadata-provider:0.6.0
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

## Reader and email delivery

Open this installation's `/k` page in the Kobo browser (`/receive` remains valid).
Enter its code in the editor or scan its QR with a phone. Choose Kobo KEPUB output
if desired, send, then tap the reader's download link. One session receives one
book and expires after 10 minutes; this does not synchronize a Kobo cloud library.

Email is opt-in. Configure your server's SMTP credentials in your own `.env`, then
enable `MAIL_ENABLED=true` and `MAIL_CODE_ENABLED=true`. For normal email, enter
the same address in both fields. For Kindle, use a readable normal inbox for the
code and the device's `@kindle.com` address for the attachment. Approve the server's
sender address in the Amazon account. Verification of the normal inbox does not
prove ownership of a separate Kindle address.

A six-digit code expires in 10 minutes, locks after five wrong attempts, and
authorizes one prepared file and one SMTP attempt. File/selection/recipient changes
require a new code. Wait at least 60 seconds for another code. `MAIL_DAILY_LIMIT=20`
shares a 24-hour budget across codes and attachments; counters reset on restart.
The owner key is not needed for this flow. Existing provider auth and recipient
allowlists remain enforced. SMTP acceptance does not confirm device delivery.
Email accepts standard EPUB attachments up to 17 MiB and rejects KEPUB inputs.
See [delivery setup](docs/SENDING-0.6.0.md) (Turkish).

Light/dark blue themes and larger text are available in the appearance controls.
Date examples and a calendar help editing; Keep preserves original timestamps.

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
