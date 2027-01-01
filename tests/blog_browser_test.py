"""Browser-only layout regression check. Requires Playwright and Chromium installed.
Run from project root: python tests/blog_browser_test.py. Screenshots are review artifacts only.
"""
import functools, http.server, pathlib, threading, sys, json, copy
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parents[1]
output = root / 'blog-review-screenshots'; output.mkdir(exist_ok=True)
# Render a local, labeled crowded-archive fixture; never commit or publish it.
sys.path.insert(0,str(root/'tools')); import generate_feed as g
now=datetime.now(timezone.utc)
actual=g.validate(g.load_posts(root),now)
fixture=list(actual)
for i,(game,category,image) in enumerate([('honkai-star-rail','Character profiles','Honkai_Star_Rail.jpg'),('wuthering-waves','World & regions','Genshin_Impact.jpg'),('genshin-impact','Lore & stories','Genshin_Impact.jpg'),('valorant','Game guides','Valorant_Bangladesh.jpg'),('mobile-legends','Gameplay & mechanics','Mobile_Legends.jpg'),('genshin-impact','Game guides','Genshin_Impact.jpg')]):
    row=copy.deepcopy(actual[0][1]); row.update(content_id=f'qa-sample-{i}',url=f'https://platinamo.com/posts/qa-sample-{i}.html',title=f'QA SAMPLE {i+1} — layout test only',description='Synthetic layout fixture, not an actual published article.',related_product_ids=[game],category=category,image_path='assets/games/'+image,image_alt='QA fixture, not editorial artwork')
    fixture.append((now,row,root/row['image_path']))
