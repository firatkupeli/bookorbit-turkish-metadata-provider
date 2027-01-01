# Künye — EPUB & KEPUB Workshop

[Türkçe](README.md)

Upload a book, find its edition, choose **Keep / Use** for each field, then
download an edited EPUB or Kobo KEPUB. Also works as a BookOrbit metadata provider.

**0.15.0 release candidate.** Paginated reader profiles, a dedicated Book Health tab and Turkish typography suggestions. [Release notes in Turkish](docs/RELEASE-NOTES-0.15.0.md)

## Run the published image

With Docker installed, run this command:

```sh
docker run -d --name kunye -p 127.0.0.1:8080:8080 --init --read-only --tmpfs /tmp:rw,size=64m,mode=1777 --memory 512m --cap-drop ALL --security-opt no-new-privileges:true ghcr.io/firatkupeli/bookorbit-turkish-metadata-provider:0.15.0
```

**[Open Künye](http://localhost:8080)** and select an EPUB or KEPUB. Docker downloads the image on first use. Email settings are optional.

For a NAS, follow the [Synology setup steps](#synology-container-manager).

**Automatic search.** Künye searches Kitapyurdu first, then tries Kitapseç if the first source fails or finds no matches. Each result shows its source and flags an exact ISBN match. If neither source returns a book, continue editing manually. Exports retain the uploaded name with a `-kunye` suffix, for example `My Book-kunye.kepub.epub`.

Select **Open Library** by itself or under **Tüm kaynaklar (All sources)** in the web editor. Batch searches flag editions with a different ISBN for review.

### Synology Container Manager

1. In **Container Manager → Project → Create**, name the project `kunye` and pick a new project folder.
2. Select **Create docker-compose.yml** and paste this YAML.

   ```yaml
   services:
     turkish-metadata:
       image: ghcr.io/firatkupeli/bookorbit-turkish-metadata-provider:0.15.0
       restart: unless-stopped
       init: true
       read_only: true
       mem_limit: 512m
       tmpfs:
         - /tmp:rw,size=64m,mode=1777
       cap_drop: [ALL]
       security_opt:
         - no-new-privileges:true
       ports:
         - "8080:8080"
       # env_file:
       #   - ./.env
       logging:
         driver: json-file
         options:
           max-size: "5m"
           max-file: "2"
   ```

3. Click **Next**, finish setup, and start the project. From a device on the same network, open `http://NAS_ADDRESS:8080` and replace `NAS_ADDRESS` with your NAS’s existing IP address.

Compose creates a bridge network for the project and downloads the published image. The web editor runs without `.env` or a BookOrbit installation. If port `8080` is already in use on the NAS, change the mapping to `"8088:8080"` and open port `8088` in your browser.

On Linux and other Docker hosts, download [compose.bridge.yaml](compose.bridge.yaml) and run `docker compose -f compose.bridge.yaml up -d`. Open the web editor using the server’s LAN IP address.

For Gmail or Kindle delivery, create a `.env` file in the project folder from the [example settings](.env.example). After configuring [Gmail](#gmail-and-one-time-email-codes), uncomment both `env_file` lines in the YAML and recreate the service.

### Local Docker Compose setup

For access from the computer running Docker, download the versioned Compose file and start it.

```sh
curl -fSLo compose.quickstart.yaml https://raw.githubusercontent.com/firatkupeli/bookorbit-turkish-metadata-provider/v0.15.0/compose.quickstart.yaml
docker compose -f compose.quickstart.yaml up -d
```

Open [localhost:8080](http://localhost:8080). To allow access from the LAN, use the bridge example above or set `KUNYE_BIND_IP` and `KUNYE_PORT` in the `.env` for this Compose file.

### Build from source

For development or testing before image publication, open a terminal in the source directory containing the Dockerfile:

```sh
docker build -t kunye:0.15.0-local .
docker run -d --name kunye-local -p 127.0.0.1:18095:8080 --init --read-only --tmpfs /tmp:rw,size=64m,mode=1777 --memory 512m --cap-drop ALL --security-opt no-new-privileges:true kunye:0.15.0-local
```

[Open the local build](http://localhost:18095). Append `/healthz` to check the service.

## Books, Edit and Send

- **Kitaplar (Books):** upload files, manage the full-width list, fetch shared metadata and download ready books as a ZIP.
- **Düzenle (Edit):** open a book from the list, find an edition, and choose Keep/Use for its fields and cover.
- **Gönder (Send):** send the selected book to Kobo, email or Kindle.

The shared header shows the selected title, cover, author and filename. Previous/next buttons retain each book's edits and output settings. Switching these three tabs keeps a pending email code; another file or recipient needs a new code. [Workflow guide](docs/THREE-TABS-0.10.0.md).

## Save and resume (optional)

Click **Çalışmayı kaydet** to store originals, edits, cover images, output settings and list filters in this browser. No automatic saving: save again after further changes. On your next visit, choose **Devam et**. Credentials, recipient addresses and delivery codes are excluded. Browser cleanup or storage eviction can remove the record; only one work record is kept per site address.

Search title, author or filename and combine it with All/Ready/Review/Error. Selection and batch actions apply only to visible selected books. Enable **Yalnız boş alanları doldur** for empty-only updates; existing values and manual clears remain intact. Kindle setup help displays this server's actual sender for your Amazon approved-sender list.

## Tags and repair

Read existing subject tags or add/remove them manually with Keep/Use. Source adapters do not fetch new tags. Choosing an edition shows differing fields by default; use **Tüm alanlar** to reveal all fields.

Choose **Onarmayı dene (Try repair)** to fix supported XHTML errors and broken links whose target appears once in the book. Repairs apply to a working copy. Review any remaining findings or choose **Onarımı geri al (Undo repair)** to return to the original.

## EPUB Health

Open **Edit → EPUB Health** for the quick check and technical score. Run
**EPUBCheck** for a separate conformance report. The Docker image includes
EPUBCheck 5.4.0 and Java. Allocate 512 MiB of container memory for large EPUB
checks. [EPUB Health guide in Turkish](docs/EPUB-HEALTH.md).

## Batch editing

Select several EPUB/KEPUB files, choose shared fields, then use **Seçilenlerin bilgilerini bul** to search sequentially. A single exact ISBN match can be prepared automatically; other editions wait for review. Covers stay unchanged until you explicitly choose to replace them.

Each book retains its own field choices, cover and output format. **Uygula ve sıradaki (Apply and next)** prepares the current book for the ZIP and opens the next book. At the end, it returns to Books. **Hazır olanları ZIP indir** downloads selected ready books and handles duplicate names automatically. Books with only broken internal link targets can be included, with the findings visible in the list.

The queue lives in this tab unless you explicitly save it in this browser. Send transfers the selected book only; each email delivery needs a new code. [Batch workflow and limits](docs/BATCH-0.9.0.md).

## Connect BookOrbit

**When updating an existing deployment, keep its Compose file, network, fixed
IP, and saved provider URL.**

For a new installation sharing BookOrbit’s Docker network:

1. After publication, download the configuration into an empty directory.

   ```sh
   curl -fSLo compose.yaml https://raw.githubusercontent.com/firatkupeli/bookorbit-turkish-metadata-provider/v0.15.0/compose.yaml
   curl -fSLo .env https://raw.githubusercontent.com/firatkupeli/bookorbit-turkish-metadata-provider/v0.15.0/.env.example
   ```

2. Set `BOOKORBIT_NETWORK=YOUR_EXISTING_DOCKER_NETWORK`.
3. Run:

   ```sh
   docker compose -f compose.yaml up -d
   ```

4. In BookOrbit → Settings → Metadata → Providers → **Add provider**, enter
   `http://turkish-metadata:8080`. If AUTH_TOKEN is set, supply the same token.
   Enable the provider; select Field Rules separately for automatic use.

BookOrbit uses the **turkish-metadata** provider key and searches Kitapyurdu and Kitapseç together.

For a new Synology fixed-IP setup, download [compose.synology.yaml](compose.synology.yaml) and [.env.synology.example](.env.synology.example). Rename the example file to `.env`, then set
`BOOKORBIT_NETWORK` and `PROVIDER_IPV4_ADDRESS` to your own existing network and an
unused IP, then create the project using `compose.synology.yaml`. Open
`http://YOUR_ASSIGNED_IP:8080`. [Synology guide](docs/SYNOLOGY.md).

Keep only one automatically selected Compose file per project or always pass
`-f`. Duplicate `compose.yaml` / `docker-compose.yml` files may select the wrong
configuration. Reusing a container name in a second project causes a name conflict.

## Edit the book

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

## Send to Kobo

1. Open your Künye address followed by **`/k`** in the Kobo browser.
2. Scan its QR with your phone or enter the code in the editor’s Kobo section.
3. Choose the download format; select **Kobo KEPUB** if desired, then send.
4. Tap the book’s download link on Kobo.

The session lasts 10 minutes. Temporary files are deleted on expiry or session
closure. `/receive` remains an alias. This is browser download, not cloud sync.
The reader must be able to reach your Künye server.

## Gmail and one-time email codes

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

## Update

Once the new image is published, use your existing Compose file. For a pinned version such as `0.15.0`, set `image` to the version you want. If you use `PROVIDER_IMAGE` to select the image, update that value in `.env`. The `0.15` tag follows new `0.15.x` images as they are published.

Run these commands from the project directory containing `compose.yaml` or `docker-compose.yml`.

```sh
docker compose pull
docker compose up -d
```

If you selected a file with `-f` during setup, pass the same file when updating. The local quick-start example is below.

```sh
docker compose -f compose.quickstart.yaml pull
docker compose -f compose.quickstart.yaml up -d
```

Keep your existing network, IP and email settings.

## Troubleshooting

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

Kitapyurdu and Kitapseç use public HTML, respect source access rules, and pace requests. 1000Kitap remains lookup-only for saved IDs. Content reuse permission has not been verified. MIT covers the project code. [Source review](docs/SOURCE_ACCESS.md)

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
