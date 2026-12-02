"""
RideTheWave — buy the dip inside a genuine 4-hour pump.

Corrections applied vs. the naive version:
  1. Pump is NOT "the 4h range happens to be 20% wide". That definition buys
     the bounce of a crash, because a 20% range is also produced by a 20% dump.
     We require BOTH:
        a) close > rolling_low_4h * 1.20   -> price is 20% ABOVE the 4h low
        b) the 4h high occurred within the last 6 candles -> the pump is RECENT,
          not a stale high from 3 hours ago that price already gave back
  2. Dip is measured from that recent local high, and must be 8%-12%.
  3. Volume confirmation: current 5m volume > 20-period SMA of volume.

Exits: +5% take profit, -3% stop loss.
Protection: StoplossGuard — 2 stop-outs in 12 candles -> sit out 12 candles.

NOTE: as specified this produced 0 trades over 12 months. See RESULTS.md —
the recency filter and the dip filter are geometrically incompatible.
"""
import talib.abstract as ta
from freqtrade.strategy import IStrategy
from pandas import DataFrame


class RideTheWave(IStrategy):
    INTERFACE_VERSION = 3

    timeframe = "5m"

    # 48 x 5m = 4 hours. Needed before rolling_low_4h is meaningful.
    startup_candle_count = 48

    # Plain class attributes (NOT DecimalParameter with low == high, which
    # Freqtrade rejects / treats as a degenerate space).
    pump_window = 48          # 4h in 5m candles
    pump_threshold = 0.20     # +20% off the 4h low
    recent_high_window = 6    # the 4h high must be within the last 6 candles
    dip_min = 0.08
    dip_max = 0.12
    vol_ma_period = 20

    # Exits. Freqtrade reads these off the class; fee/max_open_trades stay in config.
    minimal_roi = {"0": 0.05}
    stoploss = -0.03
    trailing_stop = False
    process_only_new_candles = True
    use_exit_signal = True
    exit_profit_only = False
    ignore_roi_if_entry_signal = False

    # StoplossGuard: 2 stop-outs within 12 candles -> block entries for 12 candles.
    @property
    def protections(self):
        return [
            {
                "method": "StoplossGuard",
                "lookback_period_candles": 12,
                "trade_limit": 2,
                "stop_duration_candles": 12,
                "only_per_pair": False,
                "only_per_side": False,
            }
        ]

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        w = self.pump_window

        dataframe["low_4h"] = dataframe["low"].rolling(w).min()
        dataframe["high_4h"] = dataframe["high"].rolling(w).max()
        dataframe["high_recent"] = dataframe["high"].rolling(self.recent_high_window).max()

        # (a) price is >= 20% above the 4h low
        dataframe["above_low_pct"] = dataframe["close"] / dataframe["low_4h"] - 1.0

        # (b) the 4h high is recent: the 4h high equals the high of the last 6 candles
        dataframe["high_is_recent"] = (
            dataframe["high_4h"] - dataframe["high_recent"]
        ).abs() < 1e-9

        # dip from that local high
        dataframe["dip_pct"] = 1.0 - dataframe["close"] / dataframe["high_4h"]

        dataframe["vol_ma"] = dataframe["volume"].rolling(self.vol_ma_period).mean()

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                (dataframe["above_low_pct"] >= self.pump_threshold)
                & (dataframe["high_is_recent"])
                & (dataframe["dip_pct"] >= self.dip_min)
                & (dataframe["dip_pct"] <= self.dip_max)
                & (dataframe["volume"] > dataframe["vol_ma"])
                & (dataframe["volume"] > 0)
            ),
            "enter_long",
        ] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # Exits are handled by minimal_roi (+5%) and stoploss (-3%).
        # No signal-based exit: this strategy is a fixed-target scalp.
        dataframe["exit_long"] = 0
        return dataframe
