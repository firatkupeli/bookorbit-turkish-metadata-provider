"""Review and apply conservative text changes to Turkish EPUB prose."""

import re
from dataclasses import dataclass
from xml.parsers.expat import ExpatError, ParserCreate

from app.epub import MAX_BOOK_MIB, MAX_XML, OPF, EpubError, children
from app.epub_structure import XHTML, item_path, manifest_items, rewrite_book_members

MAX_FINDINGS = 120
SCAN_BYTES = 24 * 1024 * 1024
MAX_PARAGRAPH = 1600
PROSE_CONTAINERS = {"article", "body", "div", "main", "section"}
OPEN_TAG = re.compile(rb"""<(?:[^'">]|"[^"]*"|'[^']*')*>""")
LINE_BREAK = re.compile(r"<br\s*/>")
PROTECTED = re.compile(
    r"poem|poetry|verse|stanza|şiir|siir|mısra|dize|letter|mektup|epistle|"
    r"quote|quotation|alıntı|alinti|epigraph|epigraf|dedication|"
    r"footnote|endnote|noteref|pagebreak|pagenum|toc|preformat|monospace"
)
LETTER = r"[^\W\d_]"
EXTRA_SPACE = re.compile(rf'(?<={LETTER}) {{2,}}(?=["“‘]?{LETTER})')
PUNCTUATION_SPACE = re.compile(rf"""(?<={LETTER}) +([.,;:!?])(?=[\s"”’»)]|$)""")
DOUBLE_QUOTE = re.compile(r'(?<![\w"])"([^\s"][^"\r\n]*?[^\s"]|[^\s"])"(?=$|[\s.,;:!?)])')
SPLIT_WORD = re.compile(rf"{LETTER}[-\u00ad][ \t]*\r?\n[ \t]*{LETTER}")
PAGE_NUMBER = re.compile(r"[-–—]?\s*[0-9]{1,4}\s*[-–—]?")
LITERAL_TEXT = re.compile(r"://|www\.|@|[\t\r\n]|[‐‑−]|\u00a0", re.I)


@dataclass(frozen=True)
class Finding:
    path: str
    paragraph: int
    before: str
    after: str | None
    rules: tuple[str, ...]
    start: int
    end: int


def prose_paragraphs(raw):
    """Locate plain XHTML paragraphs while leaving all tags and offsets intact."""
    raw.decode("utf-8")
    parser = ParserCreate("UTF-8", namespace_separator=" ")
    stack = []
    paragraphs = []
    number = 0

    def reject_doctype(_name, _system, _public, internal):
        if internal:
            raise EpubError("İç DTD tanımı olan bölüm tipografi taramasına alınamadı.")

    def check_encoding(_version, encoding, _standalone):
        if encoding and encoding.lower() not in ("utf-8", "utf8"):
            raise EpubError("UTF-8 dışında kodlanan bölüm tipografi taramasına alınamadı.")

    def start_element(name, attributes):
        nonlocal number
        parent, prose, _ = stack[-1] if stack else ("", False, None)
        namespace, _, tag = name.rpartition(" ")
        root = not stack and name == f"{XHTML} html"
        inherited = root or (prose and (parent != f"{XHTML} html" or tag == "body"))
        hints = " ".join(
            value
            for key, value in attributes.items()
            if key.rsplit(" ", 1)[-1] in {"class", "id", "role", "type", "style"}
        ).lower()
        protected = (
            PROTECTED.search(hints)
            or "white-space" in hints
            or any(
                key.endswith(" space") and value == "preserve" for key, value in attributes.items()
            )
        )
        allowed = inherited and namespace == XHTML and not protected
        paragraph = None
        if tag == "p" and namespace == XHTML:
            number += 1
            if allowed:
                start = parser.CurrentByteIndex
                opening = OPEN_TAG.match(raw, start)
                if opening and not opening[0].endswith(b"/>"):
                    paragraph = (number, start, opening.end(), opening[0] == b"<p>")
        stack.append((name, allowed and (root or tag in PROSE_CONTAINERS), paragraph))

    def end_element(_name):
        _, _, paragraph = stack.pop()
        if paragraph is None:
            return
        index, start, text_start, bare = paragraph
        text_end = parser.CurrentByteIndex
        if text_end - text_start > MAX_PARAGRAPH * 4:
            return
        text = raw[text_start:text_end].decode("utf-8")
        if "&" in text or len(text) > MAX_PARAGRAPH:
            return
        paragraphs.append((index, start, text_start, text_end, bare, text))

    parser.XmlDeclHandler = check_encoding
    parser.StartDoctypeDeclHandler = reject_doctype
    parser.StartElementHandler = start_element
    parser.EndElementHandler = end_element
    parser.Parse(raw, True)
    return paragraphs


