import hashlib, json, pathlib, re, subprocess, sys
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
B = pathlib.Path(__file__).resolve().parents[1]
home = (B/'index.html').read_text(); html = (B/'catalog.html').read_text(); js = (B/'assets/storefront-v4.js').read_text()
css = (B/'assets/storefront-v5.css').read_text()
cat = json.loads((B/'catalog-v3.json').read_text())
sys.path.insert(0, str(B/'tools')); from blog_sources import load_posts
man = load_posts(B)

# Catalog schema + approved art only
expected = ["Genshin Impact","Honkai: Star Rail","Zenless Zone Zero","Wuthering Waves","Mobile Legends","Solo Leveling","VALORANT","Love and Deepspace","Netflix","Spotify","YouTube","Crunchyroll","Discord","Duet Night Abyss","Honkai Impact","Steam","Clash of Clans","Clash Royale","Arknights","Call of Duty: Mobile","Neverness to Everness","Arknights: Endfield","Silver Palace"]
assert len(cat) == 23 and len({c['id'] for c in cat}) == 23
assert [c['name'] for c in cat] == expected
assert sum(c['group']=='games' for c in cat)==17
assert sum(c['group']=='subscriptions' for c in cat)==6
assert sum(c['status']=='enquiry' for c in cat)==15
for c in cat:
    for k in ('id','name','method','tagline','method_bn','tagline_bn','status','group','image'):
        assert isinstance(c[k], str) and c[k], (c, k)
    assert c['status'] in ('available','new','enquiry')
    assert re.fullmatch(r'assets/product-art/[a-z0-9-]+\.webp', c['image'])
    f = B/c['image']
    assert f.is_file() and f.stat().st_size < 200_000
    if f.suffix == '.svg':
        raw=f.read_text()
        ET.fromstring(raw)
        assert '<script' not in raw and 'href=' not in raw and 'foreignObject' not in raw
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
assert 'plugins/page.php' not in js and 'loadfb' not in js
assert 'Latest from Facebook' not in home and '<iframe' not in home

# JS safety: validation, safe paths, storage guards, no injection sinks
for s in ('r.ok','validCatalog','safeImage','textContent','new URL'):
    assert s in js, s
assert 'innerHTML' not in js and 'eval(' not in js and 'document.write' not in js
assert 'navigator.clipboard' not in js and 'document.execCommand' not in js

# Bilingual catalog, single welcome banner, direct contacts, no popup or missing images
assert 'aria-pressed' in html and 'Switch language to Bangla' in html
assert (html+home).count('data-bn=') >= 20
assert 'class="welcome-banner"' in home and 'id="welcomeOffer"' in home and 'NEWCOMER10' in home
assert 'id="promo"' not in html and 'Copy Messenger message' not in js
assert 'id="gameCards"' in html and 'id="subscriptionCards"' in html
assert 'data-filter="games"' in html and 'data-filter="subscriptions"' in html
assert '<noscript>' in html and all(name in html.split('<noscript>')[1] for name in expected)
assert 'prefers-reduced-motion' in css and 'min-height:44px' in css
assert 'top:auto;bottom:' in css and 'repeat(2,minmax(0,1fr))' in css
assert all(x not in html for x in ['>X @platinamo</a>','></svg>+8801331222317</a>','></svg>@platinamo</a>'])
assert 'https://m.me/platinamo' in js and 'waUrl(' in js

# Links allowlist
hrefs = re.findall(r'href="([^"]+)"', home+html)
allowed = ('https://wa.me/8801331222317','https://m.me/platinamo','https://www.facebook.com/platinamo',
 'https://www.instagram.com/platinamo','https://www.linkedin.com/company/platinamo/','https://x.com/platinamo',
 'https://platinamo.tumblr.com','https://discord.gg/VQxDTjzVsk','https://platinamo.com','https://platinamo.com/','feed.xml','./',
 'assets/storefront-v5.css','https://platinamo.com/catalog.html','/','/catalog.html','/#faq','#faq','/updates.html','https://wa.me/8801331222317?text=Hi%20Platinamo%2C%20I%20am%20a%20new%20customer.%20I%20want%20to%20order%20and%20use%20NEWCOMER10%20for%20BDT%2010%20discount.')
