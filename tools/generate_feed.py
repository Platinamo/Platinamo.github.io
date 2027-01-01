#!/usr/bin/env python3
"""Generate feed.xml + sitemap.xml from categorized editorial source volumes.
Validates: schema, unique content_id + image hash, real SHA-256 of the
approved local image bytes, canonical platinamo.com URLs, RFC-822 dates.
Held/future items (publish_at after --now) are excluded from feed+sitemap.
Usage: python3 tools/generate_feed.py [--now 2026-12-29T00:00:00Z] [--check]
"""
import argparse, hashlib, html, json, mimetypes, pathlib, re, sys
from datetime import date, datetime, timezone
from email.utils import format_datetime
from xml.sax.saxutils import escape
from urllib.parse import urlencode, urlsplit, parse_qsl
from blog_sources import load_posts, load_archive, archive_manifest

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = "https://platinamo.com/"
CATEGORIES = {"Game news", "Game guides", "Gameplay & mechanics", "Banners & events", "Character profiles", "Lore & stories", "World & regions", "Product updates", "Community", "Offers", "Celebrations"}
SPOILER_LABELS = {"none": "", "light": "Light spoilers", "story": "Story spoilers"}
POST_FIELDS = {"content_id", "title", "description", "publish_at", "status", "url", "image_path", "image_sha256", "image_alt", "category", "related_product_ids", "sections", "references", "spoiler_level"}
OPTIONAL_FIELDS = {"video", "published_at", "published_date", "website_published_at", "social_publications"}
VIDEO_FIELDS = {"youtube_id", "title", "caption"}
YOUTUBE_ID = re.compile(r"[A-Za-z0-9_-]{11}\Z")

def complete_post_fields(it):
    return isinstance(it, dict) and POST_FIELDS <= set(it) <= POST_FIELDS | OPTIONAL_FIELDS

def catalog():
    return {p["id"]: p for p in json.loads((ROOT / "catalog-v3.json").read_text())}

def checked_text(value, maximum, label):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"invalid {label}")
    # Plain text only. Template escaping is a second, independent defense.
    if re.search(r"<[^>]*>|[\x00-\x08\x0b\x0c\x0e-\x1f]", value):
        raise ValueError(f"markup/control characters in {label}")
    return value

def reference_url(value):
    checked_text(value, 500, "reference URL")
    u = urlsplit(value)
    if (u.scheme != "https" or not u.hostname or u.username or u.password or u.fragment
            or u.port not in (None, 443) or not re.fullmatch(r"[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+", u.hostname)
            or not re.search(r"\.[a-zA-Z]{2,}$", u.hostname) or u.hostname.endswith((".local", ".internal"))):
        raise ValueError("unsafe reference URL")
    return value

def validate_video(it):
    """One optional approved public YouTube video, not arbitrary HTML or an embed URL."""
    video = it.get("video")
    if video is None:
        return None
    if not isinstance(video, dict) or set(video) != VIDEO_FIELDS:
        raise ValueError("video accepts youtube_id, title and caption only")
    video_id = video["youtube_id"]
    if not isinstance(video_id, str) or not YOUTUBE_ID.fullmatch(video_id):
        raise ValueError("invalid YouTube video ID; expected exactly 11 URL-safe characters")
    checked_text(video["title"], 120, "video title")
    checked_text(video["caption"], 240, "video caption")
    watch_url = "https://www.youtube.com/watch?v=" + video_id
    refs = it.get("references")
    if not isinstance(refs, list) or not any(isinstance(ref, dict) and ref.get("url") == watch_url for ref in refs):
        raise ValueError("video needs its exact canonical public YouTube watch URL in references")
    return video

