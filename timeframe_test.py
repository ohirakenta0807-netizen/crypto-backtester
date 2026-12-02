"""Multi-timeframe check: does the SMA edge change with candle size?

Resamples the BTC/USD hourly series (Coinbase, 2026-06-03 to 2026-12-01 UTC,
4,345 hours) into 1h / 2h / 4h / 8h / 12h / 24h candles and runs, per
timeframe, under the same v1 conditions (virtual $100,000, 0.1% one-way fee,
signal at previous close, trade at next close, no look-ahead):
  A) same bar counts: SMA 10/50 and 20/60 bars
  B) same calendar horizon as the daily SMA 10/50: 10 days / 50 days
     expressed in bars of that timeframe
  C) buy-and-hold
Also reports the mean absolute per-bar move, to compare bar size against the
0.2% round-trip fee.
"""
import json
import pandas as pd

from backtest import run_backtest
from strategies import buy_and_hold, sma_cross

FEE = 0.001
CASH = 100_000.0

TIMEFRAMES = {  # label: (pandas rule, hours per bar)
    "1h": ("1h", 1),
    "2h": ("2h", 2),
    "4h": ("4h", 4),
    "8h": ("8h", 8),
    "12h": ("12h", 12),
    "24h": ("24h", 24),
}


def resample(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    d = df.set_index("date")
    out = d.resample(rule).agg({"open": "first", "high": "max", "low": "min",
                                "close": "last", "volume": "sum"})
    return out.dropna().reset_index()


def main():
    df = pd.read_csv("data/btc_usd_hourly.csv", parse_dates=["date"])
    print(f"source: {len(df)} hourly candles {df['date'].iloc[0]} to {df['date'].iloc[-1]}")

    results = {}
    for label, (rule, hours) in TIMEFRAMES.items():
        sub = resample(df, rule) if hours > 1 else df.copy()
        fast_days = max(2, round(10 * 24 / hours))   # 10 days in bars
        slow_days = max(3, round(50 * 24 / hours))   # 50 days in bars
        bar_ret = sub["close"].pct_change().abs().mean() * 100
        strategies = {
            "SMA 10/50 bars": sma_cross(sub, 10, 50),
            "SMA 20/60 bars": sma_cross(sub, 20, 60),
            f"SMA {fast_days}/{slow_days} (10d/50d)": sma_cross(sub, fast_days, slow_days),
            "Buy & hold": buy_and_hold(sub),
        }
        print(f"\n=== {label}: {len(sub)} bars, mean |bar move| {bar_ret:.2f}% "
              f"(round-trip fee 0.20%) ===")
        results[label] = {"bars": len(sub), "mean_abs_bar_move_pct": round(bar_ret, 3),
                          "strategies": {}}
        for name, pos in strategies.items():
            r = run_backtest(sub, pos, fee_rate=FEE, initial_cash=CASH)
            results[label]["strategies"][name] = {
                "total_return_pct": round(r["total_return_pct"], 2),
                "max_drawdown_pct": round(r["max_drawdown_pct"], 2),
                "trades": r["trades"], "closed_trades": r["closed_trades"],
                "win_rate_pct": round(r["win_rate_pct"], 1),
                "final_equity": round(r["final_equity"], 2),
            }
            print(f"  {name:<26} return {r['total_return_pct']:+7.1f}%  maxDD {r['max_drawdown_pct']:6.1f}%  "
                  f"trades {r['trades']:>3}  closed {r['closed_trades']:>3}  win {r['win_rate_pct']:4.1f}%")

    with open("results/timeframes_2026-12-02.json", "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("\nsaved results/timeframes_2026-12-02.json")


if __name__ == "__main__":
    main()
