"""Browser-only layout regression check. Requires Playwright and Chromium installed.
Run from project root: python tests/blog_browser_test.py. Screenshots are review artifacts only.
"""
import functools, http.server, pathlib, threading
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parents[1]
output = root / 'blog-review-screenshots'; output.mkdir(exist_ok=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server = http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
try:
    with sync_playwright() as p:
        browser=p.chromium.launch()
        for width,height in ((360,800),(390,844),(1440,1000)):
            page=browser.new_page(viewport={'width':width,'height':height})
            for path,kind in [('/updates.html','index'),('/updates/genshin-impact.html','game-archive'),('/posts/genshin-adventure-awaits.html','article')]:
                page.goto(base+path,wait_until='networkidle')
                assert page.locator('body').evaluate('(el)=>el.scrollWidth <= innerWidth+1'), (width,kind,'horizontal overflow')
                assert page.locator('img').evaluate_all('(images)=>images.every(i=>i.complete && i.naturalWidth>0)'), (width,kind,'image failure')
                if width<1320: assert not page.locator('.float').is_visible(),(width,kind,'overlaid contact buttons')
                else: assert page.locator('.float').is_visible(),(width,kind,'missing desktop contact buttons')
                if kind in ('index','game-archive'):
                    link=page.get_by_role('link',name='Read Your adventure awaits — Genshin Impact'); assert link.get_attribute('href')=='/posts/genshin-adventure-awaits.html'
                    assert page.locator('.blog-excerpt').count()>=1 and page.locator('.blog-body').count()==0
                    assert page.get_by_role('navigation',name='Blog categories').get_by_role('link',name='Game guides').get_attribute('href')=='#journal-game-guides'
                else:
                    assert page.locator('.blog-body section').count()>=3
                    assert page.locator('.blog-related a').get_attribute('href')=='/catalog.html?q=genshin-impact'
                    a,b=page.locator('.post-actions a').all(); wa=a.bounding_box();msg=b.bounding_box()
                    assert abs(wa['width']-msg['width'])<=1 and msg['x']-wa['x']-wa['width']>=8,(width,wa,msg)
                    assert 'wa.me/8801331222317' in a.get_attribute('href') and b.get_attribute('href')=='https://m.me/platinamo'
                page.screenshot(path=str(output/f'{kind}-{width}.png'),full_page=True)
            page.close()
        browser.close()
finally: server.shutdown()
print('Blog browser checks passed at 360, 390 and 1440px')
