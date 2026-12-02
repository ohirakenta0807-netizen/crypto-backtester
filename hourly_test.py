"""1-hour timeframe check: SMA strategies on BTC hourly candles.

Data: BTC/USD hourly, Coinbase Exchange public candles, 2026-06-03 00:00 UTC
to 2026-12-01 00:00 UTC (4,345 hours, no gaps). Source differs from the
daily tests (Kraken) because Kraken OHLC returns at most ~720 hourly
candles (30 days) and Binance is geo-blocked (451) from this machine.
Conditions match v1: virtual $100,000, 0.1% one-way fee, signal from the
previous candle's close, trade at the next candle's close (no look-ahead).
Two readings of "same strategy on 1h":
  A) same bar counts: SMA 10/50 and 20/60 bars (10h/50h, 20h/60h)
  B) same calendar horizon: SMA 240/1200 and 480/1440 bars (10d/50d, 20d/60d)
Plus buy-and-hold, and a 4-window split of the hourly series.
"""
import json
import pandas as pd

from backtest import run_backtest
from strategies import buy_and_hold, sma_cross

FEE = 0.001
CASH = 100_000.0


def main():
    df = pd.read_csv("data/btc_usd_hourly.csv", parse_dates=["date"])
    print(f"data: {len(df)} hourly candles {df['date'].iloc[0]} to {df['date'].iloc[-1]}")
    print(f"price: start ${df['close'].iloc[0]:,.0f} end ${df['close'].iloc[-1]:,.0f} "
          f"({df['close'].iloc[-1]/df['close'].iloc[0]-1:+.1%})")
    strategies = {
        "SMA 10/50 bars": sma_cross(df, 10, 50),
        "SMA 20/60 bars": sma_cross(df, 20, 60),
        "SMA 240/1200 (10d/50d)": sma_cross(df, 240, 1200),
        "SMA 480/1440 (20d/60d)": sma_cross(df, 480, 1440),
        "Buy & hold": buy_and_hold(df),
    }
    full = {}
    for name, pos in strategies.items():
        r = run_backtest(df, pos, fee_rate=FEE, initial_cash=CASH)
        full[name] = r
        print(f"{name:<26} return {r['total_return_pct']:+7.1f}%  maxDD {r['max_drawdown_pct']:6.1f}%  "
              f"trades {r['trades']:>3}  closed {r['closed_trades']:>3}  win {r['win_rate_pct']:4.1f}%  "
              f"final ${r['final_equity']:,.0f}")

    # 4-window split (~45 days each), positions from the full series
    print("\n4-window split (each ~1,086 hours, standalone from $100,000):")
    n = len(df)
    w = n // 4
    windows = []
    for k in range(4):
        sl = slice(k * w, (k + 1) * w if k < 3 else n)
        sub = df.iloc[sl].reset_index(drop=True)
        line = {"window": k + 1,
                "period": f"{sub['date'].iloc[0].date()} to {sub['date'].iloc[-1].date()}"}
        print(f"--- window {k+1}: {line['period']}")
        for name, pos in strategies.items():
            r = run_backtest(sub, pos.iloc[sl].reset_index(drop=True),
                             fee_rate=FEE, initial_cash=CASH)
            line[name] = [round(r["total_return_pct"], 1), round(r["max_drawdown_pct"], 1),
                          r["trades"], r["closed_trades"]]
            print(f"    {name:<26} {r['total_return_pct']:+6.1f}%  DD {r['max_drawdown_pct']:6.1f}%  trades {r['trades']}")
        windows.append(line)

    with open("results/hourly_2026-12-01.json", "w") as f:
        json.dump({"full": {k: {"total_return_pct": round(v["total_return_pct"], 2),
                                "max_drawdown_pct": round(v["max_drawdown_pct"], 2),
                                "trades": v["trades"], "closed_trades": v["closed_trades"],
                                "win_rate_pct": round(v["win_rate_pct"], 1),
                                "final_equity": round(v["final_equity"], 2)}
                         for k, v in full.items()},
                   "windows": windows}, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
