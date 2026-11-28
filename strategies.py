"""売買戦略: その日の終値までを見て「翌日どうするか」を決めるシグナルを返す。

戻り値はポジション系列（1 = BTCを持つ, 0 = 現金で待つ）。
シグナルは当日の終値で判断し、実際の売買は翌日に行う（backtest.py側で1日ずらす）。
未来のデータは使わない（ルックアヘッドなし）。
"""
import pandas as pd


def buy_and_hold(df: pd.DataFrame) -> pd.Series:
    """ずっと持ち続ける（比較用の基準）。"""
    return pd.Series(1, index=df.index, dtype=int)


def sma_cross(df: pd.DataFrame, short: int = 25, long: int = 75) -> pd.Series:
    """移動平均クロス: 短期線が長期線より上ならBTC、下なら現金。"""
    close = df["close"]
    sma_s = close.rolling(short).mean()
    sma_l = close.rolling(long).mean()
    position = (sma_s > sma_l).astype(int)
    # 長期線が計算できない序盤は現金で待つ
    position[sma_l.isna()] = 0
    return position


def _rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """RSI（Wilder方式）。"""
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def rsi_reversion(df: pd.DataFrame, period: int = 14, buy_below: float = 30, sell_above: float = 70) -> pd.Series:
    """RSI逆張り: RSIが30を下回ったら買い、70を上回ったら売る（状態を持つ）。"""
    rsi = _rsi(df["close"], period)
    position = pd.Series(0, index=df.index, dtype=int)
    holding = False
    for i in range(len(df)):
        r = rsi.iloc[i]
        if pd.notna(r):
            if not holding and r < buy_below:
                holding = True
            elif holding and r > sell_above:
                holding = False
        position.iloc[i] = 1 if holding else 0
    return position
