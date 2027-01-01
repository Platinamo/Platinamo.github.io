"""Test the actual storefront using isolated intercepted catalog/HTML/art fixtures."""
import functools, http.server, json, os, pathlib, sys, threading
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"tools"))
from catalog_data import load, render_page
rows=load(root)
extra={**rows[0],"id":"qa-only-product","name":"QA Only Product","image":"assets/product-art/qa-only-product.webp","status":"enquiry","aliases":["qa-only"]}
fixture=rows+[extra]
page_html=render_page((root/"catalog.html").read_text(),fixture)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(**({"executable_path":os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}))
        for width,height in ((360,800),(1440,1000)):
            page=browser.new_page(viewport={"width":width,"height":height})
            page.goto(base+"/catalog.html")
            page.locator(".card").last.wait_for()
            assert page.locator(".card").count()==len(rows)
            assert page.locator("body").evaluate("(el)=>el.scrollWidth <= innerWidth+1")
            page.route("**/catalog-v3.json",lambda r:r.fulfill(json=fixture))
            page.route("**/qa-only-product.webp",lambda r:r.fulfill(path=str(root/rows[0]["image"]),content_type="image/webp"))
            page.goto(base+"/catalog.html?q=qa-only")
            card=page.locator(".card").first
            card.wait_for()
            assert card.locator("h3").inner_text()=="QA Only Product"
            assert card.locator("img").evaluate("(i)=>i.complete && i.naturalWidth>0")
            assert card.get_by_role("link",name="WhatsApp — QA Only Product").get_attribute("href").startswith("https://wa.me/8801331222317?")
            assert card.get_by_role("link",name="Messenger — QA Only Product").get_attribute("href")=="https://m.me/platinamo"
            assert page.locator("body").evaluate("(el)=>el.scrollWidth <= innerWidth+1")
            page.close()
            no_js=browser.new_page(java_script_enabled=False,viewport={"width":width,"height":height})
            no_js.route("**/catalog.html",lambda r:r.fulfill(body=page_html,content_type="text/html"))
            no_js.goto(base+"/catalog.html")
            assert no_js.locator("noscript li").count()==len(fixture)
            assert no_js.get_by_text("QA Only Product",exact=True).is_visible()
            no_js.close()
        browser.close()
finally:
    server.shutdown()
print("PASS: real catalog desktop/mobile and synthetic added item with search, art, contact and no-JS fallback")
