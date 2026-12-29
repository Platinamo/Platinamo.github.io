import hashlib, json, pathlib, re, subprocess, sys
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
B = pathlib.Path(__file__).resolve().parents[1]
html = (B/'index.html').read_text(); js = (B/'assets/storefront.js').read_text()
css = (B/'assets/storefront.css').read_text()
cat = json.loads((B/'catalog.json').read_text())
man = json.loads((B/'posts/manifest.json').read_text())

# Catalog schema + approved art only
assert len(cat) == 8
assert len({c['id'] for c in cat}) == 8
for c in cat:
    for k in ('id','name','method','tagline','method_bn','tagline_bn','status'):
        assert isinstance(c[k], str) and c[k], (c, k)
    assert c['status'] in ('available','new')
    if c['image']:
        assert re.fullmatch(r'assets/games/[A-Za-z0-9_-]+\.(jpg|png|webp)', c['image']), c
        assert (B/c['image']).is_file(), c['image']
assert any(c['id']=='silver-palace' and 'Login' in c['method'] for c in cat)
assert 'price' not in json.dumps(cat).lower()

# Copy: no weak/unsupported claims
blob = (html + json.dumps(cat, ensure_ascii=False)).lower()
for bad in ('enquiry only','bangladesh first','pay securely','fast, trusted','placeholder art'):
    assert bad not in blob, bad

# CSP / no eager FB SDK; click-to-load embed only
assert 'connect.facebook.net' not in html and 'connect.facebook.net' not in js
assert 'customerchat' not in html.lower() and 'fb-root' not in html
assert "default-src 'none'" in html and 'unsafe-inline' not in html and 'unsafe-eval' not in html
assert 'plugins/page.php' in js and 'loadfb' in js  # only built in click handler
assert js.index('plugins/page.php') > js.index("getElementById('loadfb')")

# JS safety: validation, safe paths, storage guards, no injection sinks
for s in ('r.ok','validCatalog','safeImage','storageGet','storageSet','textContent','new URL'):
    assert s in js, s
assert 'innerHTML' not in js and 'eval(' not in js and 'document.write' not in js
assert 'localStorage.getItem' in js and 'try{' in js

# A11y / i18n / promo / no-JS
assert 'aria-pressed' in html and 'Switch language to Bangla' in html
assert html.count('data-bn=') >= 20, html.count('data-bn=')
assert 'role="region"' in html and 'id="promoCode"' in html and 'readonly' in html
assert 'id="welcomeOffer"' in html and 'https://wa.me/8801331222317?text=Hi%20Platinamo%2C%20I%20am%20a%20new%20customer.%20I%20want%20to%20order%20and%20use%20NEWCOMER10%20for%20BDT%2010%20discount.' in html
assert "document.visibilityState==='visible'" in js and 'userEngaged' in js
assert "document.addEventListener(event,markEngaged" in js and '},6000)' in js
assert 'promoCopy' in html and 'promoMsg' in html and 'm.me/platinamo' in html
assert '<noscript>' in html and 'Silver Palace' in html.split('<noscript>')[1]
assert 'prefers-reduced-motion' in css and 'min-height:44px' in css
assert '@media(max-width:520px)' in css and 'top:84px' in css  # float/promo no overlap

# Links allowlist
hrefs = re.findall(r'href="([^"]+)"', html)
allowed = ('https://wa.me/8801331222317','https://m.me/platinamo','https://www.facebook.com/platinamo',
 'https://www.instagram.com/platinamo','https://www.linkedin.com/company/platinamo/','https://x.com/platinamo',
 'https://platinamo.tumblr.com','https://discord.gg/VQxDTjzVsk','https://platinamo.com','https://platinamo.com/','feed.xml','./',
 'assets/storefront.css','https://wa.me/8801331222317?text=Hi%20Platinamo%2C%20I%20am%20a%20new%20customer.%20I%20want%20to%20order%20and%20use%20NEWCOMER10%20for%20BDT%2010%20discount.')
