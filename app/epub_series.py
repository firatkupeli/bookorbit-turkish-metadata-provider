"""Preserve collections; edit the first explicitly typed series only."""

from app.epub import OPF, children, text


def primary_series(book):
    metas = children(book.metadata, OPF, "meta")
    for node in metas:
        if node.getAttribute("property") != "belongs-to-collection":
            continue
        ref = "#" + node.getAttribute("id")
        if any(
            m.getAttribute("refines") == ref
            and m.getAttribute("property") == "collection-type"
            and text(m) == "series"
            for m in metas
        ):
            return node
    return None


def read_series(book):
    metas = children(book.metadata, OPF, "meta")
    node = primary_series(book)
    if node is not None:
        ref = "#" + node.getAttribute("id")
        index = next(
            (
                text(m)
                for m in metas
                if m.getAttribute("refines") == ref
                and m.getAttribute("property") == "group-position"
            ),
            "",
        )
        return {"series_name": text(node), "series_index": index}
    values = {m.getAttribute("name"): m.getAttribute("content") for m in metas}
    return {
        "series_name": values.get("calibre:series", ""),
        "series_index": values.get("calibre:series_index", ""),
    }


def write_series(book, name, index):
    node = primary_series(book)
    if node is not None and not name:
        book.remove(node)
    elif node is not None:
        for child in list(node.childNodes):
            node.removeChild(child)
        node.appendChild(book.document.createTextNode(name))
        ref = "#" + node.getAttribute("id")
        for meta in list(children(book.metadata, OPF, "meta")):
            if (
                meta.getAttribute("refines") == ref
                and meta.getAttribute("property") == "group-position"
            ):
                book.remove(meta)
        if index:
            meta = book.element(OPF, "meta", index)
            meta.setAttribute("property", "group-position")
            meta.setAttribute("refines", ref)
            book.metadata.appendChild(meta)
    for meta in list(children(book.metadata, OPF, "meta")):
        if meta.getAttribute("name") in ("calibre:series", "calibre:series_index"):
            book.remove(meta)
    if not name:
        return
    if book.version.startswith("3.") and node is None:
        identifier = book.unique_id("kunye-series")
        meta = book.element(OPF, "meta", name)
        meta.setAttribute("property", "belongs-to-collection")
        meta.setAttribute("id", identifier)
        book.metadata.appendChild(meta)
        for prop, value in (("collection-type", "series"), ("group-position", index)):
            if value:
                meta = book.element(OPF, "meta", value)
                meta.setAttribute("property", prop)
                meta.setAttribute("refines", "#" + identifier)
                book.metadata.appendChild(meta)
    # Calibre/Kobo compatibility, including EPUB 2.
    for prop, value in (("calibre:series", name), ("calibre:series_index", index)):
        if value:
            meta = book.element(OPF, "meta", "")
            meta.setAttribute("name", prop)
            meta.setAttribute("content", value)
            book.metadata.appendChild(meta)
