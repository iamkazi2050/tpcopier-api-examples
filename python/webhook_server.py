"""Receives TPcopier webhooks and checks that they are genuine. Run: TPC_WEBHOOK_SECRET=... python webhook_server.py [port]"""
import hashlib
import hmac
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def verified(secret, timestamp, signature, body, now=None):
    """body must be the raw bytes: JSON that was parsed and written again gives another signature."""
    if not (timestamp or "").isdigit() or abs((now or time.time()) - int(timestamp)) > 300:
        return False
    want = hmac.new(secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(want.encode(), (signature or "").encode())


class Hook(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 1_000_000))
        good = verified(os.environ["TPC_WEBHOOK_SECRET"], self.headers.get("X-AlgoDev-Timestamp"), self.headers.get("X-AlgoDev-Signature"), body)
        self.send_response(204 if good else 401)   # answer within 8 seconds, do slow work afterwards
        self.end_headers()
        if good:
            e = json.loads(body)
            print(e.get("ts"), e.get("event"), "account", e.get("account_id"), json.dumps(e.get("position") or {}), flush=True)


if __name__ == "__main__":
    ThreadingHTTPServer(("", int(sys.argv[1]) if len(sys.argv) > 1 else 8080), Hook).serve_forever()
