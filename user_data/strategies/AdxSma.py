"""
AdxSma — ADX trend strength + SMA crossover.

Entry: fast SMA crosses above slow SMA AND ADX > 25 (a real trend, not chop).
Exit : fast SMA crosses back below slow SMA, or ADX collapses below 20.
Trend following; the ADX filter is what keeps it out of flat markets.
"""
import talib.abstract as ta
from freqtrade.strategy import IStrategy
from pandas import DataFrame


class AdxSma(IStrategy):
    INTERFACE_VERSION = 3
    timeframe = "5m"
    startup_candle_count = 60

    minimal_roi = {"0": 0.05}
    stoploss = -0.03
    trailing_stop = False
    process_only_new_candles = True
    use_exit_signal = True
    exit_profit_only = False
    ignore_roi_if_entry_signal = False

    sma_fast = 10
    sma_slow = 30
    adx_period = 14
    adx_entry = 25
    adx_exit = 20

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe["sma_fast"] = ta.SMA(dataframe, timeperiod=self.sma_fast)
        dataframe["sma_slow"] = ta.SMA(dataframe, timeperiod=self.sma_slow)
        dataframe["adx"] = ta.ADX(dataframe, timeperiod=self.adx_period)
        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        crossed_up = (
            (dataframe["sma_fast"] > dataframe["sma_slow"])
            & (dataframe["sma_fast"].shift(1) <= dataframe["sma_slow"].shift(1))
        )
        dataframe.loc[
            (crossed_up & (dataframe["adx"] > self.adx_entry) & (dataframe["volume"] > 0)),
            "enter_long",
        ] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        crossed_down = (
            (dataframe["sma_fast"] < dataframe["sma_slow"])
            & (dataframe["sma_fast"].shift(1) >= dataframe["sma_slow"].shift(1))
        )
        dataframe.loc[
            (crossed_down | (dataframe["adx"] < self.adx_exit)),
            "exit_long",
        ] = 1
        return dataframe
