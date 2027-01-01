"""Trusted base check of a catalog-only PR; candidate files are read as data."""
from catalog_data import ART, CATALOG, SOURCES, PAGE, parse, validate, render_page

def verify(base, head, paths, blob):
    allowed={CATALOG,SOURCES,PAGE}
    errors=[f"forbidden catalog change: {p}" for p in paths if p not in allowed and not ART.fullmatch(p)]
    if errors:
        return errors
    try:
        old=parse(blob(base,CATALOG))
        rows=validate(parse(blob(head,CATALOG)),parse(blob(head,SOURCES)),lambda p:blob(head,p,200_000))
        # Existing product identities, ordering, groups and art remain stable because
        # published related-product links and archive pages refer to them.
        stable=lambda x:tuple(x[k] for k in ("id","name","group","image"))
        if [stable(r) for r in rows[:len(old)]] != [stable(r) for r in old]:
            raise ValueError("existing product identity/order/group/image must remain unchanged; use developer correction")
        old_sources=parse(blob(base,SOURCES))
        new_sources=parse(blob(head,SOURCES))
        if any(new_sources.get(k)!=v for k,v in old_sources.items()):
            raise ValueError("existing artwork provenance cannot be overwritten")
        new_art={x["image"] for x in rows[len(old):]}
        for p in paths:
            if ART.fullmatch(p) and (p not in new_art or blob(base,p) is not None):
                raise ValueError(f"unreferenced or existing artwork change: {p}")
        expected=render_page(blob(base,PAGE).decode(),rows).encode()
        if blob(head,PAGE)!=expected:
            raise ValueError("catalog.html may only contain the exact generated fallback; developer: python tools/catalog_data.py --write")
    except (ValueError,TypeError,KeyError,UnicodeError) as e:
        return [str(e)]
    return []