for h in hrefs: assert h in allowed or h in ('/posts/genshin-adventure-awaits.html','/catalog.html?group=subscriptions') or h in {'/catalog.html?q='+c['id'] for c in cat}, h
assert 'your trusted virtual companion' in html and 'NEWCOMER10' in home

# RSS: generator check, real hash, dates, enclosures, held item excluded
r = subprocess.run([sys.executable,'tools/generate_feed.py','--check',],
                   cwd=B, capture_output=True, text=True)
assert r.returncode == 0, r.stderr
feed = (B/'feed.xml').read_text(); sitemap = (B/'sitemap.xml').read_text()

held = [m for m in man if m['content_id']=='new-year-2027'][0]
if held.get('status')=='held': assert 'new-year-2027' not in feed and 'new-year-2027' not in sitemap
items = ET.parse(B/'feed.xml').getroot().findall('./channel/item')
from datetime import datetime, timezone
import mimetypes
now = datetime.now(timezone.utc)
live = sorted([m for m in man if m.get('status') != 'held' and datetime.fromisoformat(m['publish_at'].replace('Z','+00:00')) <= now],key=lambda m:datetime.fromisoformat(m['publish_at'].replace('Z','+00:00')),reverse=True)
assert len(items) == len(live) >= 1
for item, m in zip(items, live):
    assert item.findtext('link') == m['url']
    assert item.findtext('guid') == 'urn:platinamo:post:' + m['content_id']
    if m.get("published_at"):
        assert parsedate_to_datetime(item.findtext('pubDate')) == datetime.fromisoformat(m["published_at"].replace('Z','+00:00'))
    elif "published_at" in m or "published_date" in m:
        assert item.find('pubDate') is None
    else:
        assert parsedate_to_datetime(item.findtext('pubDate')) == datetime.fromisoformat(m['publish_at'].replace('Z','+00:00'))
    enc = item.find('enclosure'); f = B/m['image_path']
    assert enc.get('url') == 'https://platinamo.com/' + m['image_path']
    assert int(enc.get('length')) == f.stat().st_size and enc.get('type') == mimetypes.guess_type(f.name)[0]
    assert hashlib.sha256(f.read_bytes()).hexdigest() == m['image_sha256']
ET.parse(B/'sitemap.xml')

# Generator rejects duplicates + escapes malicious text (fixture, in-memory)
sys.path.insert(0, str(B/'tools')); import generate_feed as g
from datetime import datetime, timezone
now = datetime.now(timezone.utc)
dup = live + [dict(live[0])]
try:
    g.validate(dup, now); raise AssertionError('duplicate accepted')
except ValueError: pass
evil = [dict(live[0], content_id='evil-post', url='https://platinamo.com/posts/evil-post.html', title='<script>alert(1)</script>')]
try:
    g.validate(evil, now); raise AssertionError('raw HTML accepted')
except ValueError: pass
feed_evil, _ = g.render([(now, evil[0], B/evil[0]['image_path'])])
assert '<script>alert' not in feed_evil and '&lt;script&gt;' in feed_evil
# Round-2: logo size, held page absent, no Silver in feed, aliases/Bangla search, copy honesty
logo = B/'image/PLATINAMO_white.png'
assert logo.stat().st_size < 200_000, logo.stat().st_size
if held.get('status')=='held': assert not (B/'posts/new-year-2027.html').exists(), 'held New Year page in deployable tree'

for c in cat:
    assert isinstance(c.get('aliases'), list) and c['aliases'], c
    assert any(any('\u0980' <= ch <= '\u09ff' for ch in a) for a in c['aliases']), c
for s_ in ('method_bn','tagline_bn','aliases','data-filter','Confirm availability'):
    assert s_ in js, s_
# Distinct content_id, same image/hash must be rejected
same_img = [dict(live[0]), dict(live[0], content_id='another-post', url='https://platinamo.com/posts/another-post.html')]
try:
    g.validate(same_img, now); raise AssertionError('same image hash accepted for distinct content_id')
except ValueError as e:
    assert 'duplicate image hash' in str(e), e
docs = (B/'STOREFRONT_V1.md').read_text()
assert 'mhaephor' not in docs.lower()
assert '23 canonical categories' in docs and 'no automated social ingestion' in docs.lower()
assert 'Platinamo_Genshin_Adventure.jpg' in feed and 'assets/games/Genshin_Impact.jpg' not in feed
sources=json.loads((B/'product-art-sources.json').read_text())
assert len(sources)==23
for c in cat:
    src=sources[c['id']]; assert src['asset']==c['image'] and src['publisher'] and src['listing'].startswith('https://')
    assert hashlib.sha256((B/c['image']).read_bytes()).hexdigest()==src['sha256']
