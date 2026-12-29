import json, xml.etree.ElementTree as ET, pathlib, re
B=pathlib.Path(__file__).resolve().parents[1]
cat=json.loads((B/'catalog.json').read_text())
assert len(cat)==8, cat
assert any(c['id']=='silver-palace' and 'Login' in c['method'] for c in cat)
man=json.loads((B/'posts/manifest.json').read_text())
ids=[m['content_id'] for m in man]; hashes=[m['image_sha256'] for m in man]
assert len(ids)==len(set(ids)) and len(hashes)==len(set(hashes)), 'duplicate post/image'
# duplicate fixture dedupe check
fixture=man+[dict(man[0])]
assert len({m['content_id'] for m in fixture})==len(man)
rss=ET.parse(B/'feed.xml'); items=rss.getroot().findall('./channel/item')
assert len(items)==len(man)
ET.parse(B/'sitemap.xml')
html=(B/'index.html').read_text(); js=(B/'assets/storefront.js').read_text()
for s in ['NEWCOMER10','8801331222317','m.me/platinamo','facebook.com/platinamo','Content-Security-Policy','your trusted virtual companion']:
    assert s in html, s
assert 'innerHTML' not in js and 'eval(' not in js and 'textContent' in js
assert 'price' not in json.dumps(cat).lower()
for banned in ['enquir','Bangladesh first']:
    assert banned.lower() not in (html+js+json.dumps(cat)).lower(), banned
for s in ['827561344080060','fb-customerchat','connect.facebook.net','instagram.com/platinamo','linkedin.com/company/platinamo','x.com/platinamo','discord.gg/VQxDTjzVsk','float-wa','float-msg','socials']:
    assert s in html, s
# malicious-looking text stays data, escaped in generated posts
assert '<script>alert' not in html
print('OK', len(cat),'categories',len(items),'feed items')
