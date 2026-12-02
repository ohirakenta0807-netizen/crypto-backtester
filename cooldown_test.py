"""Cooldown filter check: does suppressing re-entry for N bars after an exit
improve the SMA cross on short timeframes?

Motivation (2026-12-02 conversation): on 1h bars the SMA 10/50 made 126
trades and lost -12.1%, mostly fees + noise. The textbook fix is to filter
out low-quality trades instead of just trading less: here, after every exit,
ignore new buy signals for `cooldown` bars.

Same data and conditions as timeframe_test.py: BTC/USD hourly (Coinbase,
2026-06-03 to 2026-12-01 UTC, 4,345 hours) resampled to 1h / 4h / 8h,
virtual $100,000, 0.1% one-way fee, signal at previous close, trade at next
close, no look-ahead.
"""
import json
import pandas as pd

from backtest import run_backtest
from strategies import sma_cross
from timeframe_test import resample

FEE = 0.001
CASH = 100_000.0
TIMEFRAMES = {"1h": ("1h", 1), "4h": ("4h", 4), "8h": ("8h", 8)}
COOLDOWNS = [0, 5, 10]  # bars to wait after an exit before re-entering


def with_cooldown(pos: pd.Series, bars: int) -> pd.Series:
    """Suppress buy signals for `bars` bars after an exit (0 = no filter)."""
    if bars <= 0:
        return pos.copy()
    out = pos.copy()
    holding = False
    last_exit = -10 ** 9
    for i in range(len(pos)):
        p = int(pos.iloc[i])
        if p == 1 and not holding:
            if i - last_exit <= bars:
                out.iloc[i] = 0
            else:
                holding = True
        elif p == 0 and holding:
            holding = False
            last_exit = i
    return out


def main():
    df = pd.read_csv("data/btc_usd_hourly.csv", parse_dates=["date"])
    print(f"source: {len(df)} hourly candles {df['date'].iloc[0]} to {df['date'].iloc[-1]}")

    results = {}
    for label, (rule, hours) in TIMEFRAMES.items():
        sub = resample(df, rule) if hours > 1 else df.copy()
        results[label] = {"bars": len(sub), "strategies": {}}
        print(f"\n=== {label}: {len(sub)} bars ===")
        for fast, slow in [(10, 50), (20, 60)]:
            base = sma_cross(sub, fast, slow)
            for cd in COOLDOWNS:
                name = f"SMA {fast}/{slow} cooldown {cd} bars"
                r = run_backtest(sub, with_cooldown(base, cd), fee_rate=FEE, initial_cash=CASH)
                results[label]["strategies"][name] = {
                    "total_return_pct": round(r["total_return_pct"], 2),
                    "max_drawdown_pct": round(r["max_drawdown_pct"], 2),
                    "trades": r["trades"], "closed_trades": r["closed_trades"],
                    "win_rate_pct": round(r["win_rate_pct"], 1),
                    "final_equity": round(r["final_equity"], 2),
                }
                print(f"  {name:<32} return {r['total_return_pct']:+7.1f}%  maxDD {r['max_drawdown_pct']:6.1f}%  "
                      f"trades {r['trades']:>3}  closed {r['closed_trades']:>3}  win {r['win_rate_pct']:4.1f}%")

    with open("results/cooldown_2026-12-02.json", "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("\nsaved results/cooldown_2026-12-02.json")


if __name__ == "__main__":
    main()
