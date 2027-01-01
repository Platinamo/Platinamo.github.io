#!/usr/bin/env python3
"""Validate the public catalog and deterministically render its no-JS list."""
import argparse
import hashlib
import html
import json
import pathlib
import re
from urllib.parse import urlsplit

ROOT = pathlib.Path(__file__).resolve().parents[1]
CATALOG = "catalog-v3.json"
SOURCES = "product-art-sources.json"
PAGE = "catalog.html"
FIELDS = {"id","name","group","method","method_bn","tagline","tagline_bn","status","aliases","image"}
SOURCE_FIELDS = {"product","publisher","listing","source","asset","size","width","height","sha256"}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
ART = re.compile(r"assets/product-art/[a-z0-9]+(?:-[a-z0-9]+)*\.webp\Z")
LIST = re.compile(r'(<noscript><div class="panel"><h3>Games and digital services</h3><ul>).*?(</ul>)', re.S)

def parse(data):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError(f"duplicate JSON key: {key}")
            out[key] = value
        return out
    return json.loads(data, object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(f"invalid JSON constant {x}")))

def plain(value, limit=160):
    return isinstance(value, str) and value == value.strip() and 0 < len(value) <= limit and not re.search(r"[<>\x00-\x1f\x7f]", value)

def https(value):
    if not plain(value, 2000):
        return False
    try:
        u = urlsplit(value)
        return u.scheme == 'https' and bool(u.hostname) and not u.username and not u.password and not u.fragment and u.port in (443,None)
    except ValueError:
        return False

def webp_dimensions(data):
    # Parse the bounded RIFF/WebP container without loading untrusted native code.
    if len(data)<20 or data[:4]!=b"RIFF" or data[8:12]!=b"WEBP" or int.from_bytes(data[4:8],"little")!=len(data)-8:
        raise ValueError("invalid WebP container")
    chunk=data[12:16]; size=int.from_bytes(data[16:20],"little")
    if 20+size>len(data):
        raise ValueError("truncated WebP")
    if chunk==b"VP8 " and size>=10 and data[23:26]==b"\x9d\x01\x2a":
        return int.from_bytes(data[26:28],"little")&0x3fff,int.from_bytes(data[28:30],"little")&0x3fff
    if chunk==b"VP8L" and size>=5 and data[20]==0x2f:
        bits=int.from_bytes(data[21:25],"little")
        return (bits&0x3fff)+1,((bits>>14)&0x3fff)+1
    if chunk==b"VP8X" and size>=10:
        return int.from_bytes(data[24:27],"little")+1,int.from_bytes(data[27:30],"little")+1
    raise ValueError("invalid WebP image header")

def validate(rows, sources, read):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 200 or not isinstance(sources, dict):
        raise ValueError("catalog must be 1–200 entries with artwork provenance")
    ids, names, paths, hashes = set(), set(), set(), set()
    for row in rows:
        if not isinstance(row, dict) or row.keys() != FIELDS:
            raise ValueError("catalog record has missing or unexpected fields")
        if any(not plain(row[k]) for k in FIELDS-{"aliases"}):
            raise ValueError("catalog values must be bounded plain strings")
        slug = row["id"]
        if not SLUG.fullmatch(slug) or slug in ids or row["name"].casefold() in names:
            raise ValueError(f"duplicate or invalid product identity: {slug}")
        ids.add(slug); names.add(row["name"].casefold())
        if row["group"] not in {"games","subscriptions"} or row["status"] not in {"available","new","enquiry"}:
            raise ValueError(f"invalid group/status: {slug}")
        aliases = row["aliases"]
        if not isinstance(aliases,list) or not 1<=len(aliases)<=12 or any(not plain(a,60) for a in aliases) or len(set(a.casefold() for a in aliases)) != len(aliases):
            raise ValueError(f"invalid aliases: {slug}")
        if not any(any("\u0980"<=ch<="\u09ff" for ch in a) for a in aliases):
            raise ValueError(f"missing Bangla search alias: {slug}")
        path = row["image"]
        if not ART.fullmatch(path) or path in paths:
            raise ValueError(f"invalid/duplicate artwork path: {slug}")
        paths.add(path)
        src = sources.get(slug)
        if not isinstance(src,dict) or src.keys()!=SOURCE_FIELDS or src["asset"]!=path:
            raise ValueError(f"missing or invalid artwork provenance: {slug}")
        if not plain(src["product"],200) or not plain(src["publisher"],200) or not https(src["listing"]) or not https(src["source"]):
            raise ValueError(f"invalid artwork references: {slug}")
        if any(type(src[k]) is not int or not 1<=src[k]<=4096 for k in ("width","height")) or type(src["size"]) is not int:
            raise ValueError(f"invalid artwork dimensions/size: {slug}")
        data = read(path)
        if not data or not 12<=len(data)<200_000 or data[:4]!=b"RIFF" or data[8:12]!=b"WEBP":
            raise ValueError(f"missing, oversized or invalid WebP artwork: {slug}")
        digest=hashlib.sha256(data).hexdigest()
        if src["sha256"]!=digest or src["size"]!=len(data) or digest in hashes or webp_dimensions(data)!=(src["width"],src["height"]):
            raise ValueError(f"artwork checksum/size mismatch or duplicate: {slug}")
        hashes.add(digest)
    if set(sources)!=ids:
        raise ValueError("artwork provenance IDs must match catalog exactly")
    return rows

def render_page(page, rows):
    if len(LIST.findall(page)) != 1:
        raise ValueError("expected exactly one catalog fallback list")
    return LIST.sub(lambda m:m[1]+''.join('<li>'+html.escape(r['name'])+'</li>' for r in rows)+m[2],page)

def read_local(root, path):
    p = root/path
    if p.is_symlink() or not p.is_file():
        raise ValueError(f"missing or symlinked file: {path}")
    return p.read_bytes()

def load(root=ROOT):
    read=lambda p:read_local(root,p)
    return validate(parse(read(CATALOG)),parse(read(SOURCES)),read)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true",help="regenerate only the derived no-JS list (default: read-only check)")
    a=parser.parse_args()
    rows=load()
    old=(ROOT/PAGE).read_text()
    out=render_page(old,rows)
    if a.write:
        if old!=out:
            (ROOT/PAGE).write_text(out)
    elif old!=out:
        parser.error("stale catalog fallback; developer: python tools/catalog_data.py --write")
    print(f"OK {len(rows)} catalog products with verified local artwork")
if __name__=="__main__":
    main()
