#!/usr/bin/env python3
"""
Download SOL/USDT 5m klines from Binance's OFFICIAL PUBLIC data dumps
(data.binance.vision) and convert them into Freqtrade's feather format.

Why not `freqtrade download-data`?
  It uses ccxt -> api.binance.com, which returns
  "Service unavailable from a restricted location" from this sandbox.
  data.binance.vision is Binance's own public archive of REAL production
  market data (not testnet), needs no API key, and is the same source
  Freqtrade itself falls back to.

Output: user_data/data/binance/SOL_USDT-5m.feather
"""
import io
import sys
import zipfile
from pathlib import Path

import pandas as pd
import requests

BASE = "https://data.binance.vision/data/spot"
SYMBOL = "SOLUSDT"
TIMEFRAME = "5m"
OUT = Path(__file__).resolve().parent.parent / "user_data" / "data" / "binance"

COLS = [
    "date", "open", "high", "low", "close", "volume",
    "close_time", "quote_volume", "trades",
    "taker_buy_volume", "taker_buy_quote_volume", "ignore",
]


def fetch_zip(url: str) -> pd.DataFrame | None:
    r = requests.get(url, timeout=60)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        name = z.namelist()[0]
        raw = z.read(name)
    # Some dumps ship a header row, some don't.
    first = raw.split(b"\n", 1)[0].decode(errors="ignore")
    has_header = "open_time" in first or "Open time" in first
    df = pd.read_csv(
        io.BytesIO(raw),
        header=0 if has_header else None,
        names=None if has_header else COLS,
    )
    df.columns = COLS[: len(df.columns)]
    return df


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    frames = []

    # Monthly dumps: 2026-06 .. 2026-10
    for month in ["2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]:
        url = f"{BASE}/monthly/klines/{SYMBOL}/{TIMEFRAME}/{SYMBOL}-{TIMEFRAME}-{month}.zip"
        df = fetch_zip(url)
        if df is None:
            print(f"  MISS monthly {month}")
            continue
        print(f"  ok  monthly {month}: {len(df):>6} rows")
        frames.append(df)

    # Daily dumps for the tail (monthly not published yet): 2026-11-01 .. 2026-11-30
    for day in range(1, 31):
        d = f"2026-11-{day:02d}"
        url = f"{BASE}/daily/klines/{SYMBOL}/{TIMEFRAME}/{SYMBOL}-{TIMEFRAME}-{d}.zip"
        df = fetch_zip(url)
        if df is None:
            print(f"  MISS daily {d}")
            continue
        frames.append(df)
    print(f"  ok  daily 2026-11-01..30: {sum(len(f) for f in frames[-30:]):>6} rows")

    if not frames:
        print("FATAL: no data downloaded", file=sys.stderr)
        return 1

    df = pd.concat(frames, ignore_index=True)

    # Binance timestamps are ms epoch (or us in some newer dumps).
    ts = pd.to_numeric(df["date"], errors="coerce")
    unit = "us" if ts.max() > 1e15 else "ms"
    df["date"] = pd.to_datetime(ts, unit=unit, utc=True)

    for c in ["open", "high", "low", "close", "volume"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    df = (
        df[["date", "open", "high", "low", "close", "volume"]]
        .dropna()
        .drop_duplicates(subset="date")
        .sort_values("date")
        .reset_index(drop=True)
    )

    # Freqtrade expects a gap-free, sorted index; it will warn about gaps itself.
    path = OUT / f"SOL_USDT-{TIMEFRAME}.feather"
    df.reset_index(drop=True).to_feather(path)

    print("\n--- summary ---")
    print(f"rows      : {len(df):,}")
    print(f"range     : {df['date'].min()}  ->  {df['date'].max()}")
    print(f"span days : {(df['date'].max() - df['date'].min()).days}")
    print(f"written   : {path}  ({path.stat().st_size/1024/1024:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
