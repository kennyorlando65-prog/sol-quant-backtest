# Results — SOL/USDT 5m, Binance spot, fee 0.0015

All numbers below are from actual Freqtrade runs in this sandbox on real
Binance production data (52,704 candles, 2026-06-01 → 2026-11-30).
Nothing here is estimated.

---

## Headline comparison — FULL period (6 months)

| Strategy | Trades | Win % | Profit % | Profit USDT | Max DD % | Sharpe | Profit Factor |
|---|---:|---:|---:|---:|---:|---:|---:|
| RideTheWave | **0** | — | **0.00** | 0.00 | 0.00 | — | — |
| BbandRsi | 376 | 40.2 | **−10.19** | −10.19 | 10.45 | −11.59 | 0.37 |
| AdxSma | 239 | 16.7 | **−6.64** | −6.64 | 7.15 | −8.07 | 0.39 |
| DonchianBreakout | 571 | 21.9 | **−15.55** | −15.55 | 15.82 | −14.86 | 0.49 |

**Every strategy that traded lost money.** Profit factor below 1.0 on all three
means gross losses exceeded gross wins. None is viable.

---

## Out-of-sample split

| Window | Strategy | Trades | Win % | Profit % | Max DD % | Sharpe | PF |
|---|---|---:|---:|---:|---:|---:|---:|
| **IS** (Jun–Sep) | RideTheWave | 0 | — | 0.00 | 0.00 | — | — |
| | BbandRsi | 230 | 39.1 | −4.92 | 4.92 | −9.29 | 0.43 |
| | AdxSma | 155 | 14.8 | −5.15 | 5.29 | −10.40 | 0.30 |
| | DonchianBreakout | 394 | 22.8 | −9.15 | 9.16 | −12.09 | 0.57 |
| **OOS** (Oct–Nov) | RideTheWave | 0 | — | 0.00 | 0.00 | — | — |
| | BbandRsi | 144 | 41.7 | −5.28 | 5.56 | −16.03 | 0.31 |
| | AdxSma | 84 | 20.2 | −1.46 | 1.97 | −4.70 | 0.59 |
| | DonchianBreakout | 175 | 19.4 | −6.36 | 6.82 | −24.33 | 0.32 |

**No overfitting to detect — there is no in-sample edge to overfit.** Every
strategy lost in both halves. OOS is not worse than IS in a way that suggests
curve-fitting; it is uniformly bad in both.

Market context: IS was **+44%**, OOS was **−39.5%**. The strategies lost in
both a strong uptrend and a strong downtrend, which is the worst possible
signal — it means they are not simply "wrong regime", they are paying fees
for noise.

---

## RideTheWave: why it made zero trades

This is the most important finding, and it is **not** a bug in the code.

The strategy as specified requires two conditions that are **geometrically
incompatible**:

1. *"the 4h high must be within the last 6 candles"* (recency)
2. *"close is 8–12% below that 4h high"* (dip)

If the high occurred within the last 6 candles, price can only have fallen as
far as 6 candles allow. Measured over 12 months of data:

| Window | Max 6-candle drop | Candles with ≥8% drop | …where 4h high was recent |
|---|---:|---:|---:|
| 2025-12 → 2026-05 | 13.96% | 4 | **0** |
| 2026-06 → 2026-11 | 8.73% | 1 | **0** |

The intersection is empty **by construction**. Additionally, `pump ≥ 20%` off
the 4h low combined with `dip 8–12%` requires a **4h range ≥ 28%**. SOL's
maximum 4h range over the whole year was **20.93%** (and only 17.12% in the
main window). So the pump threshold alone can never be met either.

Threshold sweep (`ride_the_wave_sensitivity.csv`) — qualifying candles:

| pump threshold | 2025-12→2026-05 | 2026-06→2026-11 |
|---|---:|---:|
| 20% | 0 | 0 |
| 15% | 0 | 0 |
| 10% | 0 | 0 |
| 5%  | 0 | 0 |

Even at 5% pump with the recency filter on, zero. Relaxing the recency window
to the full 4h and dropping the pump threshold to 10% still gave **0 trades**,
because dip 8–12% + 10% above low needs an 18% range and the main window
maxed at 17.12%.

**Conclusion: RideTheWave as specified cannot trade SOL/USDT 5m. It is not a
market-condition problem, it is a specification problem.** The recency filter
and the dip filter must be reconciled before this strategy means anything.

---

## Is any profit dependent on one lucky week?

No — because there is no profit. But for completeness, concentration:

| Strategy | Total | Best week | Worst week | Profitable weeks |
|---|---:|---:|---:|---:|
| BbandRsi | −10.19 | +0.23 | −1.63 | 2 / 26 |
| AdxSma | −6.64 | +0.48 | −0.92 | 3 / 27 |
| DonchianBreakout | −15.55 | +0.48 | −1.21 | 4 / 27 |

Best single trade across all strategies: **+0.50 USDT**. Top-3 trades sum to
at most +1.50 USDT against losses of 6–15 USDT. There is no lucky week to
remove — the losses are broad and consistent.

---

## Exit behaviour (FULL period)

**BbandRsi** — 358 signal exits (−4.29), 18 stop-losses (−5.90).
The stop-losses are doing most of the damage: 18 trades at −3% each.

**AdxSma** — 236 signal exits (−7.61), 2 ROI (+1.00).
Win rate 16.7% is the killer. The ADX > 25 filter is not selecting good trends
on 5m SOL; it is selecting late entries.

**DonchianBreakout** — 556 signal exits (−20.90), 12 ROI (+5.98), 2 SL (−0.66).
The 12 ROI wins are real but far too few. 556 channel-exit losses swamp them.
Max consecutive losses: **30**.

---

## Trade counts — are they meaningful?

| Strategy | Trades (FULL) | Verdict |
|---|---:|---|
| RideTheWave | 0 | **Not testable.** Zero sample. |
| BbandRsi | 376 | Statistically meaningful. Result is a real negative. |
| AdxSma | 239 | Meaningful. Real negative. |
| DonchianBreakout | 571 | Meaningful. Real negative. |

Three of four have enough trades to trust the conclusion. The conclusion is
that they lose.

---

## Honest read

**Nothing here is worth taking to dry-run.**

- **RideTheWave** — cannot fire. Fix the spec first (reconcile recency vs dip),
  then re-test. Do not dry-run a strategy that has never produced a trade.
- **BbandRsi** — 40% win rate, PF 0.37. Mean reversion on 5m SOL is fighting
  the trend and losing. The 18 stop-outs at −3% are the whole story.
- **AdxSma** — 16.7% win rate is disqualifying. A trend filter that produces
  16% wins is entering after the move.
- **DonchianBreakout** — most trades, worst loss, 30 consecutive losses.
  Breakouts on 5m SOL are mostly false.

The common thread: **fee 0.0015 on a 5m timeframe is brutal.** With TP +5% /
SL −3% and sub-1% average moves, the round-trip cost eats any edge. Average
profit per trade is −0.27% to −0.36% — almost exactly the fee plus slippage.
These strategies are not losing to the market, they are losing to the spread.

**What would actually be worth testing next:** longer timeframe (1h/4h) where
the fee is a smaller fraction of the move, or a strategy with a genuine
asymmetric payoff rather than fixed 5/3 targets.

---

## Reproduce

```bash
python3 scripts/fetch_binance_data.py
python3 scripts/run_all.py
```

Raw trade lists: `trade_logs/all_trades.csv` (2,368 trades).