def validate_article(it, products):
    checked_text(it.get("title"), 105, "title")
    checked_text(it.get("description"), 200, "short excerpt")
    checked_text(it.get("image_alt"), 160, "image_alt")
    if it.get("category") not in CATEGORIES:
        raise ValueError("invalid editorial category")
    if it.get("spoiler_level") not in SPOILER_LABELS:
        raise ValueError("explicit spoiler classification required")
    ids = it.get("related_product_ids")
    if not isinstance(ids, list) or len(ids) > 3 or any(not isinstance(i, str) or i not in products for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("invalid related product IDs")
    if it["category"] in {"Game news", "Game guides", "Gameplay & mechanics", "Banners & events", "Character profiles", "Lore & stories", "World & regions", "Product updates"} and not ids:
        raise ValueError("related catalog product required")
    sections = it.get("sections")
    if not isinstance(sections, list) or not 2 <= len(sections) <= 8:
        raise ValueError("need 2–8 full article sections")
    total = 0
    image_hashes = {it.get("image_sha256")}
    illustrations = 0
    for section in sections:
        if not isinstance(section, dict) or not {"heading", "paragraphs"} <= set(section) or set(section) - {"heading", "paragraphs", "illustration"}:
            raise ValueError("section accepts heading, paragraphs and optional illustration only")
        checked_text(section["heading"], 100, "section heading")
        ps = section["paragraphs"]
        if not isinstance(ps, list) or not 1 <= len(ps) <= 5:
            raise ValueError("need 1–5 paragraphs per section")
        for paragraph in ps:
            checked_text(paragraph, 1600, "article paragraph")
            total += len(paragraph)
        art = section.get("illustration")
        if art is not None:
            illustrations += 1
            if illustrations > 3 or not isinstance(art, dict) or set(art) != {"image_path", "image_sha256", "alt", "caption"}:
                raise ValueError("invalid illustration fields or count")
            checked_text(art["alt"], 160, "illustration alt")
            checked_text(art["caption"], 240, "illustration caption")
            path = art["image_path"]
            if not isinstance(path, str) or not re.fullmatch(r"(?:assets/blog|assets/games|image)/[A-Za-z0-9_-]+\.(?:jpg|png|webp)", path):
                raise ValueError("unsafe illustration path")
            f = ROOT / path
            if not f.is_file() or f.stat().st_size > 2_000_000:
                raise ValueError("missing or oversized approved illustration")
            payload = f.read_bytes()
            digest = hashlib.sha256(payload).hexdigest()
            if digest != art["image_sha256"] or digest in image_hashes:
                raise ValueError("illustration hash mismatch or duplicate artwork in article")
            if not ((f.suffix == ".jpg" and payload.startswith(b"\xff\xd8\xff")) or (f.suffix == ".png" and payload.startswith(b"\x89PNG\r\n\x1a\n")) or (f.suffix == ".webp" and payload[:4] == b"RIFF" and payload[8:12] == b"WEBP")):
                raise ValueError("illustration does not match its raster format")
            image_hashes.add(digest)
    if total < 650 or total > 9000:
        raise ValueError("article is too thin or exceeds editorial length")
    refs = it.get("references")
    if not isinstance(refs, list) or len(refs) > 5:
        raise ValueError("invalid references")
    for ref in refs:
        if not isinstance(ref, dict) or set(ref) != {"label", "url"}:
            raise ValueError("reference accepts label and URL only")
        checked_text(ref["label"], 120, "reference label")
        reference_url(ref["url"])


def parse_dt(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


# Actual publication metadata is distinct from the legacy release gate.
ACTUAL_TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-](?:0\d|1[0-4]):[0-5]\d)\Z")
SOCIAL_PLATFORMS = {
    "facebook": ("Facebook", {"facebook.com", "www.facebook.com", "m.facebook.com", "fb.com"}),
    "instagram": ("Instagram", {"instagram.com", "www.instagram.com"}),
    "linkedin": ("LinkedIn", {"linkedin.com", "www.linkedin.com"}),
    "youtube": ("YouTube", {"youtube.com", "www.youtube.com", "youtu.be"}),
    "tiktok": ("TikTok", {"tiktok.com", "www.tiktok.com"}),
    "x": ("X", {"x.com", "www.x.com", "twitter.com", "www.twitter.com"}),
    "threads": ("Threads", {"threads.net", "www.threads.net", "threads.com", "www.threads.com"}),
    "reddit": ("Reddit", {"reddit.com", "www.reddit.com", "old.reddit.com"}),
    "pinterest": ("Pinterest", {"pinterest.com", "www.pinterest.com"}),
    "tumblr": ("Tumblr", {"tumblr.com", "www.tumblr.com"}),
    "bluesky": ("Bluesky", {"bsky.app"}),
    "telegram": ("Telegram", {"t.me"}),
    "substack": ("Substack", {"substack.com", "www.substack.com"}),
}

