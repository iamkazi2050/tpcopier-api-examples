"""Opens 0.01 lot, moves the stop to breakeven and closes it again. Use a DEMO account.
Run: TPC_KEY=... python open_move_close.py ACCOUNT_ID EURUSD        (shows balance and price only)
     TPC_KEY=... python open_move_close.py ACCOUNT_ID EURUSD --go   (sends the orders)"""
import sys

from tpcopier import TPcopier


def main(api, account, symbol, go):
    print("account", api.info(account))
    print("price  ", api.price(account, symbol))
    if not go:
        return print("Nothing sent. Add --go to trade 0.01 lot on this account.")
    a = api.trade(account, "ORDER_TYPE_BUY", symbol=symbol, volume=0.01, comment="api example")
    if not a.get("ok"):
        return print("refused by the broker:", a.get("code"), a.get("code_name"), a.get("message"))
    position = a["order_id"]   # on a hedging account the position carries the number of the order that opened it
    for action in ("POSITION_BREAKEVEN", "POSITION_CLOSE_ID"):
        a = api.trade(account, action, position_id=position)
        print(action, "ok" if a.get("ok") else f"refused: {a.get('code_name')}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(TPcopier(), sys.argv[1], sys.argv[2], "--go" in sys.argv)
