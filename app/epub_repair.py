"""Opt-in repairs to XHTML syntax and internal link targets."""

import copy
import io
import re
import shutil
import zipfile
from html.entities import html5
from urllib.parse import quote, urlsplit
from xml.parsers.expat import XML_PARAM_ENTITY_PARSING_NEVER, ExpatError, ParserCreate

from app.epub import MAX_BOOK_MIB, MAX_EXPANDED, MAX_UPLOAD, MAX_XML, OPF, EpubError, children
from app.epub_check import PARSE_ERRORS, XML
from app.epub_structure import XHTML, href_path, item_path, nodes, relative_href, xml_document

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
START_TAG = re.compile(rb"<[^\s/>]+")
ATTRIBUTE = re.compile(rb"""\s+([^\s=/>]+)\s*=\s*(["'])(.*?)\2""", re.S)
LINK_INLINE = {"a", "b", "em", "i", "small", "span", "strong", "sub", "sup"}
LINK_BLOCK = {"aside", "dd", "div", "dt", "li", "p"}
LINK_CONTEXT = LINK_INLINE | LINK_BLOCK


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


def replace_link_values(raw, redirects):
    """Use XML element offsets to change only the relevant href value bytes."""
    parser = ParserCreate(namespace_separator=" ")
    # These documents were checked by xml_document before reaching this pass.
    parser.SetParamEntityParsing(XML_PARAM_ENTITY_PARSING_NEVER)
    spans = []

    def start_element(name, attributes):
        replacement = redirects.get(attributes.get("href")) if name == f"{XHTML} a" else None
        if replacement is None:
            return
        tag = START_TAG.match(raw, parser.CurrentByteIndex)
        if not tag:
            return
        position = tag.end()
        while match := ATTRIBUTE.match(raw, position):
            if match[1] == b"href":
                start, end = match.span(3)
                spans.append((start, end, replacement.encode("ascii")))
                break
            position = match.end()

    parser.StartElementHandler = start_element
    try:
        parser.Parse(raw, True)
    except ExpatError:
        return raw, 0
    pieces = []
    position = 0
    for start, end, value in spans:
        pieces.extend((raw[position:start], value))
        position = end
    pieces.append(raw[position:])
    return b"".join(pieces), len(spans)


def link_owner(element):
    """Find a link's own ID or the ID of its immediate text block."""
    for _ in range(5):
        if element.namespaceURI != XHTML or element.localName not in LINK_CONTEXT:
            break
        ids = {element.getAttribute("id"), element.getAttributeNS(XML, "id")} - {""}
        if len(ids) == 1:
            return next(iter(ids))
        if ids or element.localName in LINK_BLOCK:
            break
        element = element.parentNode
    return None


def link_target(path, href):
    try:
        return href_path(path, href) if not urlsplit(href).query else None
    except PARSE_ERRORS:
        return None


def index_reciprocal_links(links, folded_ids):
    """Index cross-file links whose endpoints can identify their own return links."""
    index = {}
    for path, hrefs in links.items():
        outgoing = {}
        for href, owners in hrefs.items():
            for owner in owners - {None}:
                outgoing[owner] = None if owner in outgoing else href
        for href, owners in hrefs.items():
            target = link_target(path, href)
            if not target or not target[1]:
                continue
            matches = index.setdefault((path, *target), set())
            for owner in owners:
                unique = owner and folded_ids.get((path, owner.casefold())) == owner
                matches.add(owner if unique and outgoing[owner] == href else None)
    return index


def reciprocal_target(index, source, target, broken_fragment):
    if source == target:
        return None
    owners = index.get((source, target, broken_fragment), ())
    if len(owners) != 1 or not (owner := next(iter(owners))):
        return None
    candidates = index.get((target, source, owner), ())
    same_section = index.get((source, source, owner), ())
    if broken_fragment in same_section:
        # Repeated note IDs across chapters are common. The original ID and
        # its unique return link must both be present in the source chapter.
        return (source, broken_fragment) if len(same_section) == 1 and not candidates else None
    if len(candidates) == 1 and (fragment := next(iter(candidates))):
        return target, fragment
    return None


