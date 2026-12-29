# Platinamo storefront v1 (review only)

Static GitHub Pages. No prices, packs, stock, AI subscriptions, checkout, credentials or payment form.
Categories: Genshin Impact, Honkai: Star Rail, Wuthering Waves, Zenless Zone Zero, Duet Night Abyss,
Clash of Clans Gold Pass, Love and Deepspace Aurum, Silver Palace (login purchases).
WhatsApp primary +8801331222317, Messenger @platinamo, Facebook fallback.
NEWCOMER10 BDT 10 popup, dismiss remembered in localStorage only.
RSS: feed.xml from posts/manifest.json (content_id + image_sha256 dedupe). Automatic social ingestion
needs authorized API access/secrets — not included; manifest is version-controlled and manual.
Facebook feed lazy-loads on click with fallback link. GitHub Pages cannot set response headers;
CSP is a meta tag (frame-ancestors etc. unavailable).

Local review:
  python3 -m http.server 8000
  open http://localhost:8000
Tests:
  python3 tests/test_storefront.py
Note: existing CNAME, 404.html, payment.html, exchange.html untouched.

Redesign (Mehedi-approved preview, 2026-12-29): premium dark gacha style, glass cards,
gradient icon buttons, icon-only floating WhatsApp/Messenger, footer social icons with
hyperlinked contacts. Messenger Customer Chat plugin page_id 827561344080060
(platinamo.com whitelisted; fallback m.me icon if blocked). WhatsApp is wa.me
click-to-chat (no official embeddable chat box). No 'enquiry only' / 'Bangladesh first' copy.
