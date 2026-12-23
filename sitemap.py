"""Offline sitemap inspection and conversion; no network requests."""
import re
from urllib.parse import urlsplit, parse_qsl
from xml.parsers import expat
from xml.etree import ElementTree as ET
from datetime import date, datetime

SM = "http://www.sitemaps.org/schemas/sitemap/0.9"
ATOM = "http://www.w3.org/2005/Atom"
MAX_BYTES = 5 * 1024 * 1024
MAX_URLS = 50_000
ET.register_namespace("", SM)

def tag(ns, name):
    return f"{{{ns}}}{name}"

def url_origin(value):
    if not value or len(value) >= 2048 or re.search(r"[^\x21-\x7e]|[<>\x22{}|\\^\x60]", value):
        raise ValueError("Use an absolute, URL-encoded URL shorter than 2048 characters.")
    if re.search(r"%(?![0-9a-fA-F]{2})", value):
        raise ValueError("Malformed percent escape.")
    try:
        p = urlsplit(value)
        port = p.port
    except ValueError:
        raise ValueError("Malformed URL or port.") from None
    if p.scheme not in ("http", "https") or not p.hostname or p.username is not None or p.password is not None or "#" in value:
        raise ValueError("Use HTTP(S), without credentials or fragments.")
    if not re.fullmatch(r"[a-zA-Z0-9.-]+|[0-9a-fA-F:]+", p.hostname):
        raise ValueError("Use an ASCII or punycode hostname.")
    return (p.scheme, p.hostname.lower(), port if port is not None else (443 if p.scheme == "https" else 80))

def site_origin(value):
    origin = url_origin(value)
    p = urlsplit(value)
    if p.path not in ("", "/") or p.query or "?" in value:
        raise ValueError("Enter only your site origin, such as https://www.example.com.")
    return origin

def safe_xml(raw):
    parser = expat.ParserCreate()
    depth = 0
    def reject(*args):
        raise ValueError("DOCTYPE and external entities are disabled.")
    def start(*args):
        nonlocal depth
        depth += 1
        if depth > 64:
            raise ValueError("XML nesting exceeds safety limit.")
    def end(*args):
        nonlocal depth
        depth -= 1
    parser.StartDoctypeDeclHandler = reject
    parser.ExternalEntityRefHandler = reject
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    try:
        parser.Parse(raw, True)
        return ET.fromstring(raw)
    except (expat.ExpatError, ET.ParseError) as exc:
        raise ValueError(f"Invalid XML: {exc}") from None

def valid_lastmod(value):
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            date.fromisoformat(value)
        elif re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})", value):
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        else:
            return False
        return True
    except ValueError:
        return False

