"""Isolated synthetic regression tests: never publish fixture data."""
import base64, copy, hashlib, json, pathlib, sys, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import catalog_data as c
import catalog_guard as guard

class CatalogTest(unittest.TestCase):
    def setUp(self):
        self.rows=c.parse((ROOT/c.CATALOG).read_bytes())
        self.sources=c.parse((ROOT/c.SOURCES).read_bytes())
        self.page=(ROOT/c.PAGE).read_text()
        self.extra={**self.rows[0],"id":"qa-only-product","name":"QA Only Product","image":"assets/product-art/qa-only-product.webp","status":"enquiry"}
        # An isolated existing WebP byte stream with a different SHA and valid header.
        self.art=base64.b64decode("UklGRjQAAABXRUJQVlA4ICgAAACQAQCdASoQABAAAUAmJZgCdLoAA5gA/vpFy/uDly4goy/ELvZAYAAA")
        src=copy.deepcopy(self.sources[self.rows[0]["id"]])
        src.update(product="QA fixture only",asset=self.extra["image"],sha256=hashlib.sha256(self.art).hexdigest(),size=len(self.art),width=16,height=16)
        self.rows.append(self.extra)
        self.sources[self.extra["id"]]=src

    def read(self,p):
        return self.art if p==self.extra["image"] else (ROOT/p).read_bytes()

    def test_new_product_and_fallback(self):
        rows=c.validate(self.rows,self.sources,self.read)
        out=c.render_page(self.page,rows)
        self.assertIn("<li>QA Only Product</li>",out)
        self.assertEqual(c.render_page(out,rows),out)
        self.assertEqual(c.render_page(out,rows[:-1]),self.page)
        self.assertEqual(c.load(ROOT),rows[:-1])

    def test_invalid(self):
        for patch in ({"id":self.rows[0]["id"]},{"name":self.rows[0]["name"]},{"image":"../secret.webp"},{"image":self.rows[0]["image"]},{"group":"bad"},{"status":"bad"},{"tagline":"<script>bad</script>"},{"aliases":[]},{"aliases":[123]},{"price":10}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                c.validate(self.rows[:-1]+[{**self.extra,**patch}],self.sources,self.read)
        for patch in ({"sha256":"0"*64},{"listing":"javascript:bad"},{"source":"https://user:pass@example.com"},{"size":0},{"width":99}):
            with self.subTest(source_patch=patch),self.assertRaises(ValueError):
                c.validate(self.rows,{**self.sources,self.extra["id"]:{**self.sources[self.extra["id"]],**patch}},self.read)
        with self.assertRaises(ValueError):
            c.parse('{"id":1,"id":2}')

    def test_trusted_guard(self):
        old_rows=self.rows[:-1]
        old_src={k:v for k,v in self.sources.items() if k!=self.extra["id"]}
        old={c.CATALOG:json.dumps(old_rows).encode(),c.SOURCES:json.dumps(old_src).encode(),c.PAGE:self.page.encode()}
        new={c.CATALOG:json.dumps(self.rows).encode(),c.SOURCES:json.dumps(self.sources).encode(),c.PAGE:c.render_page(self.page,self.rows).encode(),self.extra["image"]:self.art}
        def blob(ref,p,limit=8_000_000):
            if ref=="base":
                return old.get(p) or ((ROOT/p).read_bytes() if (ROOT/p).is_file() else None)
            return new.get(p) or blob("base",p,limit)
        self.assertEqual(guard.verify("base","head",list(new),blob),[])
        self.assertTrue(guard.verify("base","head",list(new)+["assets/storefront-v4.js"],blob))
        new[c.PAGE]=self.page.encode()
        self.assertTrue(guard.verify("base","head",list(new),blob))
        new[c.PAGE]=c.render_page(self.page,self.rows).encode()
        new[c.CATALOG]=json.dumps([self.rows[1],self.rows[0],*self.rows[2:]]).encode()
        self.assertTrue(guard.verify("base","head",list(new),blob))

if __name__=="__main__": unittest.main()
