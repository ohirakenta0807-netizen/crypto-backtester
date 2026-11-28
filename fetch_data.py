"""Kraken公開APIからビットコインの日足データを取得する。

APIキー不要。取得結果は data/btc_usd_daily.csv にキャッシュし、
同じ日に再実行した場合はキャッシュを再利用する。
"""
import os
import sys
from datetime import date

import pandas as pd
import requests

API_URL = "https://api.kraken.com/0/public/OHLC"
PAIR = "XBTUSD"
CACHE_PATH = os.path.join(os.path.dirname(__file__), "data", "btc_usd_daily.csv")


def fetch_daily_candles() -> pd.DataFrame:
    """日足ローソク足を DataFrame で返す（列: date, open, high, low, close, volume）。"""
    # 今日すでに取得したキャッシュがあればそれを使う
    if os.path.exists(CACHE_PATH):
        mtime = date.fromtimestamp(os.path.getmtime(CACHE_PATH))
        if mtime == date.today():
            df = pd.read_csv(CACHE_PATH, parse_dates=["date"])
            return df

    try:
        resp = requests.get(API_URL, params={"pair": PAIR, "interval": 1440}, timeout=30)
        resp.raise_for_status()
        payload = resp.json()
    except requests.RequestException as e:
        print(f"エラー: 価格データを取得できませんでした（{e}）", file=sys.stderr)
        raise SystemExit(1)

    if payload.get("error"):
        print(f"エラー: Kraken APIがエラーを返しました: {payload['error']}", file=sys.stderr)
        raise SystemExit(1)

    # レスポンスのペア名は XBTUSD と表記が違う場合があるので、last以外のキーを取る
    result = payload["result"]
    pair_key = next(k for k in result.keys() if k != "last")
    rows = result[pair_key]

    df = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "vwap", "volume", "count"])
    df["date"] = pd.to_datetime(df["time"], unit="s").dt.normalize()
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = df[col].astype(float)
    df = df[["date", "open", "high", "low", "close", "volume"]].sort_values("date").reset_index(drop=True)

    # 最終行は「今日の未確定足」なので、検証の公平さのため除外する
    df = df.iloc[:-1].reset_index(drop=True)

    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
    df.to_csv(CACHE_PATH, index=False)
    return df


if __name__ == "__main__":
    data = fetch_daily_candles()
    print(f"{len(data)}日分: {data['date'].iloc[0].date()} 〜 {data['date'].iloc[-1].date()}")
