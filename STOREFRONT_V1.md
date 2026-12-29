# Platinamo storefront v1 (review only)

Static GitHub Pages. No prices, packs, stock, AI subscriptions, checkout, credentials or payment form.
Categories: Genshin Impact, Honkai: Star Rail, Wuthering Waves, Zenless Zone Zero, Duet Night Abyss,
Clash of Clans Gold Pass, Love and Deepspace Aurum, Silver Palace (login purchases).
WhatsApp primary +8801331222317, Messenger @platinamo, Facebook fallback.
NEWCOMER10: accessible region, copyable code, WhatsApp prefilled order message, Messenger
link (paste copied code; Messenger has no supported prefill). Dismiss remembered in
localStorage only, guarded for private mode.
Chat: direct wa.me / m.me floating icon buttons. No Facebook Customer Chat SDK is loaded.
Facebook Page feed loads only after the visitor clicks "Load Facebook feed", with a plain
fallback link. CSP meta: default-src 'none', no connect.facebook.net, no unsafe-inline.
GitHub Pages cannot set response headers; CSP is a meta tag (frame-ancestors unavailable).

RSS/Pinterest: feed.xml + sitemap.xml are generated from posts/manifest.json by
tools/generate_feed.py (validates schema, canonical URLs, real SHA-256 of approved local
image bytes, unique content_id + image hash, RFC-822 dates, enclosure length/type).
Held/future items are excluded until publish_at. The New Year 2027 item is held until
2026-12-31T18:00:00Z (22:00 Dubai); add its approved image + hash, drop "status":"held",
and rerun the generator to publish it. Silver Palace is not in the feed yet: its approved
banner is not in this repo, and a logo-only pin would be a dummy duplicate. Add the banner
file + manifest entry (real hash) to include it. Automatic social ingestion needs
authorized API access/secrets — not included; manifest is version-controlled and manual.
No scraping of Facebook/Instagram.

Catalog: fetch status + schema validated in JS; image paths allowlisted to local
assets/games/*; graceful error message; no-JS fallback list; EN/BN toggle covers page
copy and catalog method/tagline. Approved art only — categories without art use a plain
gradient, unlabelled.

Local review:
  python3 -m http.server 8000
  open http://localhost:8000
Regenerate feed/sitemap:
  python3 tools/generate_feed.py
Tests:
  python3 tests/test_storefront.py
Note: existing CNAME, 404.html, payment.html, exchange.html untouched.
Commit identity: existing commits are under the mhaephor GitHub account. History is not
rewritten; future commits need Mehedi's business-account decision before merge/deploy.
