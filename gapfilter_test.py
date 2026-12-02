"""Gap (hysteresis) filter check: enter only when the fast SMA is clearly
above the slow SMA, to skip weak/noisy crosses.

Motivation (2026-12-02 conversation): the cooldown filter just tested
(results/cooldown_2026-12-02.json) barely changed anything, because after an
SMA-cross exit the next buy signal usually comes many bars later anyway —
the whipsaws are repeated crosses, not rapid re-entries. A gap filter attacks
the actual mechanism: a cross only counts when the separation is big enough
to be signal rather than noise.

Rule (stateful, no look-ahead): enter when sma_fast > sma_slow * (1 + thr);
once in, stay until sma_fast < sma_slow (plain cross down). Thresholds are
fractions of price: 0.2% / 0.5% / 1.0%.

Same data and conditions as timeframe_test.py: BTC/USD hourly (Coinbase,
2026-06-03 to 2026-12-01 UTC, 4,345 hours) resampled to 1h / 4h / 8h,
virtual $100,000, 0.1% one-way fee, signal at previous close, trade at next
close.
"""
import json
import pandas as pd

from backtest import run_backtest
from timeframe_test import resample

FEE = 0.001
CASH = 100_000.0
TIMEFRAMES = {"1h": ("1h", 1), "4h": ("4h", 4), "8h": ("8h", 8)}
THRESHOLDS = [0.0, 0.002, 0.005, 0.01]  # 0% = plain SMA cross


def sma_gap(df: pd.DataFrame, short: int, long: int, thr: float) -> pd.Series:
    """SMA cross with a gap threshold for entry; exit on plain cross down."""
    close = df["close"]
    sma_s = close.rolling(short).mean()
    sma_l = close.rolling(long).mean()
    position = pd.Series(0, index=df.index, dtype=int)
    holding = False
    for i in range(len(df)):
        if pd.isna(sma_l.iloc[i]):
            position.iloc[i] = 0
            continue
        if not holding and sma_s.iloc[i] > sma_l.iloc[i] * (1 + thr):
            holding = True
        elif holding and sma_s.iloc[i] < sma_l.iloc[i]:
            holding = False
        position.iloc[i] = 1 if holding else 0
    return position


def main():
    df = pd.read_csv("data/btc_usd_hourly.csv", parse_dates=["date"])
    print(f"source: {len(df)} hourly candles {df['date'].iloc[0]} to {df['date'].iloc[-1]}")

    results = {}
    for label, (rule, hours) in TIMEFRAMES.items():
        sub = resample(df, rule) if hours > 1 else df.copy()
        results[label] = {"bars": len(sub), "strategies": {}}
        print(f"\n=== {label}: {len(sub)} bars ===")
        for fast, slow in [(10, 50), (20, 60)]:
            for thr in THRESHOLDS:
                name = f"SMA {fast}/{slow} gap {thr * 100:.1f}%"
                r = run_backtest(sub, sma_gap(sub, fast, slow, thr), fee_rate=FEE, initial_cash=CASH)
                results[label]["strategies"][name] = {
                    "total_return_pct": round(r["total_return_pct"], 2),
                    "max_drawdown_pct": round(r["max_drawdown_pct"], 2),
                    "trades": r["trades"], "closed_trades": r["closed_trades"],
                    "win_rate_pct": round(r["win_rate_pct"], 1),
                    "final_equity": round(r["final_equity"], 2),
                }
                print(f"  {name:<24} return {r['total_return_pct']:+7.1f}%  maxDD {r['max_drawdown_pct']:6.1f}%  "
                      f"trades {r['trades']:>3}  closed {r['closed_trades']:>3}  win {r['win_rate_pct']:4.1f}%")

    with open("results/gapfilter_2026-12-02.json", "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("\nsaved results/gapfilter_2026-12-02.json")


if __name__ == "__main__":
    main()
