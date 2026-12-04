#!/usr/bin/env python3
"""Preview the site locally with the same security headers CloudFront sends.

Usage: python3 scripts/serve.py [port]
"""

import functools
import http.server
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEADERS = json.loads((ROOT / "infra/terraform/security_headers.json").read_text())


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Content-Security-Policy", HEADERS["content_security_policy"])
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", HEADERS["frame_options"])
        self.send_header("Referrer-Policy", HEADERS["referrer_policy"])
        self.send_header("Permissions-Policy", HEADERS["permissions_policy"])
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        if code != 404:
            return super().send_error(code, message, explain)
        body = (ROOT / "site/404.html").read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    handler = functools.partial(Handler, directory=str(ROOT / "site"))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        print(f"Serving on http://127.0.0.1:{port}")
        server.serve_forever()


if __name__ == "__main__":
    main()
