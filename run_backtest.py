"""3つの戦略をバックテストして比較するメインスクリプト。

使い方: python3 run_backtest.py
結果は画面に表示され、results/ にCSVとグラフが保存される。
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from fetch_data import fetch_daily_candles
from strategies import buy_and_hold, rsi_reversion, sma_cross
from backtest import run_backtest

INITIAL_CASH = 100_000.0
FEE_RATE = 0.001  # 売買手数料 0.1%（片道）


def main():
    df = fetch_daily_candles()
    print(f"データ: BTC/USD 日足 {len(df)}日分 "
          f"({df['date'].iloc[0].date()} 〜 {df['date'].iloc[-1].date()})")
    print(f"初期資金: ${INITIAL_CASH:,.0f}（仮想） / 手数料: 片道{FEE_RATE * 100:.1f}%\n")

    strategies = {
        "SMAクロス (25/75)": sma_cross(df),
        "RSI逆張り (30/70)": rsi_reversion(df),
        "買い持ち (基準)": buy_and_hold(df),
    }

    results = {}
    for name, pos in strategies.items():
        results[name] = run_backtest(df, pos, fee_rate=FEE_RATE, initial_cash=INITIAL_CASH)

    # サマリー表示
    header = f"{'戦略':<18}{'最終資産':>14}{'リターン':>10}{'最大DD':>9}{'売買':>6}{'勝率':>8}"
    print(header)
    print("-" * len(header))
    for name, r in results.items():
        print(f"{name:<18}${r['final_equity']:>12,.0f}{r['total_return_pct']:>9.1f}%"
              f"{r['max_drawdown_pct']:>8.1f}%{r['trades']:>6}回{r['win_rate_pct']:>7.1f}%")

    # 結果を保存
    os.makedirs("results", exist_ok=True)
    curves = {name: r["equity_curve"] for name, r in results.items()}
    import pandas as pd
    pd.DataFrame(curves).to_csv("results/equity_curve.csv")

    plt.figure(figsize=(10, 5))
    en_labels = {"SMAクロス (25/75)": "SMA cross (25/75)",
                 "RSI逆張り (30/70)": "RSI reversion (30/70)",
                 "買い持ち (基準)": "Buy & hold"}
    for name, curve in curves.items():
        plt.plot(curve.index, curve.values, label=en_labels.get(name, name))
    plt.title("Equity curve (BTC/USD daily, start $100,000)")
    plt.ylabel("USD")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig("results/chart.png", dpi=120)
    print("\n保存しました: results/equity_curve.csv, results/chart.png")


if __name__ == "__main__":
    main()