fixture_html=root/'tests'/'__blog_layout_qa_only.html'
fixture_html.write_text(g.render_updates(fixture))
# Synthetic ID is deliberately not loaded from the real network; use a local Playwright route fixture.
video_fixture=copy.deepcopy(actual[0][1])
video_fixture['video']={'youtube_id':'QAfixture01','title':'Synthetic QA video title','caption':'Synthetic QA caption, not a published video.'}
video_fixture['references'].append({'label':'Synthetic QA YouTube source','url':'https://www.youtube.com/watch?v=QAfixture01'})
video_html=root/'tests'/'__blog_video_qa_only.html'
video_html.write_text(g.render_post(video_fixture,actual[0][0]))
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
                assert page.locator('img').evaluate_all('(images)=>images.every(i=>i.complete ? i.naturalWidth>0 : i.loading==="lazy")'), (width,kind,'image failure')
                if width<1320: assert not page.locator('.float').is_visible(),(width,kind,'overlaid contact buttons')
                else: assert page.locator('.float').is_visible(),(width,kind,'missing desktop contact buttons')
                if kind in ('index','game-archive'):
                    link=page.get_by_role('link',name='Read Your adventure awaits — Genshin Impact'); assert link.get_attribute('href')=='/posts/genshin-adventure-awaits.html'
                    assert page.locator('.blog-excerpt').count()>=1 and page.locator('.blog-body').count()==0
                    cat_nav=page.get_by_role('navigation',name='Blog categories')
                    assert cat_nav.locator('a[href="#journal-game-guides"]').get_attribute('href')=='#journal-game-guides'
                    games=page.get_by_role('navigation',name='Browse by game')
                    assert not games.locator('details').evaluate('(el)=>el.open')
                    games.locator('summary').click()
                    search=page.get_by_role('searchbox',name='Search published games')
                    search.fill('genshin')
                    assert games.get_by_role('link',name='Genshin Impact').is_visible()
                    assert not games.get_by_role('link',name='All games & updates').is_visible()
                    search.fill('no-match-test')
                    assert page.locator('#game-search-empty').is_visible()
                    search.fill('')
                    page.screenshot(path=str(output/f'{kind}-selector-{width}.png'),full_page=True)
                    games.locator('summary').click()
                else:
                    assert page.locator('.blog-body section').count()>=3
                    assert page.locator('.blog-related a').get_attribute('href')=='/catalog.html?q=genshin-impact'
                    a,b=page.locator('.post-actions a').all(); wa=a.bounding_box();msg=b.bounding_box()
                    assert abs(wa['width']-msg['width'])<=1 and msg['x']-wa['x']-wa['width']>=8,(width,wa,msg)
                    assert 'wa.me/8801331222317' in a.get_attribute('href') and b.get_attribute('href')=='https://m.me/platinamo'
                page.screenshot(path=str(output/f'{kind}-{width}.png'),full_page=True)
            # Verify scaling and game search with more than one game and multiple article cards.
            page.goto(base+'/tests/__blog_layout_qa_only.html',wait_until='networkidle')
            assert page.locator('body').evaluate('(el)=>el.scrollWidth <= innerWidth+1')
            assert page.locator('.update-card').count()==len(fixture)
            game_nav=page.get_by_role('navigation',name='Browse by game'); game_nav.locator('summary').click()
            search=page.get_by_role('searchbox',name='Search published games'); search.fill('wuthering')
            assert game_nav.get_by_role('link',name='Wuthering Waves').is_visible()
            assert not game_nav.get_by_role('link',name='Genshin Impact').is_visible()
            search.fill('');game_nav.locator('summary').click()
            page.screenshot(path=str(output/f'QA-fixture-many-articles-{width}.png'),full_page=True)
            # No network to any YouTube origin before explicit activation; intercept the synthetic player.
            external=[]
            target='https://www.youtube-nocookie.com/embed/QAfixture01?autoplay=1&playsinline=1'
            page.on('request',lambda request:external.append(request.url) if not request.url.startswith(base+'/') else None)
            def intercept(route):
                if route.request.url.startswith(base+'/'):
                    route.continue_()
                elif route.request.url==target:
                    route.fulfill(status=200,content_type='text/html',body='<html><head><link rel="icon" href="data:,"></head><body>QA player placeholder only</body></html>')
                else:
                    route.abort()
            page.route('**/*',intercept)
            page.goto(base+'/tests/__blog_video_qa_only.html',wait_until='networkidle')
            assert page.locator('iframe').count()==0 and external==[]
            assert page.locator('body').evaluate('(el)=>el.scrollWidth <= innerWidth+1')
            fallback=page.get_by_role('link',name='Watch on YouTube')
            assert fallback.get_attribute('href')=='https://www.youtube.com/watch?v=QAfixture01'
            button=page.get_by_role('button',name='Play video on YouTube')
            button.scroll_into_view_if_needed()
            page.screenshot(path=str(output/f'QA-video-before-{width}.png'),full_page=True)
            button.focus()
            with page.expect_request(target,timeout=10000):
                button.press('Enter')
                player=page.locator('.blog-video-stage iframe')
                player.wait_for(state='visible')
                player.scroll_into_view_if_needed()
            page.wait_for_load_state('networkidle')
            assert player.get_attribute('src')==target
            assert 'autoplay' in player.get_attribute('allow').split('; ')
            assert player.get_attribute('title')=='Synthetic QA video title'
            assert external==[target], (width,external)
            assert page.locator('body').evaluate('(el)=>el.scrollWidth <= innerWidth+1')
            assert player.bounding_box()['width']<=width
            assert fallback.is_visible()
            page.screenshot(path=str(output/f'QA-video-after-{width}.png'),full_page=True)
            page.close()
        no_script=browser.new_page(java_script_enabled=False,viewport={'width':360,'height':800})
        no_script.goto(base+'/tests/__blog_video_qa_only.html',wait_until='networkidle')
        assert no_script.locator('iframe').count()==0
        assert not no_script.locator('.blog-video-load').is_visible()
        assert no_script.get_by_role('link',name='Watch on YouTube').get_attribute('href')=='https://www.youtube.com/watch?v=QAfixture01'
        assert no_script.locator('body').evaluate('(el)=>el.scrollWidth <= innerWidth+1')
        no_script.close()
        browser.close()
finally:
    server.shutdown()
    fixture_html.unlink(missing_ok=True)
    video_html.unlink(missing_ok=True)
print('Blog browser checks passed at 360, 390 and 1440px')
