# Künye — EPUB & KEPUB Workshop

[Türkçe](README.md)

Upload a book, find its edition, choose **Keep / Use** for each field, then
download an edited EPUB or Kobo KEPUB. Also works as a BookOrbit metadata provider.

**0.7.0 / early beta release candidate:** Babil, series name/number, separate
email and Kindle flows, sun and A/A buttons, and a compact Kobo `/k` page.
[Release notes](docs/RELEASE-NOTES-0.7.0.md).

**Babil is experimental:** one local live search/cover check passed, but the
installer reported Babil did not work on the NAS. The cause is undetermined
without an error response; an IP ban has not been confirmed. Other NAS tests
were reported successful. Kitapyurdu, Kitapseç and manual editing remain available.

**Validation:** 364 local automated tests passed. Runtime files match the NAS
test bundle. GitHub Tests, the new image publication and real Kindle delivery
need separate verification. [Test scope](docs/publication-verification-0.7.0.json).

## 1. Prerequisites

Docker Engine/Desktop with Docker Compose v2, 256 MiB container memory, and
internet access to the selected catalog. BookOrbit is optional for the web editor.
Source access may differ between home and cloud IP addresses.

## 2. Quick start — web editor

1. Download and extract your version’s source ZIP from
   [Releases](https://github.com/firatkupeli/bookorbit-turkish-metadata-provider/releases).
   If the tag is not available yet, use **Code → Download ZIP** on the repository page.
   Open a terminal in the directory containing `Dockerfile` and `compose.quickstart.yaml`.
2. Start:

   ```sh
   docker compose -f compose.quickstart.yaml up -d --build
   ```

3. Check:

   ```sh
   curl -fsS http://127.0.0.1:8080/healthz
   ```

4. Open **http://localhost:8080**, upload an EPUB/KEPUB, find an edition, choose
   fields to use, and download. Your original file is preserved.

The default binding is local to this computer. To access another server/NAS,
create `.env` in this directory:

```dotenv
KUNYE_BIND_IP=0.0.0.0
KUNYE_PORT=8080
```

Run the start command again, then open `http://YOUR_SERVER:8080`. Use your
existing HTTPS reverse proxy for external access. SMTP secrets remain server-side.

## 3. Connect BookOrbit

**When updating an existing deployment, keep its Compose file, network, fixed
IP, and saved provider URL.** The quick-start file does not replace a macvlan setup.

For a new installation sharing BookOrbit’s Docker network:

1. Copy `.env.example` to `.env`.
2. Set `BOOKORBIT_NETWORK=YOUR_EXISTING_DOCKER_NETWORK`.
3. Run:

   ```sh
   docker compose -f compose.yaml up -d --build
   ```

4. In BookOrbit → Settings → Metadata → Providers → **Add provider**, enter
   `http://turkish-metadata:8080`. If AUTH_TOKEN is set, supply the same token.
   Enable the provider; select Field Rules separately for automatic use.

The provider key **turkish-metadata**, endpoints, and existing edition IDs stay
compatible. BookOrbit searches Kitapyurdu, Kitapseç, and Babil together; the web
editor also allows a single source. Results from working sources remain available
when another source fails. Babil is experimental; sequence numbers are not inferred.

For a new Synology fixed-IP setup, copy `.env.synology.example` to `.env`, set
`BOOKORBIT_NETWORK` and `PROVIDER_IPV4_ADDRESS` to your own existing network and an
unused IP, then create the project using `compose.synology.yaml`. Open
`http://YOUR_ASSIGNED_IP:8080`. [Synology guide](docs/SYNOLOGY.md).

Keep only one automatically selected Compose file per project or always pass
`-f`. Duplicate `compose.yaml` / `docker-compose.yml` files may select the wrong
configuration. Reusing a container name in a second project causes a name conflict.

## 4. Edit the book

- **Series name / number:** enter a name and optional number such as `1`, `2`, or
  `1.5`. Keep preserves existing metadata. EPUB 2 uses Calibre series metadata;
  EPUB 3 also uses collection/group-position metadata. Other collections survive.
- **Date:** use `27.02.2025`, `2025-02-27`, `2025-02`, `2025`, or the calendar.
  Keep preserves the original timestamp and timezone.
- **Cover:** select the catalog image or upload JPG/PNG up to 5 MiB. Pixel sizes
  are displayed. The existing cover page is updated.
- **Format:** preserve EPUB/KEPUB, convert EPUB to Kobo KEPUB, or optionally
  upgrade to EPUB 3. Review the book-check report before downloading.
- The sun button switches light/dark themes; the small/large A button changes
  font size. Preferences persist in this browser.

## 5. Send to Kobo

1. Open your Künye address followed by **`/k`** in the Kobo browser.
2. Scan its QR with your phone or enter the code in the editor’s Kobo section.
3. Choose the download format; select **Kobo KEPUB** if desired, then send.
4. Tap the book’s download link on Kobo.

The session lasts 10 minutes. Temporary files are deleted on expiry or session
closure. `/receive` remains an alias. This is browser download, not cloud sync.
The reader must be able to reach your Künye server.

## 6. Gmail and one-time email codes

Enable Google two-step verification and create a Google [app password](https://support.google.com/accounts/answer/185833).
Add the following to your private `.env`; keep all existing unrelated settings:

```dotenv
MAIL_ENABLED=true
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_STARTTLS=true
SMTP_USERNAME=your-address@gmail.com
SMTP_PASSWORD=YOUR_GOOGLE_APP_PASSWORD
SMTP_FROM=your-address@gmail.com
MAIL_CODE_ENABLED=true
MAIL_DAILY_LIMIT=20
```

Do not upload `.env` to GitHub. Recreate using your actual Compose file:

```sh
docker compose -f compose.quickstart.yaml up -d --force-recreate
```

Use `-f compose.yaml` for the shared-network install, or your existing Synology
project file. A restart alone does not load changed environment variables.

- **Email me:** enter one readable email address. Both the code and the edited
  attachment go there.
- **Send to Kindle:** enter a readable verification email and your Amazon
  `@kindle.com` target. Add the configured SMTP sender to Amazon’s **Approved
  Personal Document E-mail List**. Send standard EPUB, not KEPUB. SMTP acceptance
  does not confirm physical Kindle delivery.
- Each code binds one file and target. Changing selections, file, or destination
  requires a new code. Codes expire after 10 minutes and allow five wrong attempts.
- The default daily limit of 20 counts both code messages and book messages.
  Owner-key sending remains a separate optional feature.

## 7. Update and troubleshoot

Put updated source files in the existing directory. Keep your private `.env`
and Compose network/IP settings, then use your actual Compose filename:

```sh
docker compose -f compose.quickstart.yaml up -d --build
docker compose -f compose.quickstart.yaml logs --tail=50
docker compose -f compose.quickstart.yaml stop
```

**After** the v0.7.0 Publish container workflow succeeds, set `.env` `PROVIDER_IMAGE` to
`ghcr.io/firatkupeli/bookorbit-turkish-metadata-provider:0.7.0`, run
`docker compose -f compose.quickstart.yaml pull`, then
`docker compose -f compose.quickstart.yaml up -d --no-build`.

| Symptom | First check |
| --- | --- |
| Port already used | Change KUNYE_PORT; retain the correct reverse-proxy target |
| Source 403/406 | Try another source or edit manually; access controls are respected |
| Partial results | Use available results or retry later |
| Mail disabled | Check .env, MAIL_ENABLED/MAIL_CODE_ENABLED, then recreate |
| Code arrived but no book | Recipient, spam, SMTP Sent folder, Amazon sender approval |
| Old interface | Hard refresh the page |
| Container name conflict | Inspect the old project using that name |

## Sources, API and development

Kitapyurdu and Kitapseç use their public HTML pages. Babil uses the anonymous
catalog endpoints observed in its own website. Robots rules use the most specific
matching path, and requests are paced. 1000Kitap remains lookup-only for saved IDs.
Content-reuse permission has not been verified; MIT covers project code.
[Source review](docs/SOURCE_ACCESS.md) · [Babil review](docs/BABIL.md).

API: `/healthz`, `/provider/info`, `/search`, `/book/{id}`. Wire fields include
`title`, `authors`, `description`, `cover`, `publisher`, `pages`, `languageCode`,
`publishedYear`, `publishedDate`, `isbn13`/`isbn10`, and source-provided `series`.
`translators` is a separate extension. ISBN matching is exact; missing data is not
invented. [Conformance checker](tools/conformance/main.go).

```sh
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
ruff check .
python tools/prepare_release.py --check-only
```

[MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md).