def actual_time(value):
    if value is None:
        return None
    if (not isinstance(value, str) or not ACTUAL_TIMESTAMP.fullmatch(value)
            or value.endswith("-00:00") or re.search(r"[+-]14:(?!00)\d{2}$", value)):
        raise ValueError("actual timestamp requires an exact calendar datetime and explicit timezone")
    try:
        return parse_dt(value)
    except (ValueError, OverflowError) as e:
        raise ValueError("invalid actual publication timestamp") from e

def public_social_key(platform, value):
    if not isinstance(platform, str) or platform not in SOCIAL_PLATFORMS:
        raise ValueError("unknown social platform")
    reference_url(value)
    u = urlsplit(value)
    host = u.hostname
    allowed = SOCIAL_PLATFORMS[platform][1]
    if host not in allowed and not (platform in {"tumblr", "substack"} and re.fullmatch(r"[a-z0-9-]+\."+platform+r"\.com", host)):
        raise ValueError("social URL must match its named public platform")
    # Canonical public-post paths only, without tracking, invite or secret parameters.
    p = u.path.rstrip("/")
    patterns = {
        "facebook": r"/(?:[A-Za-z0-9._-]+/(?:posts|videos|reel)/[A-Za-z0-9_-]+|reel/[0-9]+|permalink\.php|story\.php)",
        "instagram": r"/(?:p|reel|tv)/[A-Za-z0-9_-]+",
        "linkedin": r"/(?:posts/[A-Za-z0-9_-]+|feed/update/urn:li:(?:activity|share|ugcPost):[0-9]+|pulse/[A-Za-z0-9_-]+)",
        "youtube": r"/(?:watch|shorts/[A-Za-z0-9_-]{11}|live/[A-Za-z0-9_-]{11}|[A-Za-z0-9_-]{11})",
        "tiktok": r"/@[A-Za-z0-9._-]+/video/[0-9]+",
        "x": r"/[A-Za-z0-9_]+/status/[0-9]+",
        "threads": r"/@[A-Za-z0-9._-]+/post/[A-Za-z0-9_-]+",
        "reddit": r"/r/[A-Za-z0-9_]+/comments/[A-Za-z0-9]+(?:/[A-Za-z0-9_-]+)?",
        "pinterest": r"/pin/[0-9]+",
        "tumblr": r"/(?:[A-Za-z0-9_-]+/)?post/[0-9]+(?:/[A-Za-z0-9_-]+)?|/[A-Za-z0-9_-]+/[0-9]+(?:/[A-Za-z0-9_-]+)?",
        "bluesky": r"/profile/[A-Za-z0-9.:-]+/post/[A-Za-z0-9]+",
        "telegram": r"/(?:s/)?[A-Za-z0-9_]+/[0-9]+",
        "substack": r"/p/[A-Za-z0-9_-]+",
    }
    if not re.fullmatch(patterns[platform], p):
        raise ValueError("social URL must be a canonical public post permalink")
    query = parse_qsl(u.query, keep_blank_values=True)
    if platform == "youtube" and p == "/watch" and host != "youtu.be":
        if len(query) != 1 or query[0][0] != "v" or not YOUTUBE_ID.fullmatch(query[0][1]):
            raise ValueError("YouTube watch URL requires only its public video ID")
        return platform, query[0][1]
    if platform == "youtube":
        if (host == "youtu.be" and not re.fullmatch(r"/[A-Za-z0-9_-]{11}", p)) or (host != "youtu.be" and not re.fullmatch(r"/(?:shorts|live)/[A-Za-z0-9_-]{11}", p)):
            raise ValueError("invalid YouTube public video permalink")
        if query:
            raise ValueError("social URL must not contain tracking or secret parameters")
        return platform, p.rsplit("/", 1)[-1]
    if platform == "facebook" and p in {"/permalink.php", "/story.php"}:
        if len(query) != 2 or {k for k, _ in query} != {"id", "story_fbid"} or not all(re.fullmatch(r"[A-Za-z0-9_-]+", v) for _, v in query):
            raise ValueError("Facebook public permalink requires only id and story_fbid")
        return platform, tuple(sorted(query))
    if query:
        raise ValueError("social URL must not contain tracking or secret parameters")
    if platform in {"tumblr", "substack"}:
        return platform, host.removeprefix("www."), p
    return platform, p.removeprefix("/s/") if platform == "telegram" else p

