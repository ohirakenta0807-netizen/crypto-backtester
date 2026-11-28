# Task: Build a Crypto Backtester v1 (Python, learning project)

Create a small, beginner-readable Python project in this directory that backtests simple Bitcoin trading strategies on historical daily candles and honestly compares them against buy-and-hold. This is a LEARNING tool: no real trading, no API keys, public market data only.

Environment: Python 3.12 with pandas, matplotlib, requests already installed. Do NOT run shell commands (unavailable here) — only create files. Verification will be done externally.

## Files to create

- `fetch_data.py` — Download BTC/USD daily OHLC candles from the Kraken public API (https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=1440, no key needed, returns up to ~720 candles). Cache to `data/btc_usd_daily.csv` (columns: date, open, high, low, close, volume). If the cache file exists and is fresh (today), reuse it. Handle API errors with a clear Japanese error message.
- `strategies.py` — Signal generators that take a pandas DataFrame of candles and return a target position series (1 = hold BTC, 0 = hold cash), decided at each day's close and applied from the NEXT day (no look-ahead):
  1. `sma_cross(df, short=25, long=75)` — hold BTC when short SMA > long SMA, else cash.
  2. `rsi_reversion(df, period=14, buy_below=30, sell_above=70)` — buy when RSI crosses below 30, sell when RSI rises above 70 (stateful position).
  Include a plain `buy_and_hold` baseline (always 1 after the first day).
- `backtest.py` — A `run_backtest(df, position, fee_rate=0.001, initial_cash=100000)` function: long-only spot simulation, charge fee_rate on each position change (buy and sell), compute daily equity curve. Return a results dict with: final equity, total return %, max drawdown %, number of trades, win rate % of closed trades, and the equity curve series. All money in USD, initial cash 100,000 (virtual).
- `run_backtest.py` — Main script: fetch data, run all three (SMA cross, RSI reversion, buy-and-hold), print a Japanese summary table comparing them (最終資産, リターン%, 最大ドローダウン%, 取引回数, 勝率%), and save `results/equity_curve.csv` plus `results/chart.png` (matplotlib line chart of the three equity curves, labeled in English or Japanese-safe fonts — use English labels to avoid font issues).
- `README.md` — Short Japanese README: what this is, how to run (`python3 run_backtest.py`), what each strategy does, and an honest caution that past results do not guarantee future profits and this is not investment advice.

## Quality requirements

- No look-ahead bias: signals use data up to today's close, positions change the next day. Make this explicit in comments.
- Fees must be included (default 0.1% per trade side, configurable).
- Code should be organized, with comments in Japanese where helpful for a beginner reader.
- Pure pandas/numpy logic, deterministic, no external services beyond the Kraken public API.

Create all files now. Do not ask questions; make reasonable choices for anything unspecified.