for path in ('index.html','catalog.html','updates.html'):
    page=(B/path).read_text()
    assert 'aria-current="page"' in page and 'Main navigation' in page and 'Latest from Facebook' not in page
    assert all(('href="/'+x+'"') in page for x in ('','catalog.html','#faq','updates.html'))
    assert 'assets/storefront-v4.js' in page and 'assets/storefront-v5.css' in page
    assert "frame-src" not in page
assert "NEWCOMER10" in home and 'id="faq"' in home and "campaign-art" in home
assert (B/"assets/brand/platinamo-cover.webp").stat().st_size < 150_000
assert "noindex" in (B/"help.html").read_text()
assert len(ET.parse(B/'sitemap.xml').getroot())==3+len(items)+len(g.game_archives(g.validate(man,now)))
assert (B/'updates.html').read_text().count('class="update-card"')==len(items)
assert 'summary_large_image' in (B/'posts/genshin-adventure-awaits.html').read_text()
assert 'All 23 categories' not in home and 'Browse all 23 categories' not in home
assert 'front-hero' in home and 'Platinamo_Genshin_Adventure.jpg' in home and 'front-contact' in home
assert 'services-showcase' in home and 'Showcase' not in home
for path in ('posts/genshin-adventure-awaits.html','posts/silver-palace-now-available.html'):
    post=(B/path).read_text()
    assert 'class="post-actions"' in post and 'class="post-contact"' in post and 'Main navigation' in post
    assert 'WhatsApp +880' not in post and 'Messenger @platinamo' not in post
    assert 'post-v1.css' in post and 'storefront-v5.css' in post
    assert 'href="/#faq"' in post and 'href="/updates.html"' in post
    assert '<script' not in post and '@@' not in post
assert 'repeat(2,minmax(0,1fr))' in (B/'assets/post-v1.css').read_text()
assert '&lt;script&gt;' in g.render_post(evil[0],now) and '<script>alert' not in g.render_post(evil[0],now)

# Editorial content-only contract: no arbitrary design fields or short blog bodies.
from copy import deepcopy
entry = next(m for m in live if m['content_id']=='genshin-adventure-awaits')
editorial_template=json.loads((B/'tools/blog-entry.template.json').read_text())
assert g.complete_post_fields(editorial_template) and editorial_template['status']=='held' and editorial_template['video'] is None
assert g.validate([editorial_template],now)==[]
for patch in ({'css':'body{display:none}'}, {'status':'draft'}, {'spoiler_level':'unknown'}, {'description':'x'*201}, {'related_product_ids':['not-in-catalog']}, {'sections':[{'heading':'Thin','paragraphs':['Short.']}]}, {'references':[{'label':'Bad','url':'javascript:alert(1)'}]}, {'url':'https://platinamo.com/posts/other.html'}):
    fixture=deepcopy(entry);fixture.update(patch)
    try:
        g.validate([fixture],now);raise AssertionError(('invalid post accepted',patch))
    except ValueError: pass
