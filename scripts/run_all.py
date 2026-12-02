#!/usr/bin/env python3
"""
Run all 4 strategies over the full period and the out-of-sample split,
then extract real metrics from Freqtrade's exported result archives.

Periods (all 5m SOL/USDT, Binance spot, fee 0.0015):
  FULL  : 2026-06-01 .. 2026-11-30   (6 months)
  IS    : 2026-06-01 .. 2026-09-30   (first 4 months, in-sample)
  OOS   : 2026-10-01 .. 2026-11-30   (last 2 months, out-of-sample)

--enable-protections is passed so RideTheWave's StoplossGuard actually runs;
Freqtrade disables protections in backtests by default.
"""
import json
import subprocess
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "user_data" / "backtest_results"
STRATS = ["RideTheWave", "BbandRsi", "AdxSma", "DonchianBreakout"]
PERIODS = {
    "FULL": "20260601-20261130",
    "IS": "20260601-20260930",
    "OOS": "20261001-20261130",
}


def run(strategy: str, timerange: str) -> Path | None:
    before = set(RESULTS.glob("backtest-result-*.zip"))
    cmd = [
        "freqtrade", "backtesting",
        "--config", "config_backtest.json",
        "--strategy", strategy,
        "--timerange", timerange,
        "--enable-protections",
        "--export", "trades",
    ]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if p.returncode != 0:
        print(f"  !! {strategy} {timerange} FAILED")
        print(p.stderr[-1200:])
        return None
    new = sorted(set(RESULTS.glob("backtest-result-*.zip")) - before)
    return new[-1] if new else None


def metrics(zip_path: Path) -> dict:
    with zipfile.ZipFile(zip_path) as z:
        name = [n for n in z.namelist() if n.endswith(".json") and "config" not in n][0]
        data = json.loads(z.read(name))

    strat = list(data["strategy"].keys())[0]
    s = data["strategy"][strat]
    trades = pd.DataFrame(s.get("trades", []))

    base = {
        "strategy": strat,
        "trades": int(s.get("total_trades", 0)),
        "win_rate": round(s.get("winrate", 0.0) * 100, 1),
        "profit_pct": round(s.get("profit_total", 0.0) * 100, 2),
        "profit_abs": round(s.get("profit_total_abs", 0.0), 2),
        "max_dd_pct": round(s.get("max_drawdown_account", 0.0) * 100, 2),
        "sharpe": round(s.get("sharpe", 0.0), 2),
        "profit_factor": round(s.get("profit_factor", 0.0), 2),
        "avg_dur_h": round(s.get("holding_avg_s", 0) / 3600, 2),
        "best": 0.0,
        "worst": 0.0,
        "max_consec_losses": int(s.get("max_consecutive_losses", 0)),
        "market_change_pct": round(s.get("market_change", 0.0) * 100, 2),
    }
    if not trades.empty and "profit_ratio" in trades:
        base["best"] = round(trades["profit_ratio"].max() * 100, 2)
        base["worst"] = round(trades["profit_ratio"].min() * 100, 2)
    return base


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    rows = []
    for period, tr in PERIODS.items():
        print(f"\n{'='*66}\n{period}  ({tr})\n{'='*66}", flush=True)
        for strat in STRATS:
            print(f"  running {strat} ...", flush=True)
            z = run(strat, tr)
            if z is None:
                continue
            m = metrics(z)
            m["period"] = period
            rows.append(m)
            print(f"    trades={m['trades']:>4}  win%={m['win_rate']:>5}  "
                  f"profit={m['profit_pct']:>7}%  dd={m['max_dd_pct']:>5}%  "
                  f"sharpe={m['sharpe']:>7}  pf={m['profit_factor']:>5}", flush=True)

    df = pd.DataFrame(rows)[
        ["period", "strategy", "trades", "win_rate", "profit_pct", "profit_abs",
         "max_dd_pct", "sharpe", "profit_factor", "avg_dur_h",
         "best", "worst", "max_consec_losses", "market_change_pct"]
    ]
    out = ROOT / "results_summary.csv"
    df.to_csv(out, index=False)
    print(f"\nwrote {out}\n")
    print(df.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
