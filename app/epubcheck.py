"""Run the configured W3C EPUBCheck installation on a local, bounded input."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote

from app.errors import ProviderError

MAX_REPORT = 4 * 1024 * 1024
SEVERITIES = {"FATAL", "ERROR", "WARNING", "USAGE", "INFO"}


def issue_location(message, entries):
    locations = message.get("locations")
    if not isinstance(locations, list):
        return {}
    for entry in locations:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            continue
        file = unquote(entry["path"])
        if file not in entries:
            continue
        return {
            "file": file,
            **{
                key: entry[key]
                for key in ("line", "column")
                if type(entry.get(key)) is int and entry[key] > 0
            },
        }
    return {}


def parse_report(payload, entries, exit_code):
    data = json.loads(payload)
    checker = data.get("checker") if isinstance(data, dict) else None
    if not isinstance(checker, dict) or not isinstance(data.get("messages"), list):
        raise ValueError("Missing EPUBCheck report")
    version = checker.get("checkerVersion")
    counts = [checker.get(key) for key in ("nFatal", "nError", "nWarning", "nUsage")]
    if not isinstance(version, str) or not re.fullmatch(r"[0-9A-Za-z.+-]{1,32}", version):
        raise ValueError("Invalid EPUBCheck version")
    if any(type(count) is not int or not 0 <= count <= 10_000_000 for count in counts):
        raise ValueError("Invalid EPUBCheck totals")
    fatal, error, warning, usage = counts
    if exit_code not in (0, 1) or bool(exit_code) != bool(fatal + error):
        raise ValueError("Incomplete EPUBCheck run")
    issues = []
    messages = data["messages"]
    for item in messages[:100]:
        if not isinstance(item, dict):
            continue
        code, message, severity = item.get("ID"), item.get("message"), item.get("severity")
        if not isinstance(code, str) or not isinstance(message, str):
            continue
        if not isinstance(severity, str) or severity not in SEVERITIES:
            continue
        issues.append(
            {
                "code": code[:32],
                "message": message[:800],
                "severity": severity.lower(),
                **issue_location(item, entries),
            }
        )
    return {
        "version": version,
        "passed": exit_code == 0,
        "fatal": fatal,
        "errors": error,
        "warnings": warning,
        "issues": issues,
        "issues_truncated": max(len(messages), fatal + error + warning + usage) > len(issues),
    }


def validate_epub(content, entries, settings):
    if not settings.epubcheck_jar:
        raise ProviderError("epubcheck_unavailable", 503)
    jar = Path(settings.epubcheck_jar).resolve()
    java = shutil.which(settings.epubcheck_java)
    if not jar.is_file() or not java:
        raise ProviderError("epubcheck_unavailable", 503)
    try:
        with TemporaryDirectory(prefix="kunye-epubcheck-") as work:
            directory = Path(work)
            publication = directory / "book.epub"
            report = directory / "report.json"
            publication.write_bytes(content)
            # Pass only the OS support variables needed by the separate JVM.
            env = {
                name: os.environ[name] for name in ("SYSTEMROOT", "WINDIR") if name in os.environ
            }
            env.update({"HOME": work, "TEMP": work, "TMP": work, "TMPDIR": work})
            result = subprocess.run(
                [
                    java,
                    "-Xmx112m",
                    "-XX:+UseSerialGC",
                    "-Dfile.encoding=UTF-8",
                    "-Duser.language=en",
                    "-Duser.country=US",
                    f"-Djava.io.tmpdir={work}",
                    "-Djavax.xml.accessExternalDTD=",
                    "-Djavax.xml.accessExternalSchema=",
                    "-Djavax.xml.accessExternalStylesheet=",
                    "-Djava.net.useSystemProxies=false",
                    "-Dhttp.proxyHost=127.0.0.1",
                    "-Dhttp.proxyPort=1",
                    "-Dhttps.proxyHost=127.0.0.1",
                    "-Dhttps.proxyPort=1",
                    "-Dhttp.nonProxyHosts=",
                    "-jar",
                    str(jar),
                    "--quiet",
                    "--json",
                    str(report),
                    str(publication),
                ],
                cwd=directory,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=45,
                check=False,
            )
            with report.open("rb") as stream:
                payload = stream.read(MAX_REPORT + 1)
            if len(payload) > MAX_REPORT:
                raise ValueError("EPUBCheck report exceeds size limit")
            return parse_report(payload, entries, result.returncode)
    except subprocess.TimeoutExpired:
        raise ProviderError("epubcheck_timeout", 503) from None
    except (OSError, ValueError):
        raise ProviderError("epubcheck_failed", 503) from None
