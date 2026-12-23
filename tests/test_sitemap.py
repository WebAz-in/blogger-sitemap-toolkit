import unittest
from pathlib import Path
from sitemap import inspect, generate, MAX_BYTES, url_origin
ROOT=Path(__file__).resolve().parents[1]
ORIGIN="https://www.example.com"
def example(name):
    return (ROOT/"examples"/name).read_bytes()
class Toolkit(unittest.TestCase):
    def test_sitemap(self):
        r=inspect(example("sitemap.xml"),ORIGIN)
        self.assertEqual((r["errors"],r["unique_urls"]), (0,2))
    def test_duplicates(self):
        r=inspect(example("urls.txt"),ORIGIN,"list")
        self.assertEqual((r["warnings"],r["unique_urls"]), (1,2))
    def test_index(self):
        r=inspect(example("index.xml"),ORIGIN)
        self.assertEqual(r["kind"],"sitemapindex")
        with self.assertRaises(ValueError): generate(r)
    def test_feed(self):
        r=inspect(example("feed.xml"),ORIGIN)
        self.assertEqual(r["unique_urls"],1)
        self.assertIn("ATOM_NEXT",[i["code"] for i in r["issues"]])
    def test_origin(self):
        for url in ("https://other.example.com/x","http://www.example.com/x","https://www.example.com:444/x"):
            self.assertEqual(inspect(url.encode(),ORIGIN,"list")["errors"],1)
    def test_invalid_urls(self):
        for url in ("/page","https://user@www.example.com/x","https://www.example.com/#x","https://www.example.com/a b","https://www.example.com/%ZZ"):
            with self.assertRaises(ValueError): url_origin(url)
    def test_xml_escape(self):
        r=inspect(b"https://www.example.com/?a=1&b=2",ORIGIN,"list")
        output=generate(r)
        self.assertIn(b"&amp;",output)
        self.assertEqual(inspect(output,ORIGIN)["urls"],r["urls"])
    def test_mobile(self):
        r=inspect(b"https://www.example.com/x?m=1",ORIGIN,"list")
        self.assertEqual(r["warnings"],1)
    def test_unsafe_xml(self):
        for data in (b'<!DOCTYPE x SYSTEM "https://example.com"><x/>',b'<x>',b'<urlset/>'):
            self.assertEqual(inspect(data,ORIGIN)["errors"],1)
    def test_limits(self):
        self.assertEqual(inspect(b"x"*(MAX_BYTES+1),ORIGIN)["errors"],1)
    def test_bad_lastmod(self):
        raw=example("sitemap.xml").replace(b"2026-12-01",b"2026-99-01")
        self.assertIn("LASTMOD",[i["code"] for i in inspect(raw,ORIGIN)["issues"]])
    def test_no_sitemap_for_bad_urls(self):
        with self.assertRaises(ValueError): generate(inspect(b"/relative",ORIGIN,"list"))
if __name__=="__main__": unittest.main()
