"""A small client for the TPcopier API (https://tpcopier.com/developers). Standard library only, Python 3.9 or newer."""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request


class ApiError(Exception):
    """An answer other than 2xx: .status is the HTTP code, .body the text the API sent."""

    def __init__(self, status, body):
        super().__init__(f"HTTP {status}: {body[:300]}")
        self.status, self.body = status, body


class TPcopier:
    def __init__(self, key=None, base="https://tpcopier.com"):
        self.key, self.base = key or os.environ["TPC_KEY"], base

    def call(self, method, path, body=None, tries=4, **query):
        """One request. Only a 429 (more than 120 calls a minute) is tried again: it was refused before anything happened.
        A lost connection is not, because an order may already have reached the broker."""
        url = f"{self.base}/api/v1{path}" + ("?" + urllib.parse.urlencode(query) if query else "")
        data = None if body is None else json.dumps(body).encode()
        for n in range(tries):
            req = urllib.request.Request(url, data, {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}, method=method)
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    return json.loads(r.read() or b"null")
            except urllib.error.HTTPError as e:
                if e.code != 429 or n == tries - 1:
                    raise ApiError(e.code, e.read().decode(errors="replace")) from None
                time.sleep(float(e.headers.get("Retry-After") or 2 ** (n + 1)))

    def accounts(self):
        return self.call("GET", "/hosting/accounts")

    def info(self, account):
        return self.call("GET", f"/hosting/accounts/{account}/account-information")

    def positions(self, account):
        return self.call("GET", f"/hosting/accounts/{account}/positions")

    def price(self, account, symbol):
        return self.call("GET", f"/hosting/accounts/{account}/symbols/{urllib.parse.quote(symbol, safe='')}/price")

    def trade(self, account, action, **fields):
        """action: ORDER_TYPE_BUY, POSITION_MODIFY, POSITION_CLOSE_ID ... The answer is MetaTrader's own: check its "ok"."""
        return self.call("POST", f"/hosting/accounts/{account}/trade", {"action": action, **fields})
