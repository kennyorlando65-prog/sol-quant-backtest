"""
RideTheWaveDiag — DIAGNOSTIC ONLY, not one of the 4 compared strategies.

RideTheWave as specified produced 0 trades over 12 months because two of its
conditions are geometrically incompatible:

    "the 4h high must be within the last 6 candles"   (recency)
    "close is 8-12% below that 4h high"               (dip)

If the high is in the last 6 candles, price can only have fallen as far as
6 candles allow. Measured max 6-candle drop over 12 months: 13.96%, and in
every case the 4h high was NOT in that 6-candle window. So the intersection
is empty by construction, not by market conditions.

This variant keeps every other rule identical and relaxes ONLY the recency
window to the full 4h (recent_high_window = 48, i.e. no recency constraint),
so the dip logic can actually be exercised. It answers one question:
does the "buy the dip after a pump" idea have any edge at all?

It is NOT a recommendation and NOT part of the headline comparison.
"""
import talib.abstract as ta
from freqtrade.strategy import IStrategy
from pandas import DataFrame


class RideTheWaveDiag(IStrategy):
    INTERFACE_VERSION = 3
    timeframe = "5m"
    startup_candle_count = 48

    pump_window = 48
    pump_threshold = 0.20
    recent_high_window = 48   # <-- the ONLY change: no recency constraint
    dip_min = 0.08
    dip_max = 0.12
    vol_ma_period = 20

    minimal_roi = {"0": 0.05}
    stoploss = -0.03
    trailing_stop = False
    process_only_new_candles = True
    use_exit_signal = True
    exit_profit_only = False
    ignore_roi_if_entry_signal = False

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
        dataframe["above_low_pct"] = dataframe["close"] / dataframe["low_4h"] - 1.0
        dataframe["high_is_recent"] = (
            dataframe["high_4h"] - dataframe["high_recent"]
        ).abs() < 1e-9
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
        dataframe["exit_long"] = 0
        return dataframe
