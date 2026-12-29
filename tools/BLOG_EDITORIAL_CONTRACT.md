# Platinamo journal: content-only publishing

**The JSON is not a design file.** The single source is `posts/manifest.json`; the generator owns `updates.html`, canonical post pages, `feed.xml`, and `sitemap.xml`. Shared templates and CSS are developer-owned. An editorial update must not modify CSS, HTML templates, JavaScript or the homepage/catalog. Generated HTML is committed for static GitHub Pages, never hand-edited.

## Maintained entry template
Copy `tools/blog-entry.template.json`, fill the actual content, use approved artwork, and append to the manifest only when ready. It starts as held with a far-future placeholder date; replace that date with the independently verified actual public timestamp. Do not mark published until the editor confirms the public publication. The generator and template field-set test are maintained together; no editor may introduce layout fields or hand-edit generated files.

## Published entries
- `content_id`: unique lowercase hyphenated slug, never change after publication; `url` must equal `https://platinamo.com/posts/<content_id>.html`.
- `status`: explicitly `published` only after the matching public post is verified, otherwise `held`. `publish_at`: actual public timestamp with timezone; future and held entries cannot have a deployable article file and never appear in RSS/index/sitemap.
- `title` (max 105 characters), `description` (max 200, short preview/SEO description), `category` (Game news, Game guides, Gameplay & mechanics, Banners & events, Character profiles, Lore & stories, World & regions, Product updates, Community, Offers, Celebrations).
- Approved local campaign artwork in `assets/games` or `image`, its real SHA-256, and descriptive `image_alt`. Don't crop out character/logo or reuse the same image across entries. Record verified social source in the editorial tracker. No generic product art. IDs, URLs and artwork hashes dedupe publication.
- `sections`: 2–8 meaningful headings, each with 1–5 plain-text paragraphs. Total article paragraphs 650–9000 characters; don't pad. Include verified facts, the relevant event/product, useful context and a natural next step. No prices, stock or event timing that have not been verified. No custom markup, style, embedded scripts, or custom CTA fields. `spoiler_level` is required: `none`, `light`, or `story`; default editorial choice is spoiler-free. Strong spoilers require approved content, warning on index and detail, and title/excerpt free of spoilers.
- `related_product_ids`: 0–3 real catalog IDs; at least one for game/product-specific content. No unrelated recommendations. Template handles catalog links and WhatsApp-first/Messenger contacts. `references`: up to five relevant official HTTPS URLs and human-readable labels; editorial reviewer independently confirms accuracy/relevance. Omit irrelevant sources.

The index provides browse-by-game links to generated static game archives, each grouping articles by the same topic categories. Only actual published articles create game/archive links, each post keeps one canonical URL and single RSS item. The index groups published posts by category, with anchor navigation for nonempty groups, a featured compact card and single-column mobile/three-column desktop grids. The article has a campaign hero, separate longer body, official references, related products and direct contact. One shared style preserves the live brand; small/medium-width blog pages use non-overlapping inline contacts and footer instead of floating buttons obscuring content. No tracking scripts or external embeds.

## Daily workflow
1. Confirm public social publication and approved image; append only one content entry. A held item lacking approved artwork is not yet a public article.
2. Run `python3 tools/generate_feed.py` and `python3 tests/test_storefront.py`; `node tests/runtime_test.js`; `python3 tools/generate_feed.py --check`.
3. Inspect the actual generated index/detail at 360/390px and desktop. Verify image proportions, link destination, contact buttons, no overflow or floating overlay, accessibility and existing navigation. Confirm unchanged home/catalog and RSS GUID/date/duplicate handling.
4. Create a reviewed content-only PR with manifest, approved artwork and generated outputs. Include post list, exact commit and visual QA evidence. Review-only design changes are separate PRs. Do not merge until applicable approval; never publish private or future materials.

No automatic source scraping is configured. The Hane editorial process updates the manifest after confirmed social publication; Mhaephor owns the templates and code. Existing public legacy pages are not automatically ingested without verified history and approved artwork.
