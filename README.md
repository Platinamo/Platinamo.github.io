<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./image/PLATINAMO_white.png">
    <img alt="Platinamo — your trusted virtual companion" src="./image/PLATINAMO_black.png" width="280">
  </picture>

  # Power your next adventure.

  **Your trusted virtual companion.**

  Game top-ups, passes and digital subscriptions since 2017.

  [Explore the storefront](https://platinamo.com/) · [Browse products](https://platinamo.com/catalog.html) · [Read the journal](https://platinamo.com/updates.html)
</div>

---

## Where the next adventure begins

Platinamo is a digital gaming and entertainment storefront built for players and communities. Discover games and services, find your next adventure in the journal, and speak directly with our team before placing an order.

- **The catalog:** searchable game and digital subscription categories, with product-specific artwork, availability indicators and English/Bangla navigation.
- **The journal:** news, character stories, game guides, lore, world exploration, banners, events and community updates. Browse by game or topic, then open the full article.
- **Personal assistance:** [WhatsApp](https://wa.me/8801331222317) first, with [Messenger](https://m.me/platinamo) as an alternative. Our team confirms the product, region, availability, method and amount before payment.
- **Stay connected:** [Facebook](https://www.facebook.com/platinamo) is our community's home. Follow the [RSS feed](https://platinamo.com/feed.xml) for website updates.

The website is an inquiry-first showcase, not an automated checkout or a live inventory or price list. There is no payment form. Follow verified bKash Merchant instructions from our team only after confirming the order.

## Built to grow without breaking the experience

A lightweight, responsive static website served through GitHub Pages, with a custom storefront, reusable journal layouts and structured content. Product data and editorial content are separate from the site's design and navigation.

| Public surface | Maintained source |
| --- | --- |
| [Storefront](https://platinamo.com/) | [Homepage](index.html) |
| [Product catalog](https://platinamo.com/catalog.html) | [Catalog JSON](catalog-v3.json) and [art provenance](product-art-sources.json) |
| [Journal](https://platinamo.com/updates.html) | [Numbered editorial volumes](posts/) |
| [RSS](https://platinamo.com/feed.xml) and [sitemap](https://platinamo.com/sitemap.xml) | Generated using [the journal generator](tools/generate_feed.py) |

### Publish an article

Read the [journal editorial contract](tools/BLOG_EDITORIAL_CONTRACT.md). Use the [article template](tools/blog-entry.template.json) and [volume template](tools/blog-volume.template.json) rather than creating new layout code.

1. Verify the facts, original public post and approved, unique artwork. Keep spoilers clearly labeled and references relevant. Record actual publication times when verified; when unavailable, preserve only independently verified date precision or leave the time unknown. Scheduled times are not evidence of publication.
2. Append one article to its matching numbered category volume, with no more than 100 posts per file. The [append helper](tools/append_blog_entry.py) handles rollover. Keep unpublished or confidential material outside the public repository.
3. Open a separate, source-only editorial pull request using the verified JSON and approved referenced artwork. The developer reviews the deterministic generated pages, feed and sitemap, and adds those outputs to the same PR. No manual edits to generated HTML or shared styles.
4. Validate the preview and full detail page on narrow and large screens, check facts, links and duplicate safeguards, and merge only after the required checks and review pass.

### Add or maintain a product

Read the [catalog editorial contract](tools/CATALOG_EDITORIAL_CONTRACT.md). Start with the [product JSON template](tools/catalog-product.template.json).

Append the verified category to [catalog-v3.json](catalog-v3.json), include its approved product-specific WebP and add the matching provenance record. Keep product IDs unique and stable; use an enquiry status when availability is unconfirmed. The storefront reads the JSON directly, and the developer regenerates the static no-JavaScript fallback with `python3 tools/catalog_data.py --write`. Do not edit HTML, styles, contact links or scripts to add a category. Keep each catalog PR separate from journal changes.

### Preview and verify locally

Use Python 3 and Node.js. Serve the repository root over HTTP for the browser preview:

```sh
python3 -m http.server 8000
```

Open `http://localhost:8000/` and the catalog and journal pages. Run the read-only catalog and journal checks from the repository root:

```sh
python3 tools/catalog_data.py
python3 tests/test_catalog_data.py
python3 tools/generate_feed.py --check
python3 tests/test_storefront.py
python3 tests/test_editorial_guard.py
node tests/runtime_test.js
```

The detailed contracts explain the trusted generation and review steps. Keep the homepage, shared styles, site behavior and validation rules developer-owned; review core changes separately from content. Never commit credentials, private customer information or unpublished assets.

---

<div align="center">

**Platinamo** · Your trusted virtual companion.

[Visit platinamo.com](https://platinamo.com/)

</div>
