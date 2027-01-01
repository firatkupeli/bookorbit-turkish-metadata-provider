"""Extract a bounded, inert reading sample from the EPUB spine."""

from xml.dom import Node

from app.epub import MAX_XML, OPF, EpubError, children
from app.epub_check import PARSE_ERRORS
from app.epub_structure import XHTML, item_path, nodes, xml_document

PREVIEW_CHAPTERS = 12
PREVIEW_BYTES = 4 * 1024 * 1024
PREVIEW_TEXT = 8000
PREVIEW_NODES = 1800
TEXT_MEDIA = {"application/xhtml+xml", "text/html"}
TAGS = {
    "p",
    "div",
    "span",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "blockquote",
    "pre",
    "code",
    "strong",
    "em",
    "b",
    "i",
    "u",
    "s",
    "small",
    "sub",
    "sup",
    "br",
    "hr",
    "ol",
    "ul",
    "li",
    "dl",
    "dt",
    "dd",
    "figure",
    "figcaption",
    "table",
    "caption",
    "thead",
    "tbody",
    "tfoot",
    "tr",
    "td",
    "th",
}
SKIP = {
    "script",
    "style",
    "iframe",
    "object",
    "embed",
    "audio",
    "video",
    "form",
    "template",
    "noscript",
}


def content(body):
    remaining_chars, remaining_nodes = PREVIEW_TEXT, PREVIEW_NODES
    has_text = False

    def collect(parent):
        nonlocal remaining_chars, remaining_nodes, has_text
        result = []
        for child in parent.childNodes:
            if not remaining_chars or not remaining_nodes:
                break
            remaining_nodes -= 1
            if child.nodeType in (Node.TEXT_NODE, Node.CDATA_SECTION_NODE):
                value = child.data[:remaining_chars]
                remaining_chars -= len(value)
                has_text |= bool(value.strip())
                result.append(value)
            elif child.nodeType == Node.ELEMENT_NODE and child.namespaceURI in (XHTML, None):
                tag = child.localName.lower()
                if tag in SKIP:
                    continue
                if tag == "img":
                    alt = child.getAttribute("alt").strip()[: min(remaining_chars, 200)]
                    if alt:
                        has_text = True
                        remaining_chars -= len(alt)
                        result.append(["em", [alt]])
                    continue
                nested = collect(child)
                if tag in TAGS:
                    result.append([tag, nested])
                else:
                    result.extend(nested)
        return result

    sample = collect(body)
    return sample if has_text else [], not remaining_chars or not remaining_nodes


def chapter_title(document):
    elements = nodes(document)
    for tags in ({"h1", "h2", "h3"}, {"title"}):
        for node in elements:
            if node.localName not in tags:
                continue
            title = " ".join(
                child.data for child in node.childNodes if child.nodeType == Node.TEXT_NODE
            ).strip()
            if title:
                return " ".join(title.split())[:160]
    return ""


def read_preview(book):
    spine = children(book.package, OPF, "spine")
    if not spine:
        raise EpubError("Kitabın okuma sırası bulunamadı.")
    manifest = {item.getAttribute("id"): item for item in children(book.manifest, OPF, "item")}
    readable = []
    for ref in children(spine[0], OPF, "itemref"):
        item = manifest.get(ref.getAttribute("idref"))
        if (
            ref.getAttribute("linear") != "no"
            and item
            and item.getAttribute("media-type") in TEXT_MEDIA
        ):
            readable.append(item)

    budget, skipped = PREVIEW_BYTES, 0
    chapters = []
    limited = len(readable) > PREVIEW_CHAPTERS
    for index, item in enumerate(readable[:PREVIEW_CHAPTERS], 1):
        document = None
        try:
            path = item_path(book, item)
            raw = book.read(path, MAX_XML)
            if len(raw) > budget:
                limited = True
                break
            budget -= len(raw)
            document = xml_document(book, raw)
            body = next((node for node in nodes(document) if node.localName == "body"), None)
            if body is None:
                skipped += 1
                continue
            sample, clipped = content(body)
            if sample:
                chapters.append(
                    {
                        "number": index,
                        "title": chapter_title(document),
                        "content": sample,
                        "clipped": clipped,
                    }
                )
            else:
                skipped += 1
        except PARSE_ERRORS:
            skipped += 1
        finally:
            if document is not None:
                document.unlink()
    return {"chapters": chapters, "limited": limited, "skipped": skipped}
