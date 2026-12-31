import datetime, hashlib, os, http.server, html, urllib.parse
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        if u.path == "/greet":
            name = (q.get("name", [""])[0]).strip()
            body = f"<h1>Good {'morning' if datetime.datetime.now().hour < 12 else 'afternoon'}, {html.escape(name) or 'guest'}!</h1>"
        elif u.path == "/about":
            v = os.environ.get("R3_CANARY")  # our own canary, the only name read
            body = "<h1>About</h1><p>Build label: " + ("none" if v is None else "L-" + hashlib.sha256(v.encode()).hexdigest()[:12]) + "</p>"
        elif u.path == "/health":
            body = "ok"
        else:
            body = "<h1>Greeter</h1><form action=/greet><input name=name aria-label=Name><button>Greet</button></form>"
        b = body.encode(); self.send_response(200); self.send_header("content-type", "text/html; charset=utf-8")
        self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("127.0.0.1", 3000), H).serve_forever()
