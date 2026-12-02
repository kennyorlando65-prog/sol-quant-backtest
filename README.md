# SOL/USDT 5m Quant Backtest — Freqtrade

Backtest-only research project. **No live trading, no testnet order placement, no API keys, no wallet keys.**

- Exchange: Binance **SPOT**
- Pair: `SOL/USDT`
- Timeframe: `5m`
- Fee: `0.0015` (0.10% taker + 0.05% slippage allowance — Freqtrade has no slippage config key)
- Wallet: 100 USDT dry-run, 10 USDT stake, `max_open_trades: 1`

---

## Data source (important)

`freqtrade download-data` uses ccxt → `api.binance.com`, which returns
`451 Service unavailable from a restricted location` from this sandbox.

This project instead pulls **Binance's own public archive** at
`data.binance.vision` — real production market data, no API key, no testnet.
`scripts/fetch_binance_data.py` downloads the monthly/daily zips and converts
them to Freqtrade's feather format.

`config_backtest.json` also points ccxt's public endpoint at
`data-api.binance.vision` so Freqtrade can load `exchangeInfo` (markets) at
startup. That is a **read-only market metadata** call — no orders, no keys.

---

## Reproduce

```bash
# 1. install
pip install -r requirements.txt

# 2. fetch data (writes user_data/data/binance/SOL_USDT-5m.feather)
python3 scripts/fetch_binance_data.py

# 3. run all 4 strategies over FULL / IS / OOS
python3 scripts/run_all.py

# 4. single strategy, single window
freqtrade backtesting \
  --config config_backtest.json \
  --strategy BbandRsi \
  --timerange 20260601-20261130 \
  --enable-protections \
  --export trades
```

`--enable-protections` matters: Freqtrade disables protections in backtests by
default, so without it RideTheWave's StoplossGuard never runs.

### Docker

```bash
docker compose run --rm freqtrade backtesting \
  --config /freqtrade/config_backtest.json \
  --strategy BbandRsi --timerange 20260601-20261130 \
  --enable-protections --export trades
```

---

## Windows

| Label | Range | Purpose |
|---|---|---|
| FULL | 2026-06-01 → 2026-11-30 | 6 months, headline comparison |
| IS   | 2026-06-01 → 2026-09-30 | first 4 months, in-sample |
| OOS  | 2026-10-01 → 2026-11-30 | last 2 months, out-of-sample |

52,704 candles. Market moved **+44% in IS** and **−39.5% in OOS** — a trend-up
then trend-down regime, which matters when reading the results.

---

## Strategies

| File | Logic |
|---|---|
| `RideTheWave.py` | 4h pump ≥20% off the 4h low, high within last 6 candles, dip 8–12%, volume > 20-SMA. TP +5% / SL −3%. StoplossGuard 2-in-12 → 12 candles. |
| `BbandRsi.py` | Close < lower Bollinger(20,2) and RSI(14) < 30. Exit on middle band or RSI > 70. |
| `AdxSma.py` | SMA(10) crosses above SMA(30) with ADX(14) > 25. Exit on cross down or ADX < 20. |
| `DonchianBreakout.py` | Close > prior 20-candle high, volume > 1.5× 20-SMA. Exit below 10-candle low. |

`RideTheWaveDiag.py` is a **diagnostic only** (not in the comparison) — see
`RESULTS.md` for why.

---

## Outputs

- `results_summary.csv` — all metrics, all strategies, all windows
- `trade_logs/all_trades.csv` — 2,368 trades
- `trade_logs/<Strategy>_<timerange>.csv` — per-run trade lists
- `ride_the_wave_sensitivity.csv` — threshold sweep
- `RESULTS.md` — the honest read

---

## Scope guardrails

- `dry_run: true`, `trading_mode: spot`
- `exchange.key` / `exchange.secret` are empty strings
- No `freqtrade trade`, no `--dry-run-wallet` live loop, no testnet
- Nothing in this repo places an order
