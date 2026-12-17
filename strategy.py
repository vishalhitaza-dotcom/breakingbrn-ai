from __future__ import annotations
import pandas as pd
import numpy as np

def add_structure(df: pd.DataFrame, lookback: int = 12) -> pd.DataFrame:
    """Causal rolling swing references; current candle excluded."""
    x = df.copy()
    x["prior_high"] = x["high"].shift(1).rolling(lookback).max()
    x["prior_low"] = x["low"].shift(1).rolling(lookback).min()
    x["prior_close_high"] = x["close"].shift(1).rolling(lookback).max()
    x["prior_close_low"] = x["close"].shift(1).rolling(lookback).min()
    x["range"] = (x["high"] - x["low"]).replace(0, np.nan)
    x["body"] = (x["close"] - x["open"]).abs()
    x["body_ratio"] = x["body"] / x["range"]
    x["atr"] = x["range"].rolling(14).mean()
    return x

def timeframe_bias(df: pd.DataFrame) -> pd.Series:
    # Simple structure proxy: close relative to rolling midpoint and EMA.
    x = df.copy()
    ema = x["close"].ewm(span=20, adjust=False).mean()
    mid = (x["high"].rolling(20).max() + x["low"].rolling(20).min()) / 2
    out = pd.Series(0, index=x.index, dtype=int)
    out[(x["close"] > ema) & (x["close"] > mid)] = 1
    out[(x["close"] < ema) & (x["close"] < mid)] = -1
    return out

def generate_signals(df5: pd.DataFrame, df15: pd.DataFrame, df1h: pd.DataFrame,
                     lookback: int = 12, require_htf: bool = True) -> pd.DataFrame:
    """
    Long: sweep prior rolling low, reclaim above it, then close above prior
    short-term close high. Short is the mirror image.
    HTF confirmation is evaluated using the last fully available resampled bar.
    """
    x = add_structure(df5, lookback)
    b15 = timeframe_bias(df15).reindex(x.index, method="ffill")
    b1h = timeframe_bias(df1h).reindex(x.index, method="ffill")
    x["bias_15m"], x["bias_1h"] = b15, b1h

    swept_low = (x["low"] < x["prior_low"]) & (x["close"] > x["prior_low"])
    swept_high = (x["high"] > x["prior_high"]) & (x["close"] < x["prior_high"])
    bull_shift = x["close"] > x["prior_close_high"]
    bear_shift = x["close"] < x["prior_close_low"]

    long_ok = swept_low & bull_shift & (x["body_ratio"] >= 0.35)
    short_ok = swept_high & bear_shift & (x["body_ratio"] >= 0.35)
    if require_htf:
        long_ok &= (x["bias_15m"] >= 0) & (x["bias_1h"] >= 0)
        short_ok &= (x["bias_15m"] <= 0) & (x["bias_1h"] <= 0)

    x["signal"] = 0
    x.loc[long_ok, "signal"] = 1
    x.loc[short_ok, "signal"] = -1
    x["signal_reason"] = np.where(long_ok, "sell-side sweep + reclaim + bullish shift",
                           np.where(short_ok, "buy-side sweep + rejection + bearish shift", ""))
    return x
