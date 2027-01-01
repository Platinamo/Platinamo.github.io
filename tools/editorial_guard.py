#!/usr/bin/env python3
"""Check an editorial PR using trusted base code; never execute candidate code."""
import argparse
import collections
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import generate_feed as g
import blog_sources as bs
import catalog_guard as cg
from catalog_data import CATALOG, SOURCES, ART as CATALOG_ART

ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = bs.LEGACY
HERO = re.compile(r"(?:assets/games|image)/[A-Za-z0-9_-]+\.(?:jpg|png|webp)\Z")
ART = re.compile(r"(?:assets/blog|assets/games|image)/[A-Za-z0-9_-]+\.(?:jpg|png|webp)\Z")
GENERATED = re.compile(r"(?:feed\.xml|sitemap\.xml|journal-index\.json|updates\.html|(?:updates|posts)/[a-z0-9]+(?:-[a-z0-9]+)*\.html)\Z")
EDITORIAL_PREFIXES = ("editorial/", "feature/blog-", "content/")


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def blob(ref, path, limit=8_000_000):
    info = git("ls-tree", "-z", ref, "--", path)
    if not info:
        return None
    entries = info.rstrip(b"\0").split(b"\0")
    if len(entries) != 1:
        raise ValueError(f"invalid tree entry: {path}")
    meta, name = entries[0].split(b"\t", 1)
    mode, kind, oid = meta.decode().split(" ")
    if name.decode() != path or mode != "100644" or kind != "blob":
        raise ValueError(f"not a regular file: {path}")
    if int(git("cat-file", "-s", oid)) > limit:
        raise ValueError(f"oversized file: {path}")
    return git("cat-file", "blob", oid)


def changed_paths(base, head):
    return [p.decode() for p in git("diff", "--name-only", "-z", "--no-renames", base, head).split(b"\0") if p]


def source_paths(ref):
    return [p.decode() for p in git("ls-tree", "-r", "--name-only", "-z", ref, "--", "posts").split(b"\0") if p.endswith(b".json")]


def source_key(url):
    u = urlsplit(url)
    q = [(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True)
         if not k.lower().startswith("utm_") and k.lower() not in {"fbclid", "igshid"}]
    host = (u.hostname or "").lower()
    if host in {"www.facebook.com", "m.facebook.com"}:
        host = "facebook.com"
    return urlunsplit(("https", host, u.path.rstrip("/"), urlencode(sorted(q)), ""))


def check_raster(path, data):
    suffix = pathlib.Path(path).suffix
    if not data or len(data) > 2_000_000 or not (
        (suffix == ".jpg" and data.startswith(b"\xff\xd8\xff")) or
        (suffix == ".png" and data.startswith(b"\x89PNG\r\n\x1a\n")) or
        (suffix == ".webp" and data[:4] == b"RIFF" and data[8:12] == b"WEBP")
    ):
        raise ValueError(f"invalid or oversized raster: {path}")


