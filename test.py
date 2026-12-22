"""python test.py : runs both clients and both webhook checks against a small fake server. Needs no key and sends nothing out."""
import json, pathlib, shutil, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer
here = pathlib.Path(__file__).parent
sys.path.insert(0, str(here / "python"))
import open_move_close, tpcopier, webhook_server

seen, busy = [], []


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def answer(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        seen.append((self.command, self.path, self.headers["Authorization"], json.loads(body) if body else None))
        code, out = 200, {"ok": True, "code": 10009, "code_name": "TRADE_RETCODE_DONE", "order_id": 123456}
        if self.path.endswith("/positions") and not busy: busy.append(1); code, out = 429, {"detail": "slow down"}
        if "/NOPE/" in self.path: code, out = 404, {"detail": "no such symbol"}
        raw = json.dumps(out).encode()
        self.send_response(code); self.send_header("Retry-After", "0.01"); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    do_GET = do_POST = answer


srv = HTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_port}"; api = tpcopier.TPcopier("tpc_test", base)
api.positions(7); assert [s[1] for s in seen] == ["/api/v1/hosting/accounts/7/positions"] * 2, "a 429 is tried again"
assert api.trade(7, "ORDER_TYPE_BUY", symbol="EURUSD", volume=0.1)["ok"] and seen[-1] == ("POST", "/api/v1/hosting/accounts/7/trade", "Bearer tpc_test", {"action": "ORDER_TYPE_BUY", "symbol": "EURUSD", "volume": 0.1})
try: api.price(7, "NOPE"); raise SystemExit("404 must raise")
except tpcopier.ApiError as e: assert e.status == 404
n = len(seen); open_move_close.main(api, "7", "EURUSD", False); assert all(s[0] == "GET" for s in seen[n:]), "no order without --go"
n = len(seen); open_move_close.main(api, "7", "EURUSD", True); assert [s[3]["action"] for s in seen[n:] if s[0] == "POST"] == ["ORDER_TYPE_BUY", "POSITION_BREAKEVEN", "POSITION_CLOSE_ID"]
import hashlib, hmac
body, ts = '{"event":"position.opened","note":"é"}'.encode(), str(int(time.time())); sig = hmac.new(b"s3cret", ts.encode() + b"." + body, hashlib.sha256).hexdigest()
v = webhook_server.verified
assert v("s3cret", ts, sig, body) and not v("other", ts, sig, body) and not v("s3cret", ts, sig, body + b" ") and not v("s3cret", ts, None, body) and not v("s3cret", ts, sig, body, time.time() + 301) and not v("s3cret", None, sig, body)
if shutil.which("node"):
    js = f"""import {{ TPcopier }} from './node/tpcopier.mjs'; import {{ verified as v }} from './node/webhook_server.mjs';
const b = Buffer.from({json.dumps(body.decode())}), t = '{ts}', s = '{sig}', api = new TPcopier('tpc_test', '{base}');
const a = await api.trade(7, 'ORDER_TYPE_BUY', {{ symbol: 'EURUSD', volume: 0.1 }}); let e; try {{ await api.price(7, 'NOPE'); }} catch (x) {{ e = x.status; }}
console.log(JSON.stringify([a.ok, e, v('s3cret', t, s, b), v('other', t, s, b), v('s3cret', t, s, b, Date.now() / 1000 + 301), v('s3cret', t, undefined, b)]));"""
    out = subprocess.run(["node", "--input-type=module", "-e", js], cwd=here, capture_output=True, text=True, timeout=60)
    assert json.loads(out.stdout or "null") == [True, 404, True, False, False, False], out.stdout + out.stderr
print("all checks passed", "(Python and Node.js)" if shutil.which("node") else "(Python; Node.js not found)")
