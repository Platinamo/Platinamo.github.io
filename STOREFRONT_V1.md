# Platinamo storefront v1 (review only)

Static GitHub Pages. No prices, packs, stock, AI subscriptions, checkout, credentials or payment form.
Categories: Genshin Impact, Honkai: Star Rail, Wuthering Waves, Zenless Zone Zero, Duet Night Abyss,
Clash of Clans Gold Pass, Love and Deepspace Aurum, Silver Palace (login purchases).
WhatsApp primary +8801331222317, Messenger @platinamo, Facebook fallback.
NEWCOMER10: accessible region, copyable code, WhatsApp prefilled order message, Messenger
link (paste copied code; Messenger has no supported prefill). Dismiss remembered in
localStorage only, guarded for private mode. The six-second offer is shown only to an
idle visitor on a visible page with no active control. A permanent, bilingual WhatsApp
offer link in the hero also works without JavaScript.
Chat: direct wa.me / m.me floating icon buttons. No Facebook Customer Chat SDK is loaded.
Facebook Page feed loads only after the visitor clicks "Load Facebook feed", with a plain
fallback link. CSP meta: default-src 'none', no connect.facebook.net, no unsafe-inline.
GitHub Pages cannot set response headers; CSP is a meta tag (frame-ancestors unavailable).

RSS/Pinterest: feed.xml + sitemap.xml are generated from posts/manifest.json by
tools/generate_feed.py (validates schema, canonical URLs, real SHA-256 of approved local
image bytes, unique content_id + image hash, RFC-822 dates, enclosure length/type).
Held/future items are excluded until publish_at. The New Year 2027 item is held until
2026-12-31T18:00:00Z (22:00 Dubai); its HTML page is NOT in this deployable tree
(held outside the repo) so it cannot be reached early. At publish time: add page +
approved image + hash, drop "status":"held", rerun the generator. Silver Palace is not in the feed yet: its approved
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
Commit identity: ready for commit under the Platinamo business account. No history rewrite.

## Categories, claims and artwork (confirmed 2026-12-29)
All 8 categories are owner-confirmed; no prices, pack sizes, stock, timing or
AI-subscription claims anywhere. Staff confirm product/method/amount in chat;
payment only via staff-provided verified bKash Merchant instructions.
| Category | Claim shown | Artwork |
|---|---|---|
| Genshin Impact | Top-ups, monthly subscription | assets/games/Genshin_Impact.jpg (existing approved repo art) |
| Honkai: Star Rail | Top-ups, monthly subscription | assets/games/Honkai_Star_Rail.jpg (existing approved repo art) |
| Wuthering Waves | Top-ups, monthly subscription | none — plain gradient, no placeholder art |
| Zenless Zone Zero | Top-ups, monthly subscription | none — plain gradient |
| Duet Night Abyss | Top-ups & subscriptions | none — plain gradient |
| Clash of Clans — Gold Pass | Gold Pass | none — plain gradient |
| Love and Deepspace — Aurum | Aurum | assets/games/Love_and_Deepspace.jpg (existing approved repo art) |
| Silver Palace | Login purchase, new arrival (owner-confirmed 28 Dec) | none in repo yet — gradient; NOT in RSS feed until approved banner added with real hash |
Logo: image/PLATINAMO_white.png optimised to 880x298 (<200KB), exact approved logo/tagline.
Search matches English + Bangla method/tagline + aliases (incl. Bangla names, HSR/WuWa/ZZZ/CoC).
Messenger has no prefill: each card offers a copyable order message; clipboard
failure is reported honestly with the text shown for manual copy.