def validate_publications(it, now):
    original_date = it.get("published_date")
    if original_date is not None:
        if not isinstance(original_date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", original_date):
            raise ValueError("published_date requires an independently verified calendar date")
        if date.fromisoformat(original_date) > now.date():
            raise ValueError("published_date cannot be in the future")
        if it.get("published_at") is not None:
            raise ValueError("use either published_at or published_date, not both")
    for field in ("published_at", "website_published_at"):
        stamp = actual_time(it.get(field))
        if stamp is not None and stamp > now:
            raise ValueError(f"{field}: actual publication cannot be in the future")
    rows = it.get("social_publications", [])
    if not isinstance(rows, list) or len(rows) > 20:
        raise ValueError("social_publications must be an array of at most 20 public permalinks")
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"platform", "url", "published_at"}:
            raise ValueError("social publication requires platform, url and published_at")
        key = public_social_key(row["platform"], row["url"])
        if key in seen:
            raise ValueError("duplicate social publication URL")
        seen.add(key)
        stamp = actual_time(row["published_at"])
        if stamp is not None and stamp > now:
            raise ValueError("social publication cannot be in the future")

def display_time(stamp):
    return stamp.strftime("%d %b %Y, %H:%M UTC")

def publication_display(it, when):
    """Return ISO and display date; preserve the legacy fallback only for legacy records."""
    actual = actual_time(it.get("published_at"))
    if actual:
        return actual.isoformat(), display_time(actual)
    if "published_at" in it or "published_date" in it:
        original_date = it.get("published_date")
        if original_date:
            return original_date, date.fromisoformat(original_date).strftime("%d %b %Y")
        return "", ""
    return (when.isoformat(), when.strftime("%d %b %Y")) if when else ("", "")

def rss_publication(it, when):
    actual = actual_time(it.get("published_at"))
    if not actual and "published_at" not in it and "published_date" not in it:
        actual = when
    return f"<pubDate>{format_datetime(actual)}</pubDate>" if actual else ""

def render_publications(it):
    lines = []
    website = actual_time(it.get("website_published_at"))
    if website is not None:
        lines.append(f'<p>Website publication: <time datetime="{website.isoformat()}">{display_time(website)}</time></p>')
    for row in it.get("social_publications", []):
        label = SOCIAL_PLATFORMS[row["platform"]][0]
        stamp = actual_time(row["published_at"])
        when = f'<time datetime="{stamp.isoformat()}">{display_time(stamp)}</time>' if stamp else "Time not verified"
        lines.append(f'<p><a href="{html.escape(row["url"], quote=True)}" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">{label} ↗</a> · {when}</p>')
    return '<section aria-label="Publication history"><h2>Publication history</h2>' + "".join(lines) + '</section>' if lines else ""

def validate(items, now):
    if not isinstance(items, list) or not items:
        raise ValueError("manifest must be a non-empty list")
    seen_id, seen_hash, seen_url, live = set(), set(), set(), []
    products = catalog()
    for it in items:
        if not isinstance(it, dict) or set(it) - (POST_FIELDS | OPTIONAL_FIELDS):
            raise ValueError("unknown post keys; JSON is content only, not layout")
        if it.get("status") not in {"published", "held"}:
            raise ValueError("explicit publication status required")
        for k in ("content_id", "title", "description", "publish_at", "url"):
            if not isinstance(it.get(k), str) or not it[k] or len(it[k]) > 300:
                raise ValueError(f"bad {k}: {it.get('content_id')}")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", it["content_id"]) or len(it["content_id"]) > 100:
            raise ValueError("bad content_id")
        if it["content_id"] in seen_id:
            raise ValueError(f"duplicate content_id {it['content_id']}")
        seen_id.add(it["content_id"])
        if it["url"] != BASE + "posts/" + it["content_id"] + ".html":
            raise ValueError(f"non-canonical url {it['url']}")
        if it['url'] in seen_url:
            raise ValueError(f"duplicate canonical URL {it['url']}")
        seen_url.add(it['url'])
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})", it["publish_at"]):
            raise ValueError("timestamp must include explicit timezone")
        when = parse_dt(it["publish_at"])
        validate_publications(it, now)
        if it.get("status") == "held" or when > now:
            if it.get("video") is not None:
                raise ValueError("video requires a verified published article; keep private or future video outside the public repository")
            if (ROOT / it["url"].removeprefix(BASE)).exists():
                raise ValueError("held/future post has a deployable HTML file; remove it before publication")
            continue  # held/future: excluded, image not required yet
        validate_article(it, products)
        validate_video(it)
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
            f"{rss_publication(it, when)}"
            f"<enclosure url=\"{escape(img_url)}\" length=\"{f.stat().st_size}\" type=\"{mime}\"/>"
            f"<media:content url=\"{escape(img_url)}\" medium=\"image\" type=\"{mime}\"/>"
            "</item>")
    feed = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"><channel>'
            "<title>Platinamo</title><link>https://platinamo.com/</link>"
            "<description>Platinamo updates — your trusted virtual companion</description>"
            + "".join(items) + "</channel></rss>\n")
    urls = [BASE, BASE+"catalog.html", BASE+"updates.html"] + [it["url"] for _, it, _ in live] + [BASE+"updates/"+game+".html" for game in game_archives(live)]
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + "".join(f"<url><loc>{escape(u)}</loc></url>" for u in urls)
               + "</urlset>\n")
    return feed, sitemap