def verify(base, head, branch, output, now=None):
    now = now or datetime.now(timezone.utc)
    changed = changed_paths(base, head)
    editorial = branch.startswith(EDITORIAL_PREFIXES) or any(p.startswith("posts/") and p.endswith(".json") for p in changed)
    catalog_change = branch.startswith("catalog/") or any(p in {CATALOG, SOURCES} or CATALOG_ART.fullmatch(p) for p in changed)
    if catalog_change:
        if editorial:
            return ["catalog and blog changes must use separate PRs"]
        return cg.verify(base, head, changed, blob)
    if not editorial:
        print("Not an editorial PR; regular developer review applies.")
        return []
    errors = []
    for p in changed:
        if not bs.source_path(p) and not ART.fullmatch(p) and not GENERATED.fullmatch(p):
            errors.append(f"forbidden editorial change: {p}")
    candidate_paths = source_paths(head)
    previous_paths = source_paths(base)
    try:
        rows, locations = bs.read_sources(candidate_paths, lambda p: blob(head, p))
        old_rows, old_locations = bs.read_sources(previous_paths, lambda p: blob(base, p))
        if old_locations and not locations:
            raise ValueError("cannot revert serialized volumes to legacy manifest")
        for path, ids in old_locations.items():
            if locations.get(path, [])[:len(ids)] != ids:
                errors.append(f"{path}: existing article slots are append-only")
    except (ValueError, UnicodeError, TypeError) as e:
        return errors + [f"invalid journal sources: {e}"]
    old = {x["content_id"]: x for x in old_rows}
    if any(not isinstance(x.get("content_id"), str) for x in rows):
        return errors + ["each content_id must be a string"]
    current = {x["content_id"]: x for x in rows}
    if len(current) != len(rows):
        errors.append("duplicate content IDs")
    for slug, prev in old.items():
        if prev.get("status") == "published" and current.get(slug) != prev:
            errors.append(f"{slug}: existing published content is locked; separate developer correction required")
        if slug not in current:
            errors.append(f"{slug}: existing entry removed")
    source_seen = {}
    hashes = {}
    needed_art = set()
    for row in rows:
        slug = row.get("content_id")
        status = row.get("status")
        unchanged = old.get(slug) == row
        if not unchanged and not g.complete_post_fields(row):
            errors.append(f"{slug}: must use every canonical template field, no extras")
        if status == "held":
            if isinstance(slug, str) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) and blob(head, f"posts/{slug}.html") is not None:
                errors.append(f"{slug}: held article has public HTML")
            continue
        if status != "published":
            errors.append(f"{slug}: status must be held or published")
            continue
        try:
            if g.parse_dt(row["publish_at"]) > now:
                errors.append(f"{slug}: future publish_at must be held")
        except (KeyError, TypeError, ValueError):
            errors.append(f"{slug}: invalid publish_at")
        if row.get("category") not in g.CATEGORIES:
            errors.append(f"{slug}: invalid category {row.get('category')}")
        art = row.get("image_path")
        if not isinstance(art, str) or not HERO.fullmatch(art):
            errors.append(f"{slug}: invalid approved hero path {art}")
        else:
            needed_art.add(art)
        digest = row.get("image_sha256")
        if isinstance(digest, str) and digest:
            if digest in hashes:
                errors.append(f"{slug}: duplicate artwork hash with {hashes[digest]}")
            hashes[digest] = slug
        refs = row.get("references", [])
        refs = refs if isinstance(refs, list) else []
        sources = [r for r in refs if isinstance(r, dict) and isinstance(r.get("label"), str)
                   and r["label"].lower().startswith("original platinamo ") and isinstance(r.get("url"), str)]
        if not unchanged and not sources:
            errors.append(f"{slug}: original Platinamo public-post reference required")
        if not unchanged and row.get("category") in {"Game news", "Game guides", "Gameplay & mechanics", "Banners & events", "Character profiles", "Lore & stories", "World & regions", "Product updates"} and len(refs) <= len(sources):
            errors.append(f"{slug}: game/detail claims require a separate official reference")
        for ref in sources:
            try:
                key = source_key(g.reference_url(ref["url"]))
                if key in source_seen:
                    errors.append(f"{slug}: duplicate source URL with {source_seen[key]}")
                source_seen[key] = slug
            except ValueError as e:
                errors.append(f"{slug}: invalid source URL ({e})")
        for section in row.get("sections", []) if isinstance(row.get("sections"), list) else []:
            if isinstance(section, dict) and isinstance(section.get("illustration"), dict):
                p = section["illustration"].get("image_path")
                if isinstance(p, str) and ART.fullmatch(p):
                    needed_art.add(p)
                else:
                    errors.append(f"{slug}: new editorial illustration path must use approved assets/blog, assets/games or image")
    # Only add small, referenced raster assets. Existing artwork is immutable here.
    for p in changed:
        if ART.fullmatch(p):
            try:
                if blob(base, p) is not None:
                    errors.append(f"existing artwork cannot be modified in editorial PR: {p}")
                if p not in needed_art:
                    errors.append(f"unreferenced or unpublished artwork: {p}")
                data = blob(head, p, 2_000_000)
                check_raster(p, data)
            except ValueError as e:
                errors.append(str(e))
    # Use a copy of the checked-out trusted base only; never check out candidate code.
    with tempfile.TemporaryDirectory(prefix="journal-editorial-") as tmp:
        work = pathlib.Path(tmp)/"site"
        shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(".git", "__pycache__", "blog-review-screenshots"))
        for p in (work/"posts").rglob("*.json"):
            p.unlink()
        for p in candidate_paths:
            target = work/p
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(blob(head, p))
        for p in needed_art:
            try:
                data = blob(head, p, 2_000_000)
                check_raster(p, data)
                target = work/p
                if target.is_symlink():
                    raise ValueError(f"symlink rejected: {p}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            except ValueError as e:
                errors.append(str(e))
        original = g.ROOT
        g.ROOT = work
        try:
            # Collect per-entry category, hash/asset, and other validator issues without stopping at first row.
            for row in rows:
                try:
                    g.validate([row], now)
                except (ValueError, TypeError, KeyError, AttributeError, OSError) as e:
                    errors.append(f"{row.get('content_id')}: {e}")
            if errors:
                return list(dict.fromkeys(errors))
            live = g.validate(rows, now)
            feed, sitemap = g.render(live)
            expected = {"feed.xml": feed, "sitemap.xml": sitemap, "updates.html": g.render_updates(live)}
            if locations:
                expected["journal-index.json"] = bs.archive_manifest(locations)
            expected.update({f"updates/{game}.html": g.render_updates(entries, game, live) for game, entries in g.game_archives(live).items()})
            expected.update({row["url"].removeprefix(g.BASE): g.render_post(row, when) for when, row, _ in live})
            for p in changed:
                if GENERATED.fullmatch(p) and p not in expected:
                    errors.append(f"unexpected manually authored or held HTML/output: {p}")
            for p, content in expected.items():
                data = content.encode()
                target = output/p
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                if blob(head, p) != data:
                    errors.append(f"stale/missing generated output: {p} (developer: use trusted preview artifact)")
        except (ValueError, TypeError, KeyError, AttributeError, OSError) as e:
            errors.append(str(e))
        finally:
            g.ROOT = original
    return list(dict.fromkeys(errors))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--branch", required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    if any(not re.fullmatch(r"[0-9a-f]{40}", x) for x in (args.base, args.head)):
        parser.error("full commit SHAs required")
    if git("rev-parse", "HEAD").decode().strip() != args.base:
        parser.error("trusted base must be checked out")
    try:
        errors = verify(args.base, args.head, args.branch, args.output)
    except (ValueError, subprocess.CalledProcessError, UnicodeError, TypeError) as e:
        errors = [str(e)]
    for error in errors:
        print("REJECT:", error)
    if errors:
        return 1
    print("Editorial guard passed. Human source, artwork and approval review remains required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
