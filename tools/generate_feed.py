#!/usr/bin/env python3
"""Generate feed.xml + sitemap.xml from posts/manifest.json.
Validates: schema, unique content_id + image hash, real SHA-256 of the
approved local image bytes, canonical platinamo.com URLs, RFC-822 dates.
Held/future items (publish_at after --now) are excluded from feed+sitemap.
Usage: python3 tools/generate_feed.py [--now 2026-12-29T00:00:00Z] [--check]
"""
import argparse, hashlib, html, json, mimetypes, pathlib, re, sys
from datetime import datetime, timezone
from email.utils import format_datetime
from xml.sax.saxutils import escape
from urllib.parse import urlencode

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = "https://platinamo.com/"

def parse_dt(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)

def validate(items, now):
    if not isinstance(items, list) or not items:
        raise ValueError("manifest must be a non-empty list")
    seen_id, seen_hash, seen_url, live = set(), set(), set(), []
    for it in items:
        for k in ("content_id", "title", "description", "publish_at", "url"):
            if not isinstance(it.get(k), str) or not it[k] or len(it[k]) > 300:
                raise ValueError(f"bad {k}: {it.get('content_id')}")
        if not re.fullmatch(r"[a-z0-9-]+", it["content_id"]):
            raise ValueError("bad content_id")
        if it["content_id"] in seen_id:
            raise ValueError(f"duplicate content_id {it['content_id']}")
        seen_id.add(it["content_id"])
        if not re.fullmatch(r"https://platinamo\.com/posts/[a-z0-9-]+\.html", it["url"]):
            raise ValueError(f"non-canonical url {it['url']}")
        if it['url'] in seen_url:
            raise ValueError(f"duplicate canonical URL {it['url']}")
        seen_url.add(it['url'])
        when = parse_dt(it["publish_at"])
        if it.get("status") == "held" or when > now:
            continue  # held/future: excluded, image not required yet
        p = it.get("image_path", "")
        if not re.fullmatch(r"(assets/games|image)/[A-Za-z0-9_-]+\.(jpg|png|webp)", p or ""):
            raise ValueError(f"unsafe image_path {p}")
        f = ROOT / p
        if not f.is_file():
            raise ValueError(f"missing approved image {p}")
        digest = hashlib.sha256(f.read_bytes()).hexdigest()
        if digest != it.get("image_sha256"):
            raise ValueError(f"image hash mismatch {p}: {digest}")
        if digest in seen_hash:
            raise ValueError(f"duplicate image hash {p}")
        seen_hash.add(digest)
        live.append((when, it, f))
    live.sort(key=lambda x: x[0], reverse=True)
    return live

def render(live):
    items = []
    for when, it, f in live:
        img_url = BASE + it["image_path"]
        mime = mimetypes.guess_type(f.name)[0] or "image/jpeg"
        items.append(
            "<item>"
            f"<title>{escape(it['title'])}</title>"
            f"<link>{escape(it['url'])}</link>"
            f"<guid isPermaLink=\"false\">urn:platinamo:post:{escape(it['content_id'])}</guid>"
            f"<description>{escape(it['description'])}</description>"
            f"<pubDate>{format_datetime(when)}</pubDate>"
            f"<enclosure url=\"{escape(img_url)}\" length=\"{f.stat().st_size}\" type=\"{mime}\"/>"
            f"<media:content url=\"{escape(img_url)}\" medium=\"image\" type=\"{mime}\"/>"
            "</item>")
    feed = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"><channel>'
            "<title>Platinamo</title><link>https://platinamo.com/</link>"
            "<description>Platinamo updates — your trusted virtual companion</description>"
            + "".join(items) + "</channel></rss>\n")
    urls = [BASE, BASE+"catalog.html", BASE+"updates.html"] + [it["url"] for _, it, _ in live]
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + "".join(f"<url><loc>{escape(u)}</loc></url>" for u in urls)
               + "</urlset>\n")
    return feed, sitemap

def render_updates(live):
    cards = []
    for when, it, f in live:
        title = html.escape(it["title"]); desc = html.escape(it["description"])
        url = html.escape(it["url"], quote=True); img = html.escape(BASE + it["image_path"], quote=True)
        day = when.strftime("%d %b %Y")
        cards.append(f'<article class="update-card"><a href="{url}"><img src="{img}" width="900" height="900" loading="lazy" alt="{title}"></a><p class="fine">{day}</p><h2><a href="{url}">{title}</a></h2><p>{desc}</p></article>')
    template = (ROOT / "tools/updates-template.html").read_text()
    if template.count("<!-- LIVE_POSTS -->") != 1:
        raise ValueError("invalid updates template")
    return template.replace("<!-- LIVE_POSTS -->", "\n".join(cards))
    
def render_post(it, when=None):
    template = (ROOT / "tools/post-template.html").read_text()
    title = html.escape(it["title"], quote=True)
    description = html.escape(it["description"], quote=True)
    url = html.escape(it["url"], quote=True)
    image_url = html.escape(BASE + it["image_path"], quote=True)
    artwork = f'<figure class="post-figure"><img src="{image_url}" alt="{title}" fetchpriority="high"></figure>'
    date = f'<time datetime="{when.isoformat()}">{when.strftime("%d %b %Y")}</time>' if when else ""
    wa = html.escape("https://wa.me/8801331222317?" + urlencode({"text": "Hi Platinamo, I am interested in " + it["title"] + ". Please confirm availability and details."}), quote=True)
    values = {"TITLE": title, "DESCRIPTION": description, "URL": url, "IMAGE_URL": image_url, "DATE": date, "ART": artwork, "WA": wa}
    return re.sub(r"@@([A-Z_]+)@@", lambda m: values[m.group(1)], template)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--now", default=None, help="ISO time; default: current UTC")
    ap.add_argument("--check", action="store_true", help="fail if outputs differ")
    a = ap.parse_args()
    now = parse_dt(a.now) if a.now else datetime.now(timezone.utc)
    items = json.loads((ROOT / "posts/manifest.json").read_text())
    live = validate(items, now)
    feed, sitemap = render(live)
    updates = render_updates(live)
    outputs = [("feed.xml", feed), ("sitemap.xml", sitemap), ("updates.html", updates)]
    for when, it, _ in live:
        outputs.append((it["url"].removeprefix(BASE), render_post(it, when)))
    if a.check:
        for name, want in outputs:
            if (ROOT / name).read_text() != want:
                print(f"STALE {name}: rerun tools/generate_feed.py", file=sys.stderr); return 1
        print(f"OK feed check: {len(live)} live item(s)"); return 0
    for name, content in outputs:
        (ROOT / name).write_text(content)
    print(f"OK wrote feed.xml + sitemap.xml: {len(live)} live item(s)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