page = (B/'posts/genshin-adventure-awaits.html').read_text()
index = (B/'updates.html').read_text()
assert 'blog-v2.css' in page and 'blog-v2.css' in index and '/assets/blog-v2.js' in index
assert 'aria-label="Blog categories"' in index and 'id="journal-game-guides"' in index
archive=(B/'updates/genshin-impact.html').read_text()
assert 'aria-label="Browse by game"' in index and '/updates/genshin-impact.html' in index
assert 'Genshin Impact Journal' in archive and 'id="journal-game-guides"' in archive
assert 'https://platinamo.com/updates/genshin-impact.html' in archive and '/assets/blog-v2.css' in archive
assert 'blog-spoiler-warning' not in page
assert 'itemtype="https://schema.org/BlogPosting"' in page and 'itemprop="articleBody"' in page
assert 'How to enquire with Platinamo' in page and 'How to enquire with Platinamo' not in index
assert '/catalog.html?q=genshin-impact' in page and 'Read full article' in index
assert '<script' not in page and '<iframe' not in page
assert 'blog-page' not in home and 'blog-v1.css' not in html and 'blog-v2.css' not in html and 'blog-v2.js' not in home
assert all(x in (B/'assets/blog-v2.css').read_text() for x in ('.blog-page .float{display:none}', '@media(min-width:1320px)', 'grid-template-columns:minmax(0,1fr)'))
# Optional locked illustration schema, safe media and no arbitrary injection.
fixture = deepcopy(entry)
art = B/'assets/games/Genshin_Impact.jpg'
fig = {'image_path':'assets/games/Genshin_Impact.jpg','image_sha256':hashlib.sha256(art.read_bytes()).hexdigest(),'alt':'Illustration QA fixture','caption':'Sample illustration to validate the template.'}
fixture['sections'][0]['illustration']=fig
assert g.validate([fixture],now) and 'class="article-illustration"' in g.render_post(fixture,now)
for bad in ({**fig,'image_path':'../image/secret.png'}, {**fig,'image_sha256':'0'*64}, {**fig,'caption':'<script>alert(1)</script>'}, {**fig,'style':'position:fixed'}, {**fig,'image_path':entry['image_path'],'image_sha256':entry['image_sha256']}):
    wrong=deepcopy(fixture);wrong['sections'][0]['illustration']=bad
    try:
        g.validate([wrong],now);raise AssertionError('invalid illustration accepted')
    except ValueError: pass
assert '<details>' in index and 'id="game-search"' in index and 'id="game-links"' in index
assert 'Featured story' in index and 'blog-browse' not in home
# Optional YouTube: canonical ID and reference only; no eager iframe or third-party thumbnail.
video_fixture=deepcopy(entry)
video_fixture['video']={'youtube_id':'QAfixture01','title':'Synthetic QA video title','caption':'Synthetic QA caption, not a published video.'}
video_fixture['references'].append({'label':'Synthetic QA YouTube source','url':'https://www.youtube.com/watch?v=QAfixture01'})
assert g.complete_post_fields(video_fixture) and g.validate([video_fixture],now)
video_page=g.render_post(video_fixture,now)
assert 'data-youtube-id="QAfixture01"' in video_page and 'Play video on YouTube' in video_page
assert 'frame-src https://www.youtube-nocookie.com;' in video_page and "script-src 'self';" in video_page
assert '<iframe' not in video_page and 'assets/blog-video-v1.js' in video_page and 'assets/blog-video-v1.css' in video_page
assert 'https://www.youtube.com/watch?v=QAfixture01' in video_page and 'https://www.youtube-nocookie.com/embed/' not in video_page
assert 'blog-video' not in page and 'frame-src' not in page
assert g.render_post({**entry,'video':None},now)==g.render_post(entry,now)
for bad in ({'youtube_id':'bad'}, {**video_fixture['video'],'youtube_id':'https://evil.example/abc'}, {**video_fixture['video'],'youtube_id':'bad?id=0000'}, {**video_fixture['video'],'youtube_id':'QAfixture012'}, {**video_fixture['video'],'title':'<iframe src=x>'}, {**video_fixture['video'],'caption':'<script>alert(1)</script>'}, {**video_fixture['video'],'url':'https://evil.example/'}, ['QAfixture01']):
    wrong=deepcopy(video_fixture);wrong['video']=bad
    try:
        g.validate([wrong],now);raise AssertionError(('invalid video accepted',bad))
    except ValueError: pass
wrong=deepcopy(video_fixture);wrong['references']=entry['references']
try:
    g.validate([wrong],now);raise AssertionError('unreferenced video accepted')
except ValueError: pass
wrong=deepcopy(editorial_template);wrong['video']=video_fixture['video']
try:
    g.validate([wrong],now);raise AssertionError('held video accepted')
except ValueError: pass
embed_js=(B/'assets/blog-video-v1.js').read_text()
for forbidden in ('innerHTML','document.write','fetch(','youtube.com/embed','i.ytimg.com'):
    assert forbidden not in embed_js
assert "document.createElement('iframe')" in embed_js and "youtube-nocookie.com/embed/" in embed_js
assert "?autoplay=1&playsinline=1" in embed_js and "'autoplay; fullscreen; picture-in-picture'" in embed_js
assert 'innerHTML' not in (B/'assets/blog-v2.js').read_text()
print('OK', len(cat), 'categories,', len(items), 'feed item(s), held:', held['content_id'], 'logo', logo.stat().st_size)