def game_archives(live):
    products = catalog()
    archives = {}
    for entry in live:
        for product_id in entry[1]["related_product_ids"]:
            if products[product_id]["group"] == "games":
                archives.setdefault(product_id, []).append(entry)
    return archives

def category_slug(category):
    return re.sub(r"[^a-z0-9]+", "-", category.lower()).strip("-")

def render_updates(live, selected_game=None, all_live=None):
    products = catalog()
    archives = game_archives(live if all_live is None else all_live)
    game_links = ['<a href="/updates.html"' + (' aria-current="page"' if selected_game is None else '') + '>All games &amp; updates</a>']
    for game in archives:
        name = html.escape(products[game]["name"])
        active = ' aria-current="page"' if game == selected_game else ''
        game_links.append(f'<a href="/updates/{game}.html"{active}>{name}</a>')
    active_game = html.escape(products[selected_game]["name"]) if selected_game else "All games"
    game_nav = ('<nav class="blog-selector" aria-label="Browse by game"><details><summary><span><small>Browse by game</small> <strong>' + active_game + '</strong></span><span class="selector-chevron" aria-hidden="true">⌄</span></summary><div class="selector-panel"><div id="game-search-wrap" hidden><label for="game-search" class="sr">Search published games</label><input id="game-search" type="search" placeholder="Find a game…" autocomplete="off"></div><div class="selector-links" id="game-links">' + "".join(game_links) + '</div><p id="game-search-empty" class="fine" aria-live="polite" hidden>No matching published game articles.</p></div></details></nav>') if archives else ""
    groups = {}
    for when, it, f in live:
        title = html.escape(it["title"]); desc = html.escape(it["description"])
        url = html.escape("/" + it["url"].removeprefix(BASE), quote=True)
        img = html.escape("/" + it["image_path"], quote=True)
        alt = html.escape(it["image_alt"], quote=True)
        tag = html.escape(it["category"])
        iso_date, day = publication_display(it, when)
        date_markup = f'<time datetime="{iso_date}">{day}</time>' if iso_date else ""
        spoiler = SPOILER_LABELS[it["spoiler_level"]]
        badge = f'<span class="blog-spoiler">{html.escape(spoiler)}</span>' if spoiler else ""
        card = f'<article class="update-card"><a class="blog-card-art" href="{url}"><img src="{img}" loading="lazy" alt="{alt}"></a><div class="blog-card-copy"><p class="blog-tag">{tag}</p>{badge}{date_markup}<h2><a href="{url}">{title}</a></h2><p class="blog-excerpt">{desc}</p><a class="btn btn-primary" href="{url}" aria-label="Read {title}">Read full article ↗</a></div></article>'
        groups.setdefault(it["category"], []).append(card)
    links = "".join(f'<a href="#journal-{category_slug(cat)}">{html.escape(cat)}</a>' for cat in groups)
    navigation = f'<nav class="blog-selector" aria-label="Blog categories"><details><summary><span><small>Explore by category</small> <strong>All topics</strong></span><span class="selector-chevron" aria-hidden="true">⌄</span></summary><div class="selector-panel"><div class="selector-links">{links}</div></div></details></nav>' if groups else ""
    sections = []
    for i, (cat, cards) in enumerate(groups.items()):
        featured = " blog-category-featured" if i == 0 else ""
        slug = category_slug(cat)
        label = '<p class="journal-feature-label eyebrow">Featured story</p>' if i == 0 else ""
        sections.append(f'<section class="blog-category{featured}" id="journal-{slug}" aria-labelledby="category-{slug}">{label}<h2 class="blog-category-heading" id="category-{slug}">{html.escape(cat)}</h2><div class="updates-grid">{"".join(cards)}</div></section>')
    content = "\n".join(sections)
    if not groups:
        content = '<p class="fine">New stories and updates are coming soon.</p>'
    template = (ROOT / "tools/updates-template.html").read_text()
    if template.count("<!-- LIVE_POSTS -->") != 1:
        raise ValueError("invalid updates template")
    name = products[selected_game]["name"] if selected_game else None
    title = f"{name} Journal" if name else "Latest updates"
    description = f"Explore {name} news, characters, lore, world and gameplay guides from Platinamo." if name else "Game news, adventures, guides and discoveries. Explore what matters to your next adventure."
    canonical = BASE + ("updates/"+selected_game+".html" if selected_game else "updates.html")
    values = {"ARCHIVE_TITLE": html.escape(title, quote=True), "ARCHIVE_TITLE_BN": html.escape(title if name else "সর্বশেষ আপডেট", quote=True), "ARCHIVE_DESCRIPTION": html.escape(description, quote=True), "ARCHIVE_DESCRIPTION_BN": html.escape(description if name else "গেমের খবর, গাইড ও নতুন অভিজ্ঞতা।", quote=True), "ARCHIVE_CANONICAL": html.escape(canonical, quote=True)}
    return re.sub(r"@@([A-Z_]+)@@", lambda m: values[m.group(1)], template).replace("<!-- LIVE_POSTS -->", '<div class="journal-browse">'+game_nav+navigation+'</div>'+content)

