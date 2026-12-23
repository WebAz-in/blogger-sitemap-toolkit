# Blogger Sitemap Toolkit

Inspect Blogger sitemap files, sitemap indexes, Atom post feeds and URL lists locally. Generate a basic XML URL-set from reviewed URLs. Maintained for [WebAZ Blogger resources](https://www.webaz.in/).

## Why use it?

Blogger normally provides a sitemap already. Start by opening your site's `/sitemap.xml` on its canonical HTTPS hostname and checking the response. This toolkit is useful for verifying the saved XML or comparing a feed or curated URL list. It does **not** replace Blogger's native sitemap automatically, crawl your website, confirm live canonical tags or indexing, or send submissions to Google.

## 1. Run the local interface

Download this repository using Code → Download ZIP and extract it. Open a terminal in its folder using a maintained Python 3.10+ release.

```bash
python app.py
```

Open `http://127.0.0.1:8766` while the server is running. Enter your exact canonical origin, select the input type, paste or choose a file, and click Inspect. Use the fictional sample to try it without your own data. Download the JSON report or a basic XML sitemap if there are no errors. Ctrl+C stops the server.

No Python packages need installation. Inputs are processed locally, not uploaded to an outside service. Do not expose the local server to a network.

## 2. Obtain source files

- Save the response of your actual Blogger sitemap as UTF-8 XML. If it is a sitemap index, check each child sitemap separately; this tool does not automatically follow those URLs.
- You may also save your public Blogger posts Atom feed (commonly `/feeds/posts/default`). Feed availability depends on Blogger settings and redirects. Feed results can be paginated and omit pages; do not assume the saved feed is complete.
- Alternatively create a UTF-8 text file with one absolute URL per line.

Example:

```text
https://www.example.com/2026/12/hello.html
https://www.example.com/p/about.html
```

## 3. CLI and generation

```bash
python cli.py examples/sitemap.xml --origin https://www.example.com
python cli.py examples/index.xml --origin https://www.example.com
python cli.py examples/feed.xml --origin https://www.example.com
python cli.py examples/urls.txt --mode list --origin https://www.example.com --output my-sitemap.xml
```

Existing output files are never overwritten. Exit code 0 means no reported errors, 1 means input validation errors without generation, and 2 means file/usage/generation failure.

Generated XML looks like:

```xml
<?xml version='1.0' encoding='utf-8'?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://www.example.com/2026/12/hello.html</loc></url>
</urlset>
```

The generator XML-escapes URLs, removes exact duplicates, and refuses generation when errors are present or when the input is a sitemap index. It deliberately emits only loc elements and **does not preserve** lastmod, hreflang, video/image extensions, or other metadata. It never changes URL variants automatically. Review warnings first.

## 4. How to interpret the report

| Check | Meaning |
| --- | --- |
| INVALID_URL | Absolute HTTP(S) URL required; no fragments, credentials, or malformed percent escapes. |
| ORIGIN_MISMATCH | The URL differs from the selected origin. Correct the input if it is not the canonical origin. |
| DUPLICATE | Exact URL repeated. |
| MOBILE_VARIANT | Review Blogger's m parameter; do not strip it without verifying canonical URLs. |
| LASTMOD | Invalid or unsupported date/time format; accuracy of the date is not verified. |
| ATOM_NEXT / ATOM_PARTIAL | Feed may cover only a subset of content. |
| INPUT / LOC_COUNT | Invalid XML, unsupported input or missing/ambiguous loc. |

The protocol limits a sitemap to 50,000 URLs and 50 MiB uncompressed. This tool intentionally applies a smaller **5 MiB per input** limit. It checks basic URL syntax and same-origin membership, not every edge case of the URL or sitemap specifications.

## 5. Submit the existing sitemap

For Blogger, prefer its managed sitemap unless you have a concrete reason for a custom one. In Google Search Console select the appropriate verified property, open Sitemaps and submit the actual hosted sitemap URL. A downloaded file on your device is not a hosted sitemap. If hosting a custom XML file, serve it with valid XML and HTTPS on an appropriate URL you control; Blogger does not generally allow arbitrary root file uploads through its post editor. Do not paste XML markup into a Blogger post and assume it becomes a sitemap endpoint.

Submitting is a hint for discovery; it does not guarantee crawling, indexing, or ranking. Check Search Console for processing and coverage details.

## Development

```bash
python -m unittest discover -s tests -v
```

Core: [sitemap.py](sitemap.py). Terminal: [cli.py](cli.py). Local browser: [app.py](app.py) and [web/index.html](web/index.html). All samples in [examples/](examples/) are fictional.

## Further reading

- [Google Search Central: build and submit a sitemap](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap)
- [Sitemaps protocol](https://www.sitemaps.org/protocol.html)
- [Blogger feed settings](https://support.google.com/blogger/answer/9691230)
- [WebAZ](https://www.webaz.in/)
- [Blogger Theme Validator](https://github.com/WebAz-in/blogger-theme-validator)
- [Blogger PWA Toolkit](https://github.com/WebAz-in/blogger-pwa-toolkit)

MIT licensed. See [LICENSE](LICENSE) and [SECURITY.md](SECURITY.md).
