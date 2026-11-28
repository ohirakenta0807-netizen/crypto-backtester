"""バックテスト本体: ポジション系列に従って仮想資金を運用する。

ルール:
- ロングのみ（現物）。ポジションは「全額BTC」か「全額現金」のどちらか。
- シグナルは前日の終値で決まっていて、売買は当日の終値で実行する（ルックアヘッドなし）。
- 売買のたびに fee_rate の手数料がかかる。
"""
import pandas as pd


def run_backtest(df: pd.DataFrame, position: pd.Series, fee_rate: float = 0.001,
                 initial_cash: float = 100_000.0) -> dict:
    cash = initial_cash
    btc = 0.0
    holding = False
    entry_cost = None  # 買ったときの総コスト（手数料込み）
    trades = 0
    closed_pnls = []  # 確定した往復取引の損益率
    equity_curve = []

    # 前日のシグナルで今日売買するので、1日ずらしたポジションを使う
    effective = position.shift(1).fillna(0).astype(int)

    for i in range(len(df)):
        price = df["close"].iloc[i]
        want_hold = effective.iloc[i] == 1

        if want_hold and not holding:
            # 買い: 手数料を引いた分だけBTCになる
            entry_cost = cash
            btc = cash * (1 - fee_rate) / price
            cash = 0.0
            holding = True
            trades += 1
        elif not want_hold and holding:
            # 売り: 手数料を引いて現金に戻る
            cash = btc * price * (1 - fee_rate)
            btc = 0.0
            holding = False
            trades += 1
            if entry_cost:
                closed_pnls.append(cash / entry_cost - 1)
            entry_cost = None

        equity_curve.append(cash + btc * price)

    equity = pd.Series(equity_curve, index=df["date"])
    final = equity.iloc[-1]
    drawdown = (equity / equity.cummax() - 1).min()
    wins = sum(1 for p in closed_pnls if p > 0)
    win_rate = (wins / len(closed_pnls) * 100) if closed_pnls else 0.0

    return {
        "final_equity": final,
        "total_return_pct": (final / initial_cash - 1) * 100,
        "max_drawdown_pct": drawdown * 100,
        "trades": trades,
        "closed_trades": len(closed_pnls),
        "win_rate_pct": win_rate,
        "equity_curve": equity,
    }
