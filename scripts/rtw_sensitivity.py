#!/usr/bin/env python3
"""
RideTheWave threshold sensitivity.

The strategy as specified (pump >= 20% off the 4h low) produced ZERO trades
over 12 months of SOL/USDT 5m. This script shows WHY, and at what threshold
the logic would actually start firing — so the result is diagnosable rather
than just "no trades".

It replays the exact entry conditions from RideTheWave.py on the raw candles
and counts how many candles would qualify at each pump threshold.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "user_data" / "data" / "binance"

W = 48            # 4h in 5m candles
RECENT = 6        # high must be within last 6 candles
DIP_MIN, DIP_MAX = 0.08, 0.12
VOL_MA = 20


def analyse(path: Path, label: str) -> list[dict]:
    df = pd.read_feather(path)
    df["low_4h"] = df["low"].rolling(W).min()
    df["high_4h"] = df["high"].rolling(W).max()
    df["high_recent"] = df["high"].rolling(RECENT).max()
    df["above"] = df["close"] / df["low_4h"] - 1.0
    df["recent"] = (df["high_4h"] - df["high_recent"]).abs() < 1e-9
    df["dip"] = 1.0 - df["close"] / df["high_4h"]
    df["vol_ma"] = df["volume"].rolling(VOL_MA).mean()

    out = []
    for thr in [0.20, 0.18, 0.15, 0.12, 0.10, 0.08, 0.05]:
        m = (
            (df["above"] >= thr)
            & df["recent"]
            & (df["dip"] >= DIP_MIN)
            & (df["dip"] <= DIP_MAX)
            & (df["volume"] > df["vol_ma"])
        )
        out.append({
            "window": label,
            "pump_threshold": f"{thr*100:.0f}%",
            "qualifying_candles": int(m.sum()),
            "max_above_low_pct": round(df["above"].max() * 100, 2),
            "max_4h_range_pct": round((df["high_4h"] / df["low_4h"] - 1).max() * 100, 2),
        })
    return out


def main() -> int:
    rows = []
    rows += analyse(DATA / "SOL_USDT-5m-2025H2.feather", "2025-12..2026-05")
    rows += analyse(DATA / "SOL_USDT-5m.feather", "2026-06..2026-11")
    df = pd.DataFrame(rows)
    print(df.to_string(index=False))
    df.to_csv(ROOT / "ride_the_wave_sensitivity.csv", index=False)
    print(f"\nwrote {ROOT/'ride_the_wave_sensitivity.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