for h in hrefs: assert h in allowed, h
assert 'your trusted virtual companion' in html and 'NEWCOMER10' in html

# RSS: generator check, real hash, dates, enclosures, held item excluded
r = subprocess.run([sys.executable,'tools/generate_feed.py','--check','--now','2026-12-29T06:00:00Z'],
                   cwd=B, capture_output=True, text=True)
assert r.returncode == 0, r.stderr
feed = (B/'feed.xml').read_text(); sitemap = (B/'sitemap.xml').read_text()
assert 'new-year-2027' not in feed and 'new-year-2027' not in sitemap
held = [m for m in man if m['content_id']=='new-year-2027'][0]
assert held['publish_at'] == '2026-12-31T18:00:00Z' and held.get('status') == 'held'
items = ET.parse(B/'feed.xml').getroot().findall('./channel/item')
live = [m for m in man if m.get('status') != 'held']
assert len(items) == len(live) >= 1
for item, m in zip(items, live):
    assert item.findtext('link') == m['url']
    assert item.findtext('guid') == 'urn:platinamo:post:' + m['content_id']
    dt = parsedate_to_datetime(item.findtext('pubDate')); assert dt.year == 2026
    enc = item.find('enclosure'); f = B/m['image_path']
    assert enc.get('url') == 'https://platinamo.com/' + m['image_path']
    assert int(enc.get('length')) == f.stat().st_size and enc.get('type') == 'image/jpeg'
    assert hashlib.sha256(f.read_bytes()).hexdigest() == m['image_sha256']
ET.parse(B/'sitemap.xml')

# Generator rejects duplicates + escapes malicious text (fixture, in-memory)
sys.path.insert(0, str(B/'tools')); import generate_feed as g
from datetime import datetime, timezone
now = datetime(2026,12,29,tzinfo=timezone.utc)
dup = live + [dict(live[0])]
try:
    g.validate(dup, now); raise AssertionError('duplicate accepted')
except ValueError: pass
evil = [dict(live[0], content_id='evil-post', title='<script>alert(1)</script>')]
feed_evil, _ = g.render(g.validate(evil, now))
assert '<script>alert' not in feed_evil and '&lt;script&gt;' in feed_evil
# Round-2: logo size, held page absent, no Silver in feed, aliases/Bangla search, copy honesty
logo = B/'image/PLATINAMO_white.png'
assert logo.stat().st_size < 200_000, logo.stat().st_size
assert not (B/'posts/new-year-2027.html').exists(), 'held New Year page in deployable tree'
assert 'silver' not in feed.lower() and 'silver' not in sitemap.lower()
for c in cat:
    assert isinstance(c.get('aliases'), list) and c['aliases'], c
    assert any(any('\u0980' <= ch <= '\u09ff' for ch in a) for a in c['aliases']), c
for s_ in ('method_bn','tagline_bn','aliases','copyText','copyFail','msgCopied','Copy Messenger message'):
    assert s_ in js, s_
assert 'Copy failed' in js and 'কপি হয়নি' in js
# Distinct content_id, same image/hash must be rejected
same_img = [dict(live[0]), dict(live[0], content_id='another-post', url='https://platinamo.com/posts/another-post.html')]
try:
    g.validate(same_img, now); raise AssertionError('same image hash accepted for distinct content_id')
except ValueError as e:
    assert 'duplicate image hash' in str(e), e
docs = (B/'STOREFRONT_V1.md').read_text()
assert 'mhaephor' not in docs.lower()
for name in ('Genshin Impact','Honkai: Star Rail','Wuthering Waves','Zenless Zone Zero','Duet Night Abyss','Clash of Clans','Love and Deepspace','Silver Palace'):
    assert name in docs, name
print('OK', len(cat), 'categories,', len(items), 'feed item(s), held:', held['content_id'], 'logo', logo.stat().st_size)