def repair_link_targets(book, replacements):
    if any(node.hasAttributeNS(XML, "base") for node in nodes(book.document)):
        return 0
    # A partial scan cannot establish that a destination is unique.
    pages, destinations, links = {}, {}, {}
    folded_paths, folded_ids = {}, {}
    byte_budget, node_budget = 16 * 1024 * 1024, 250000
    for item in children(book.manifest, OPF, "item"):
        if item.getAttribute("media-type") not in ("application/xhtml+xml", "text/html"):
            continue
        document = None
        try:
            path = item_path(book, item)
            if path in pages:
                continue
            raw = replacements[path] if path in replacements else book.read(path, MAX_XML)
            byte_budget -= len(raw)
            if byte_budget < 0:
                return 0
            document = xml_document(book, raw)
            if document.documentElement.namespaceURI != XHTML:
                return 0
            elements = nodes(document)
            node_budget -= len(elements)
            if node_budget < 0:
                return 0
            anchors = pages[path] = set()
            folded_path = path.casefold()
            folded_paths[folded_path] = None if folded_path in folded_paths else path
            hrefs = {}
            custom_base = False
            for element in elements:
                identifiers = {element.getAttribute("id"), element.getAttributeNS(XML, "id")}
                if element.namespaceURI == XHTML and element.localName == "a":
                    identifiers.add(element.getAttribute("name"))
                    if href := element.getAttribute("href"):
                        hrefs.setdefault(href, set()).add(link_owner(element))
                for identifier in identifiers - {""}:
                    destinations[identifier] = None if identifier in destinations else path
                    anchors.add(identifier)
                    folded = (path, identifier.casefold())
                    folded_ids[folded] = None if folded in folded_ids else identifier
                custom_base |= element.hasAttributeNS(XML, "base") or (
                    element.namespaceURI == XHTML
                    and element.localName == "base"
                    and element.hasAttribute("href")
                )
            if hrefs and not custom_base:
                links[path] = hrefs
        except PARSE_ERRORS:
            return 0
        finally:
            if document is not None:
                document.unlink()

    reciprocal = index_reciprocal_links(links, folded_ids)
    edits = 0
    for path, hrefs in links.items():
        if path not in replacements and len(replacements) >= 100:
            continue
        redirects = {}
        for href in hrefs:
            if not (target := link_target(path, href)):
                continue
            old_path, fragment = target
            destination = None
            if old_path not in book.entries:
                matched_path = folded_paths.get(old_path.casefold())
                if matched_path and (
                    not fragment or folded_ids.get((matched_path, fragment.casefold())) == fragment
                ):
                    destination = matched_path
            elif old_path in pages and fragment and fragment not in pages[old_path]:
                # Repair an exact (relocated) ID first, then an unambiguous case
                # mismatch on the chapter the link already points to.
                destination = destinations.get(fragment)
                if not destination and fragment not in destinations:
                    match = folded_ids.get((old_path, fragment.casefold()))
                    if match:
                        destination, fragment = old_path, match
                if not destination and (
                    match := reciprocal_target(reciprocal, path, old_path, fragment)
                ):
                    destination, fragment = match
            if destination:
                prefix = (
                    "" if destination == path and fragment else relative_href(path, destination)
                )
                redirects[href] = prefix + ("#" + quote(fragment, safe="") if fragment else "")
        if redirects:
            raw = replacements[path] if path in replacements else book.read(path, MAX_XML)
            updated, count = replace_link_values(raw, redirects)
            if count and len(updated) <= MAX_XML:
                replacements[path] = updated
                edits += count
    return edits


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
    edits += repair_link_targets(book, replacements)
    if not replacements:
        raise EpubError(
            "Desteklenen basit XML düzeltmesi veya tek hedefi doğrulanabilen "
            "kopuk bağlantı bulunamadı."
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
