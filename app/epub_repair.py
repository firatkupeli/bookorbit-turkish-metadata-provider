"""Opt-in, lexical XHTML repairs. Never recover, discard or invent chapter content."""

import copy
import io
import re
import shutil
import zipfile
from html.entities import html5

from app.epub import MAX_BOOK_MIB, MAX_EXPANDED, MAX_UPLOAD, MAX_XML, OPF, EpubError, children
from app.epub_check import PARSE_ERRORS
from app.epub_structure import XHTML, item_path, nodes, xml_document

TOKEN = re.compile(
    r"<!--[\s\S]*?-->|<!\[CDATA\[[\s\S]*?\]\]>|<\?[\s\S]*?\?>|"
    r"<!DOCTYPE(?:\"[^\"]*\"|'[^']*'|[^\"'>])*?>|"
    r"</?[A-Za-z_][\w:.-]*(?:\"[^\"]*\"|'[^']*'|[^\"'>])*?>|[^<]+",
    re.I,
)
NAMED = re.compile(r"&([A-Za-z][A-Za-z0-9]+);")
BARE = re.compile(r"&(?!#(?:[^&<\s;]+);|[A-Za-z][A-Za-z0-9]*;)")
VOID = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
}
XML_ENTITIES = {"amp", "lt", "gt", "apos", "quot"}


def repair_xhtml(book, raw):
    """Return a strictly re-parseable candidate, or None without changing input."""
    if b"<!ENTITY" in raw.upper() or re.search(rb"<!DOCTYPE[^>]*\[", raw, re.I):
        return None
    try:
        source = raw.decode("utf-8")
    except UnicodeError:
        return None
    declaration = re.search(r"<\?xml[^>]*encoding=[\"']([^\"']+)", source, re.I)
    if declaration and declaration[1].lower().replace("_", "-") not in ("utf-8", "utf8"):
        return None
    tokens, position = [], 0
    while position < len(source):
        match = TOKEN.match(source, position)
        if match is None:
            return None
        tokens.append(match[0])
        position = match.end()
    closers = {match[1] for token in tokens if (match := re.fullmatch(r"</([a-z]+)\s*>", token))}
    changes = {"named_entities": 0, "bare_ampersands": 0, "void_elements": 0}
    changed_void = set()

    def named(match):
        name = match[1]
        if name in XML_ENTITIES or name + ";" not in html5:
            return match[0]
        changes["named_entities"] += 1
        return "".join(f"&#{ord(char)};" for char in html5[name + ";"])

    repaired = []
    for token in tokens:
        if token.startswith(("<!--", "<![CDATA[", "<?")) or token.upper().startswith("<!DOCTYPE"):
            repaired.append(token)
            continue
        token = NAMED.sub(named, token)
        token, count = BARE.subn("&amp;", token)
        changes["bare_ampersands"] += count
        start = re.match(r"<([a-z]+)(?=[\s/>])", token)
        if start and start[1] in VOID and start[1] not in closers and not token.endswith("/>"):
            changed_void.add(start[1])
            token = token[:-1].rstrip() + "/>"
            changes["void_elements"] += 1
        repaired.append(token)
    if not any(changes.values()):
        return None
    candidate = "".join(repaired).encode("utf-8")
    if len(candidate) > MAX_XML:
        return None
    document = None
    try:
        document = xml_document(book, candidate)
        root = document.documentElement
        if root.namespaceURI != XHTML or root.localName != "html":
            return None
        if any(
            node.namespaceURI != XHTML for node in nodes(document) if node.tagName in changed_void
        ):
            return None
    except PARSE_ERRORS:
        return None
    finally:
        if document is not None:
            document.unlink()
    return candidate, changes


def repair_book(book):
    replacements, scanned, edits = {}, set(), 0
    budget = 16 * 1024 * 1024
    for item in children(book.manifest, OPF, "item"):
        if item.getAttribute("media-type") not in ("application/xhtml+xml", "text/html"):
            continue
        document = None
        try:
            path = item_path(book, item)
            if path in scanned or path not in book.entries:
                continue
            scanned.add(path)
            size = book.entries[path].file_size
            budget -= size
            if budget < 0 or len(replacements) >= 100:
                break
            if size > MAX_XML:
                continue
            raw = book.read(path, MAX_XML)
            try:
                document = xml_document(book, raw)
                continue
            except PARSE_ERRORS:
                pass
            fixed = repair_xhtml(book, raw)
            if fixed:
                replacements[path] = fixed[0]
                edits += sum(fixed[1].values())
        except (KeyError, *PARSE_ERRORS):
            continue
        finally:
            if document is not None:
                document.unlink()
    if not replacements:
        raise EpubError(
            "Desteklenen basit XML düzeltmesi bulunamadı. "
            "Bölüm silinmedi veya tahmin edilerek yeniden yazılmadı; "
            "kitabı atlayıp devam edebilirsin."
        )
    expanded = sum(
        len(replacements.get(info.filename, b""))
        if info.filename in replacements
        else info.file_size
        for info in book.archive.infolist()
    )
    if expanded > MAX_EXPANDED:
        raise EpubError("Onarılan kitap boyut sınırını aşıyor.")
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.comment = book.archive.comment
        for info in book.archive.infolist():
            target = copy.copy(info)
            if info.filename in replacements:
                archive.writestr(target, replacements[info.filename])
            else:
                with book.archive.open(info) as source, archive.open(target, "w") as destination:
                    shutil.copyfileobj(source, destination, length=65536)
    payload = output.getvalue()
    if len(payload) > MAX_UPLOAD:
        raise EpubError(f"Onarılan EPUB {MAX_BOOK_MIB} MiB sınırını aşıyor.")
    return payload, len(replacements), edits
