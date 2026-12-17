import requests
import pandas as pd

BASE = "https://fapi.binance.com"

def fetch_klines(symbol="BTCUSDT", interval="5m", limit=1000):
    url = f"{BASE}/fapi/v1/klines"
    r = requests.get(url, params={"symbol": symbol, "interval": interval, "limit": limit}, timeout=20)
    r.raise_for_status()
    raw = r.json()
    cols = ["open_time","open","high","low","close","volume","close_time",
            "quote_volume","trades","taker_buy_base","taker_buy_quote","ignore"]
    df = pd.DataFrame(raw, columns=cols)
    for c in ["open","high","low","close","volume"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df = df.set_index("open_time")[["open","high","low","close","volume"]].dropna()
    # Exclude the still-forming final candle.
    if len(df) > 1:
        df = df.iloc[:-1]
    return df

def resample_ohlcv(df, rule):
    out = df.resample(rule, label="right", closed="right").agg({
        "open":"first", "high":"max", "low":"min", "close":"last", "volume":"sum"
    }).dropna()
    return out
