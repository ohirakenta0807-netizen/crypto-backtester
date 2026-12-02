"""Walk-forward check: SMA 10/50 and 20/60 (the two best from the 2026-11-28
parameter sweep) tested on four separate 180-day windows, BTC and ETH,
with no re-optimisation inside any window.

Method: positions are computed from the full daily series (SMA uses only
past closes, so no look-ahead). Each window is then run as a standalone
backtest starting from virtual $100,000 cash, 0.1% one-way fee, using
backtest.run_backtest on that window's slice. The first trade of a window
buys at the window's first close if the signal is already long.
Caveat: 10/50 and 20/60 were *selected* on the full 720-day period, so
this is not a fully out-of-sample test — it checks whether the edge is
spread across time or concentrated in one lucky stretch.
"""
import pandas as pd

from backtest import run_backtest
from strategies import buy_and_hold, sma_cross

FEE = 0.001
CASH = 100_000.0
WINDOWS = 4


def load(name):
    return pd.read_csv(f"data/{name}", parse_dates=["date"])


def main():
    rows = []
    for asset, fname in [("BTC", "btc_usd_daily.csv"), ("ETH", "eth_usd_daily.csv")]:
        df = load(fname)
        n = len(df)
        w = n // WINDOWS
        positions = {
            "SMA 10/50": sma_cross(df, 10, 50),
            "SMA 20/60": sma_cross(df, 20, 60),
            "Buy & hold": buy_and_hold(df),
        }
        for k in range(WINDOWS):
            sl = slice(k * w, (k + 1) * w if k < WINDOWS - 1 else n)
            sub = df.iloc[sl].reset_index(drop=True)
            start = sub["date"].iloc[0].date()
            end = sub["date"].iloc[-1].date()
            line = {"asset": asset, "window": k + 1, "period": f"{start} to {end}"}
            for name, pos in positions.items():
                r = run_backtest(sub, pos.iloc[sl].reset_index(drop=True),
                                 fee_rate=FEE, initial_cash=CASH)
                line[name] = (r["total_return_pct"], r["max_drawdown_pct"],
                              r["trades"], r["closed_trades"])
            rows.append(line)

    print(f"{'Asset':<5}{'W':<3}{'Period':<24}{'Strategy':<12}{'Return':>9}{'MaxDD':>9}{'Trades':>8}")
    for r in rows:
        for name in ["SMA 10/50", "SMA 20/60", "Buy & hold"]:
            ret, dd, tr, cl = r[name]
            print(f"{r['asset']:<5}{r['window']:<3}{r['period']:<24}{name:<12}"
                  f"{ret:>8.1f}%{dd:>8.1f}%{tr:>8}{cl:>4} closed")
        print()

    # Summary: how often each SMA beat buy-and-hold per window
    for name in ["SMA 10/50", "SMA 20/60"]:
        wins = sum(1 for r in rows if r[name][0] > r["Buy & hold"][0])
        pos = sum(1 for r in rows if r[name][0] > 0)
        print(f"{name}: beat buy-and-hold in {wins}/8 windows, positive in {pos}/8 windows")
    import json
    with open("results/walkforward_2026-11-29.json", "w") as f:
        json.dump([{**r, "period": str(r["period"]),
                    "SMA 10/50": list(r["SMA 10/50"]),
                    "SMA 20/60": list(r["SMA 20/60"]),
                    "Buy & hold": list(r["Buy & hold"])} for r in rows],
                  f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