def paragraph_changes(path, raw):
    previous_empty = None
    for index, start, text_start, text_end, bare, text in prose_paragraphs(raw):
        duplicate = previous_empty is not None and not raw[previous_empty:start].strip()
        previous_empty = None
        lines = LINE_BREAK.sub("\n", text)
        if "<" in lines:
            continue
        if SPLIT_WORD.search(lines):
            yield Finding(path, index, lines, None, ("split_word",), text_start, text_end)
            continue
        if "<" in text:
            continue
        if not text.strip():
            if not bare or text.strip(" \t\r\n"):
                continue
            end = text_end + len(b"</p>")
            # Keep the first empty paragraph as a possible scene separator.
            if duplicate and raw[text_end:end] == b"</p>":
                yield Finding(path, index, text, "", ("empty_paragraph",), start, end)
            if raw[text_end:end] == b"</p>":
                previous_empty = end
            continue
        if PAGE_NUMBER.fullmatch(text.strip()):
            yield Finding(path, index, text, None, ("page_number",), text_start, text_end)
            continue
        if LITERAL_TEXT.search(text):
            continue
        result, rules = text, []
        for rule, pattern, replacement in (
            ("spaces", EXTRA_SPACE, " "),
            ("punctuation", PUNCTUATION_SPACE, r"\1"),
        ):
            result, count = pattern.subn(replacement, result)
            if count:
                rules.append(rule)
        # A single delimited quotation is unambiguous enough to suggest.
        if result.count('"') == 2 and (match := DOUBLE_QUOTE.search(result)):
            if any(character.isalpha() for character in match[1]):
                result = result[: match.start()] + f"“{match[1]}”" + result[match.end() :]
                rules.append("quotes")
        if rules:
            yield Finding(path, index, text, result, tuple(rules), text_start, text_end)


def scan_typography(book):
    manifest = {item.getAttribute("id"): item for item in manifest_items(book)}
    spines = children(book.package, OPF, "spine")
    findings, scanned = [], set()
    skipped, checked, limited, budget = 0, 0, False, SCAN_BYTES
    for reference in children(spines[0], OPF, "itemref") if spines else ():
        item = manifest.get(reference.getAttribute("idref"))
        if item is None or item.getAttribute("media-type") != "application/xhtml+xml":
            continue
        if (
            reference.getAttribute("linear") == "no"
            or "nav" in item.getAttribute("properties").split()
        ):
            continue
        try:
            path = item_path(book, item)
            if path in scanned:
                continue
            scanned.add(path)
            size = book.entries[path].file_size
            if size > MAX_XML:
                skipped += 1
                continue
            if size > budget:
                limited = True
                break
            budget -= size
            raw = book.read(path, MAX_XML)
            for finding in paragraph_changes(path, raw):
                if len(findings) == MAX_FINDINGS:
                    return findings, {"checked": checked, "skipped": skipped, "limited": True}
                findings.append(finding)
            checked += 1
        except (KeyError, EpubError, ExpatError, UnicodeError):
            skipped += 1
    return findings, {"checked": checked, "skipped": skipped, "limited": limited}


def typography_report(findings, stats, revision):
    return {
        **stats,
        "revision": revision,
        "findings": [
            {
                "id": index,
                "path": finding.path,
                "paragraph": finding.paragraph,
                "before": finding.before,
                "after": finding.after,
                "rules": finding.rules,
            }
            for index, finding in enumerate(findings, 1)
        ],
    }


def apply_typography(book, findings, selected):
    changes = {}
    if len(set(selected)) != len(selected):
        raise EpubError("Her tipografi önerisini yalnız bir kez seç.")
    for index in selected:
        if not 1 <= index <= len(findings) or findings[index - 1].after is None:
            raise EpubError("Uygulanamayan bir öneri seçildi. Kitabı yeniden tara.")
        finding = findings[index - 1]
        changes.setdefault(finding.path, []).append(finding)
    replacements = {}
    for path, edits in changes.items():
        raw = book.read(path, MAX_XML)
        pieces, position = [], 0
        for edit in sorted(edits, key=lambda finding: finding.start):
            pieces.extend((raw[position : edit.start], edit.after.encode("utf-8")))
            position = edit.end
        replacements[path] = b"".join([*pieces, raw[position:]])
        if len(replacements[path]) > MAX_XML:
            raise EpubError("Düzenlenen bölüm boyut sınırını aşıyor.")
    return rewrite_book_members(
        book, replacements, f"Düzenlenen EPUB {MAX_BOOK_MIB} MiB sınırını aşıyor."
    )
