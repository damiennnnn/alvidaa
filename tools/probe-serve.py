#!/usr/bin/env python3
"""Static file server + /api/probe POST capture for the browser deploy/
diagnostic pages in launcher/ (arm ladder, diag, hook pages).

Run from the repo root so launcher/ and pub/ resolve:

    python3 tools/probe-serve.py [port]     # default 8790

Pages reach the IPK at /pub/<name>.ipk and POST their capture to
/api/probe -> probe-report.json in the cwd (append-only, one JSON per
line). CORS * is set so the TV's browser origin does not matter. This is
the LAN-page lane only — no MQTT, no token state, safe to restart.
"""
import json
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_POST(self):
        if self.path.split("?")[0] != "/api/probe":
            self.send_error(404)
            return
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b"{}"
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            data = {"raw": raw.decode("utf-8", "replace")}
        with open("probe-report.json", "a") as f:
            f.write(json.dumps(data) + "\n")
        body = b'{"ok":true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8790
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
