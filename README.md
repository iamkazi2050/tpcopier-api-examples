# TPcopier API examples (Python and Node.js)

Working examples for the [TPcopier API](https://tpcopier.com/developers). With it, your own code can read and trade MetaTrader 4 and 5 accounts that run in TPcopier's cloud, and get a signed webhook when a position opens or closes. You don't install MetaTrader and you don't need a VPS.

There are no packages to install. The Python files use the standard library, and the Node.js files use the built-in `fetch` and `crypto`.

| File | What it does |
|---|---|
| `python/tpcopier.py`, `node/tpcopier.mjs` | A small client: accounts, balance, positions, prices and every trade action |
| `python/webhook_server.py`, `node/webhook_server.mjs` | Receives webhooks and refuses anything TPcopier did not sign |
| `python/open_move_close.py` | Opens 0.01 lot, moves the stop to breakeven, closes the trade |
| `test.py` | Runs all of it against a fake server on your own computer |

## Get a key

1. Create a free account on [tpcopier.com](https://tpcopier.com/) and ask for access on the API page of the app.
2. Make a key there. It is shown once, so store it like a password.
3. Add a demo MetaTrader account and note its id. It is the `ACCOUNT_ID` below.

A read-only key can look but never trade. Use that kind for dashboards and reports.

## First run

```
export TPC_KEY=tpc_...
python python/open_move_close.py ACCOUNT_ID EURUSD
python python/open_move_close.py ACCOUNT_ID EURUSD --go
```

The first command only prints the balance and the price. The second one sends orders, so try it on a demo account.

The same thing from Node.js:

```js
import { TPcopier } from './node/tpcopier.mjs';

const api = new TPcopier();                       // reads TPC_KEY
const answer = await api.trade(ACCOUNT_ID, 'ORDER_TYPE_BUY',
  { symbol: 'EURUSD', volume: 0.01, stop_loss: 1.0750, take_profit: 1.0950 });
if (!answer.ok) console.log('refused:', answer.code_name);
```

## Webhooks

Save your address and a long random secret in the settings:

```
curl -X PATCH -H "Authorization: Bearer $TPC_KEY" -H "Content-Type: application/json" \
  -d '{"webhook_enabled":"1","webhook_url":"https://example.com/hook","webhook_secret":"a-long-random-secret"}' \
  https://tpcopier.com/api/v1/settings
```

Then start the receiver with the same secret:

```
TPC_WEBHOOK_SECRET=a-long-random-secret python python/webhook_server.py 8080
```

Each request has a timestamp and a signature in its headers. The signature is an HMAC-SHA256 of the timestamp, a dot and the raw body. Check it before you parse the JSON, because parsing and writing the JSON again changes the bytes. The [webhook guide](https://tpcopier.com/developers/webhooks) lists the events.

## Worth knowing before you trade with it

Look at `ok` in every answer. When the broker refuses an order, the answer is `ok: false` with MetaTrader's own code, for example 10016 for invalid stops or 10018 for a closed market.

A key gets 120 calls a minute. After that the API answers 429. Both clients wait and try again, since a 429 means nothing was done. They don't repeat an order after a lost connection, because it may already be at the broker. Read the positions first.

You can send the usual symbol name. Each account finds its own version of it, such as `XAUUSDc` or `GOLD`.

Keep the key on your server. In a web page or a mobile app, anyone can read it.

## Read more

- [Trading guide](https://tpcopier.com/developers/mt-trading): every action and field
- [MT4/MT5 copier guide](https://tpcopier.com/developers/mt-copier): copy one account to others
- [TradingView guide](https://tpcopier.com/developers/tradingview): send alerts to an account
- [MT5 API overview](https://tpcopier.com/mt5-api): what the service does and what it costs

TPcopier is made by [AlgoDevelop](https://algodevelop.com/). Trading is risky and these files are examples, so test on demo accounts first. The code is under the MIT licence.
