"""Local-only browser interface for the sitemap engine."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import json
from sitemap import inspect, generate, MAX_BYTES
HOST="127.0.0.1"
PORT=8766
SITE=f"http://{HOST}:{PORT}"
ROOT=Path(__file__).resolve().parent

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,status,body,kind="application/json"):
        self.send_response(status)
        for k,v in {"Content-Type":kind,"Content-Length":str(len(body)),"Cache-Control":"no-store","Referrer-Policy":"no-referrer","X-Content-Type-Options":"nosniff","Content-Security-Policy":"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"}.items():
            self.send_header(k,v)
        self.end_headers();self.wfile.write(body)
    def error(self,status,msg):
        self.reply(status,json.dumps({"error":msg}).encode())
    def host_ok(self):
        return self.headers.get("Host")==f"{HOST}:{PORT}"
    def do_GET(self):
        if not self.host_ok(): return self.error(403,"Local host only")
        if self.path!="/": return self.error(404,"Not found")
        self.reply(200,(ROOT/"web"/"index.html").read_bytes(),"text/html; charset=utf-8")
    def do_POST(self):
        if not self.host_ok() or self.headers.get("Origin")!=SITE:
            return self.error(403,"Same-origin requests only")
        path=urlsplit(self.path)
        if path.path!="/inspect": return self.error(404,"Not found")
        if self.headers.get("Transfer-Encoding") or self.headers.get("Content-Type")!="application/octet-stream":
            return self.error(415,"Send a raw file")
        try:
            n=int(self.headers.get("Content-Length",""))
        except ValueError:
            return self.error(400,"Invalid content length")
        if not 0<=n<=MAX_BYTES:
            return self.error(413,"Input exceeds 5 MiB limit")
        args=parse_qs(path.query)
        report=inspect(self.rfile.read(n),args.get("origin",[""])[0],args.get("mode",["xml"])[0])
        try: report["xml"]=generate(report).decode("utf-8")
        except ValueError: report["xml"]=None
        self.reply(200,json.dumps(report).encode())
if __name__=="__main__":
    with HTTPServer((HOST,PORT),Handler) as server:
        print(f"Open {SITE} (Ctrl+C to stop)",flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
