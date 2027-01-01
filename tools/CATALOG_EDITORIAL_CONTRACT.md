# Product catalog: edit data, preserve design

The live public catalog reads **catalog-v3.json**. This is the canonical
array of product categories, not a SKU/price list. Historical catalog files are
not sources for the current site. Product art provenance remains in
**product-art-sources.json**. Current design, contact behavior and prices stay
unchanged; staff confirm availability, region, method, plan and amount in chat.

1. Start a fresh branch `catalog/<product-slug>` from current master. Copy the
   object from `tools/catalog-product.template.json` and append it to
   `catalog-v3.json`. Use a unique stable lowercase hyphenated ID, truthful
   display name, group `games` or `subscriptions`, status `enquiry` unless
   availability is confirmed, localized method/tagline and 1–12 distinct
   search aliases including a localized alias. The schema allows up to 200
   entries and rejects unexpected keys, markup and duplicates.
2. Add the approved product-specific WebP under `assets/product-art/` (under
   200 KB); never use a placeholder or a remote hotlink. Add a matching key
   to `product-art-sources.json` following existing provenance records:
   product, publisher, official listing HTTPS URL, official image HTTPS
   source, asset path, byte size, dimensions and actual SHA-256. Verify the
   rights/source and product identity manually. No prices, credentials,
   inventory promises, private supplier details or unconfirmed products.
3. Developer materialization: run `python tools/catalog_data.py --write` to
   update the **generated no-JavaScript list only**, then run
   `python tools/catalog_data.py`, `python tests/test_catalog_data.py`,
   `node tests/runtime_test.js` and the regular storefront/blog checks.
   The public storefront consumes JSON directly. No hand edits to HTML,
   JavaScript, CSS, contact links or workflows are needed. On branch-based
   GitHub Pages the derived fallback is committed in the same reviewed PR.
4. Review the exact product data, approved image, provenance and mobile and
   desktop preview. The trusted base guard treats candidate JSON/art as data
   and rejects unrelated code, edits to existing identities or artwork,
   removals/reordering, and modified generated page markup. A product's
   method, tagline, availability and aliases can be corrected in JSON without
   editing core code. Changes to stable identity, group or existing artwork
   need a separate developer review because published blog links use them.
   Keep catalog and blog changes in separate PRs. All regular checks must pass.

The example template is not itself a valid publishable product. No QA fixture,
unconfirmed price or placeholder enters a normal release.
