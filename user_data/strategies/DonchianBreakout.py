"""
DonchianBreakout — close above the highest high of the last 20 candles,
with volume confirmation.

Entry: close > prior 20-candle high (shifted by 1 so the current candle's own
       high cannot be the breakout level) AND volume > 1.5x its 20-period SMA.
Exit : close below the 10-candle low (a simple trailing channel exit).
Momentum breakout; the volume filter is what separates real breakouts from noise.
"""
import talib.abstract as ta
from freqtrade.strategy import IStrategy
from pandas import DataFrame


class DonchianBreakout(IStrategy):
    INTERFACE_VERSION = 3
    timeframe = "5m"
    startup_candle_count = 40

    minimal_roi = {"0": 0.05}
    stoploss = -0.03
    trailing_stop = False
    process_only_new_candles = True
    use_exit_signal = True
    exit_profit_only = False
    ignore_roi_if_entry_signal = False

    channel_entry = 20
    channel_exit = 10
    vol_ma_period = 20
    vol_mult = 1.5

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # shift(1): the breakout level must be the high of the PREVIOUS 20 candles,
        # otherwise the current candle's own high trivially satisfies the test.
        dataframe["donchian_high"] = (
            dataframe["high"].rolling(self.channel_entry).max().shift(1)
        )
        dataframe["donchian_low"] = (
            dataframe["low"].rolling(self.channel_exit).min().shift(1)
        )
        dataframe["vol_ma"] = dataframe["volume"].rolling(self.vol_ma_period).mean()
        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                (dataframe["close"] > dataframe["donchian_high"])
                & (dataframe["volume"] > dataframe["vol_ma"] * self.vol_mult)
                & (dataframe["volume"] > 0)
            ),
            "enter_long",
        ] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (dataframe["close"] < dataframe["donchian_low"]),
            "exit_long",
        ] = 1
        return dataframe