def inspect(raw: bytes, origin: str, mode="xml"):
    """Inspect one sitemap/index/Atom feed or a UTF-8 newline-separated URL file."""
    issues, urls, seen = [], [], set()
    kind = mode
    entries = 0
    def issue(level, code, message, row=None):
        issues.append({"severity":level,"code":code,"message":message,"entry":row})
    def result():
        return {"kind":kind,"entries":entries,"unique_urls":len(urls),"urls":urls,
                "errors":sum(x["severity"]=="error" for x in issues),
                "warnings":sum(x["severity"]=="warning" for x in issues),"issues":issues}
    try:
        expected = site_origin(origin)
        if not raw or len(raw) > MAX_BYTES:
            raise ValueError("Input must be nonempty and at most 5 MiB.")
        if mode == "list":
            rows = [(line.strip(), "") for line in raw.decode("utf-8-sig").splitlines() if line.strip()]
        elif mode == "xml":
            if raw.startswith((b"\xff\xfe", b"\xfe\xff", b"\x00")):
                raise ValueError("Supply UTF-8 XML.")
            decoded = raw.decode("utf-8-sig")
            if "\x00" in decoded:
                raise ValueError("Supply UTF-8 XML without null bytes.")
            declaration = re.match(r'<\?xml\s+[^?]*encoding\s*=\s*["\']([^"\']+)["\']', decoded, re.I)
            if declaration and declaration.group(1).lower() not in ("utf-8", "utf8"):
                raise ValueError("Supply UTF-8 XML with a matching encoding declaration.")
            root = safe_xml(raw)
            if root.tag in (tag(SM,"urlset"),tag(SM,"sitemapindex")):
                kind = "urlset" if root.tag.endswith("}urlset") else "sitemapindex"
                child = tag(SM,"url" if kind=="urlset" else "sitemap")
                rows = []
                for i, node in enumerate(root, 1):
                    if node.tag != child:
                        if node.tag.startswith("{"+SM+"}"):
                            issue("error","UNEXPECTED_ELEMENT","Unexpected sitemap element.",i)
                        continue
                    locs = node.findall(tag(SM,"loc"))
                    if len(locs) != 1 or (locs and len(locs[0])):
                        issue("error","LOC_COUNT","Entry must have exactly one plain loc element.",i)
                        rows.append(("", ""))
                    else:
                        mods = node.findall(tag(SM,"lastmod"))
                        if len(mods) > 1:
                            issue("warning","LASTMOD_COUNT","More than one lastmod element.",i)
                        rows.append((locs[0].text or "", mods[0].text or "" if mods else ""))
            elif root.tag == tag(ATOM,"feed"):
                kind = "atom"
                rows = []
                for i, entry in enumerate(root.findall(tag(ATOM,"entry")), 1):
                    links = [x.get("href","") for x in entry.findall(tag(ATOM,"link"))
                             if x.get("rel","alternate")=="alternate" and x.get("type","text/html")=="text/html"]
                    if len(links) != 1:
                        issue("error","ATOM_LINK","Expected one alternate HTML link; review this entry.",i)
                    rows.append((links[0] if len(links)==1 else "", ""))
                if any(x.get("rel")=="next" for x in root.findall(tag(ATOM,"link"))):
                    issue("warning","ATOM_NEXT","Feed has another page. This report covers only supplied entries.")
                issue("warning","ATOM_PARTIAL","A feed may omit posts or pages. Check completeness against your native sitemap.")
            else:
                raise ValueError("Expected a sitemap urlset, sitemapindex, or Atom feed with the standard namespace.")
        else:
            raise ValueError("Unknown input mode.")
    except (ValueError, UnicodeError) as exc:
        issue("error","INPUT",str(exc));return result()
    entries = len(rows)
    if not rows:
        issue("error","NO_ENTRIES","No entries were found.")
    if entries > MAX_URLS:
        issue("error","TOO_MANY","A sitemap or index may contain at most 50,000 entries.")
    for index, (url, mod) in enumerate(rows,1):
        if url != url.strip():
            issue("warning","WHITESPACE","Surrounding whitespace removed for inspection.",index)
            url = url.strip()
        try:
            actual = url_origin(url)
        except ValueError as exc:
            issue("error","INVALID_URL",str(exc),index);continue
        if actual != expected:
            issue("error","ORIGIN_MISMATCH","URL does not use the selected site's scheme, hostname and port.",index);continue
        if url in seen:
            issue("warning","DUPLICATE","Exact duplicate URL; retained only once.",index);continue
        seen.add(url)
        query = parse_qsl(urlsplit(url).query,keep_blank_values=True)
        if any(k=="m" and v in ("0","1") for k,v in query):
            issue("warning","MOBILE_VARIANT","Review Blogger mobile parameter; prefer the confirmed canonical URL.",index)
        if mod and not valid_lastmod(mod.strip()):
            issue("warning","LASTMOD","Invalid or unsupported lastmod value; verify the actual modification date.",index)
        urls.append(url)
    return result()

def generate(report):
    """Generate a basic URL-set sitemap only for an error-free non-index report."""
    if report["errors"] or report["kind"]=="sitemapindex" or not report["urls"]:
        raise ValueError("Resolve errors first, and supply a URL list, URL-set sitemap, or Atom feed (not an index).")
    root = ET.Element(tag(SM,"urlset"))
    for url in report["urls"]:
        ET.SubElement(ET.SubElement(root,tag(SM,"url")),tag(SM,"loc")).text = url
    ET.indent(root,space="  ")
    output = ET.tostring(root,encoding="utf-8",xml_declaration=True)+b"\n"
    if len(output)>50*1024*1024:
        raise ValueError("Generated sitemap exceeds the protocol size limit.")
    return output
