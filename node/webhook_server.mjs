// Receives TPcopier webhooks and checks that they are genuine. Run: TPC_WEBHOOK_SECRET=... node webhook_server.mjs [port]
import crypto from 'node:crypto';
import http from 'node:http';
import { pathToFileURL } from 'node:url';

// body must be the raw Buffer: JSON that was parsed and written again gives another signature
export function verified(secret, timestamp, signature, body, now = Date.now() / 1000) {
  if (!/^\d+$/.test(timestamp || '') || Math.abs(now - Number(timestamp)) > 300) return false;
  const want = Buffer.from(crypto.createHmac('sha256', secret).update(timestamp + '.').update(body).digest('hex'));
  const got = Buffer.from(signature || '');
  return want.length === got.length && crypto.timingSafeEqual(want, got);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  http.createServer((req, res) => {
    const parts = [];
    req.on('data', d => parts.push(d)).on('end', () => {
      const body = Buffer.concat(parts);
      const good = verified(process.env.TPC_WEBHOOK_SECRET, req.headers['x-algodev-timestamp'], req.headers['x-algodev-signature'], body);
      res.writeHead(good ? 204 : 401).end();   // answer within 8 seconds, do slow work afterwards
      if (good) { const e = JSON.parse(body); console.log(e.ts, e.event, 'account', e.account_id, JSON.stringify(e.position || {})); }
    });
  }).listen(Number(process.argv[2]) || 8080);
}