# Explicit unknown publication must not masquerade as the legacy gate.
legacy_live = g.validate([entry], now)
blank = {**entry, "published_at": None, "website_published_at": None, "social_publications": []}
blank_live = g.validate([blank], now)
legacy_rss, legacy_sitemap = g.render(legacy_live)
blank_rss, blank_sitemap = g.render(blank_live)
assert ET.fromstring(legacy_rss).find('./channel/item/pubDate') is not None
assert ET.fromstring(blank_rss).find('./channel/item/pubDate') is None
assert legacy_sitemap == blank_sitemap
assert '<time datetime=' not in g.render_updates(blank_live)
assert 'itemprop="datePublished"' not in g.render_post(blank, now)
assert 'property="article:published_time"' not in g.render_post(blank, now)
dated = {**blank, "published_date": "2026-12-25"}
dated_live = g.validate([dated], now)
assert 'datetime="2026-12-25">25 Dec 2026</time>' in g.render_updates(dated_live)
assert 'itemprop="datePublished" datetime="2026-12-25">25 Dec 2026</time>' in g.render_post(dated, now)
assert 'property="article:published_time"' not in g.render_post(dated, now)
assert ET.fromstring(g.render(dated_live)[0]).find('./channel/item/pubDate') is None
for bad in ("2026-02-30", "2026-12-25T10:00:00Z", "2026-1-1", "2099-01-01", 5):
    try:
        g.validate([{**blank, "published_date": bad}], now)
        raise AssertionError(("invalid date accepted", bad))
    except ValueError: pass
try:
    g.validate([{**dated, "published_at": "2026-12-20T12:00:00Z"}], now)
    raise AssertionError("ambiguous original publication fields accepted")
except ValueError: pass
timed = {**entry, "published_at": "2026-12-20T18:45:29+06:00", "website_published_at": "2026-12-21T03:05:00Z", "social_publications": [
    {"platform":"instagram","url":"https://www.instagram.com/p/QAfixture1/","published_at":"2026-12-20T18:45:29+06:00"},
    {"platform":"facebook","url":"https://www.facebook.com/example/posts/QAfixture2","published_at":None}
]}
timed_live = g.validate([timed], now)
assert timed_live[0][0] == legacy_live[0][0]
assert "20 Dec 2026, 12:45 UTC" in g.render_updates(timed_live)
timed_page = g.render_post(timed, timed_live[0][0])
assert 'datetime="2026-12-20T12:45:29+00:00"' in timed_page
assert "Publication history" in timed_page and "21 Dec 2026, 03:05 UTC" in timed_page
assert "Time not verified" in timed_page and "Instagram" in timed_page
timed_rss = g.render(timed_live)[0]
assert "Sun, 20 Dec 2026 12:45:29 +0000" in timed_rss
assert 'urn:platinamo:post:'+entry["content_id"] in timed_rss
for bad in ("2026-12-20", "2026-12-20T12:45:29.123Z", "2026-12-20T12:45:29", "2026-02-30T12:45:29Z", "2026-12-20T12:45:29+01:60", "2026-12-20T12:45:29+14:30", "2099-01-01T00:00:00Z", 5):
    try:
        g.validate([{**entry, "published_at":bad}], now)
        raise AssertionError(("invalid actual timestamp accepted", bad))
    except ValueError: pass
for rows in (
    [timed["social_publications"][0], {**timed["social_publications"][0], "url":"https://instagram.com/p/QAfixture1"}],
    [{"platform":"facebook","url":"https://www.instagram.com/p/QAfixture1","published_at":None}],
    [{"platform":"instagram","url":"https://www.instagram.com/p/QAfixture1?token=secret","published_at":None}],
    [{"platform":"instagram","url":"https://user:pass@www.instagram.com/p/QAfixture1","published_at":None}],
    [{"platform":"instagram","url":"https://www.instagram.com/example","published_at":None}],
    [{"platform":"x","url":"https://x.com/example/status/123","published_at":"2099-01-01T00:00:00Z"}],
):
    try:
        g.validate([{**entry, "social_publications":rows}], now)
        raise AssertionError(("invalid social publication accepted", rows))
    except ValueError: pass
print("OK verified publication timestamp, timezone, RSS and social-permalink regression checks")
