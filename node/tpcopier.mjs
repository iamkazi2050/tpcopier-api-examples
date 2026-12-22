// A small client for the TPcopier API (https://tpcopier.com/developers). No packages, Node.js 18 or newer.
const sleep = ms => new Promise(r => setTimeout(r, ms));

export class TPcopier {
  constructor(key = process.env.TPC_KEY, base = 'https://tpcopier.com') { this.key = key; this.base = base; }

  // Only a 429 is tried again: it was refused before anything happened. A lost connection is not, an order may already be at the broker.
  async call(method, path, body, tries = 4) {
    for (let n = 0; ; n++) {
      const r = await fetch(`${this.base}/api/v1${path}`, {
        method, headers: { Authorization: `Bearer ${this.key}`, 'Content-Type': 'application/json' },
        body: body === undefined ? undefined : JSON.stringify(body)
      });
      const text = await r.text();
      if (r.ok) return text ? JSON.parse(text) : null;
      if (r.status !== 429 || n === tries - 1) throw Object.assign(new Error(`HTTP ${r.status}: ${text.slice(0, 300)}`), { status: r.status });
      await sleep(1000 * (Number(r.headers.get('retry-after')) || 2 ** (n + 1)));
    }
  }

  accounts() { return this.call('GET', '/hosting/accounts'); }
  info(account) { return this.call('GET', `/hosting/accounts/${account}/account-information`); }
  positions(account) { return this.call('GET', `/hosting/accounts/${account}/positions`); }
  price(account, symbol) { return this.call('GET', `/hosting/accounts/${account}/symbols/${encodeURIComponent(symbol)}/price`); }
  trade(account, action, fields = {}) { return this.call('POST', `/hosting/accounts/${account}/trade`, { action, ...fields }); }
}