def render_video(it):
    video = validate_video(it)
    if video is None:
        return "", "", ""
    video_id = html.escape(video["youtube_id"], quote=True)
    title = html.escape(video["title"], quote=True)
    caption = html.escape(video["caption"])
    watch_url = "https://www.youtube.com/watch?v=" + video_id
    content = (
        '<section class="blog-video" aria-label="Article video">'
        '<h2>Watch the video</h2>'
        f'<figure class="blog-video-figure" data-youtube-id="{video_id}" data-video-title="{title}">'
        '<div class="blog-video-stage">'
        f'<div class="blog-video-placeholder"><strong>{title}</strong>'
        '<p>Load the video only when you choose. YouTube may receive your device and connection information.</p>'
        '<button type="button" class="blog-video-load" hidden>Play video on YouTube</button></div>'
        '</div>'
        f'<figcaption>{caption} <a href="{watch_url}" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">Watch on YouTube ↗</a></figcaption>'
        '</figure></section>'
    )
    csp = " script-src 'self'; frame-src https://www.youtube-nocookie.com;"
    head = '<link rel="stylesheet" href="/assets/blog-video-v1.css"><script src="/assets/blog-video-v1.js" defer></script>'
    return content, csp, head

def render_post(it, when=None):
    template = (ROOT / "tools/post-template.html").read_text()
    title = html.escape(it["title"], quote=True)
    description = html.escape(it["description"], quote=True)
    url = html.escape(it["url"], quote=True)
    image_url = html.escape(BASE + it["image_path"], quote=True)
    image_alt = html.escape(it["image_alt"], quote=True)
    local_image = html.escape("/" + it["image_path"], quote=True)
    artwork = f'<figure class="post-figure"><img itemprop="image" src="{local_image}" alt="{image_alt}" fetchpriority="high"></figure>'
    body = ""
    for section in it["sections"]:
        body += '<section><h2>' + html.escape(section["heading"]) + '</h2>' + "".join('<p>' + html.escape(paragraph) + '</p>' for paragraph in section["paragraphs"])
        if section.get("illustration"):
            art = section["illustration"]
            body += '<figure class="article-illustration"><img src="/' + html.escape(art["image_path"], quote=True) + '" alt="' + html.escape(art["alt"], quote=True) + '" loading="lazy" decoding="async"><figcaption>' + html.escape(art["caption"]) + '</figcaption></figure>'
        body += '</section>' 
    references = ""
    if it["references"]:
        references = '<section aria-label="Official references"><h2>Official references</h2><ul>' + "".join('<li><a href="' + html.escape(ref["url"], quote=True) + '" target="_blank" rel="noopener noreferrer">' + html.escape(ref["label"]) + '</a></li>' for ref in it["references"]) + '</ul></section>'
    references += render_publications(it)
    products = catalog(); related = ""
    if it["related_product_ids"]:
        links = []
        for product_id in it["related_product_ids"]:
            product = products[product_id]
            links.append(f'<a href="/catalog.html?{urlencode({"q": product_id})}"><img src="/{html.escape(product["image"], quote=True)}" width="56" height="56" alt=""><span><strong>{html.escape(product["name"])}</strong><small>Explore product and confirm available options</small></span><span class="blog-arrow" aria-hidden="true">↗</span></a>')
        related = '<section class="blog-related" aria-label="Related products"><h2>Related products</h2>' + "".join(links) + '</section>' 
    iso_date, day = publication_display(it, when)
    date = f'<time itemprop="datePublished" datetime="{iso_date}">{day}</time>' if iso_date else ""
    # Open Graph article:published_time requires an actual datetime, not a date-only value.
    publication_meta = f'<meta property="article:published_time" content="{iso_date}">' if "T" in iso_date else ""
    wa = html.escape("https://wa.me/8801331222317?" + urlencode({"text": "Hi Platinamo, I am interested in " + it["title"] + ". Please confirm availability and details."}), quote=True)
    spoiler = SPOILER_LABELS[it["spoiler_level"]]
    warning = f'<aside class="blog-spoiler-warning" aria-label="Spoiler warning">{html.escape(spoiler)}: this article discusses story details. Continue only if you are caught up.</aside>' if spoiler else ""
    video, video_csp, video_head = render_video(it)
    values = {"VIDEO": video, "VIDEO_CSP": video_csp, "VIDEO_HEAD": video_head, "SPOILER": warning, "TITLE": title, "DESCRIPTION": description, "URL": url, "IMAGE_URL": image_url, "IMAGE_ALT": image_alt, "DATE": date, "PUBLICATION_META": publication_meta, "ART": artwork, "BODY": body, "REFERENCES": references, "RELATED": related, "CATEGORY": html.escape(it["category"]), "WA": wa}
    return re.sub(r"@@([A-Z_]+)@@", lambda m: values[m.group(1)], template)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--now", default=None, help="ISO time; default: current UTC")
    ap.add_argument("--check", action="store_true", help="fail if outputs differ")
    a = ap.parse_args()
    now = parse_dt(a.now) if a.now else datetime.now(timezone.utc)
    items, locations = load_archive(ROOT)
    live = validate(items, now)
    feed, sitemap = render(live)
    updates = render_updates(live)
    outputs = [("feed.xml", feed), ("sitemap.xml", sitemap), ("updates.html", updates)]
    if locations:
        outputs.append(("journal-index.json", archive_manifest(locations)))
    for game, entries in game_archives(live).items():
        outputs.append(("updates/" + game + ".html", render_updates(entries, game, live)))
    expected_archives = {name for name, _ in outputs if name.startswith("updates/")}
    if any(str(path.relative_to(ROOT)) not in expected_archives for path in (ROOT / "updates").glob("*.html")):
        raise ValueError("stale game archive; remove obsolete generated archive before publishing")
    for when, it, _ in live:
        outputs.append((it["url"].removeprefix(BASE), render_post(it, when)))
    if a.check:
        for name, want in outputs:
            if (ROOT / name).read_text() != want:
                print(f"STALE {name}: rerun tools/generate_feed.py", file=sys.stderr); return 1
        print(f"OK feed check: {len(live)} live item(s)"); return 0
    for name, content in outputs:
        target = ROOT / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
    print(f"OK wrote feed.xml + sitemap.xml: {len(live)} live item(s)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
