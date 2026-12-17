import streamlit as st
import plotly.graph_objects as go
from market_data import fetch_klines, resample_ohlcv
from strategy import generate_signals
from backtest import run_backtest

st.set_page_config(page_title="BREAKINGBRN AI", page_icon="📈", layout="wide")
st.markdown("""
<style>
.stApp {background:#0b1018;color:#e5e7eb}
[data-testid="stMetric"] {background:#141d29;padding:14px;border-radius:10px}
.block-container {padding-top:1.5rem}
</style>
""", unsafe_allow_html=True)

st.title("BREAKINGBRN  /  AI TRADING INTELLIGENCE")
st.caption("BTCUSDT PERPETUAL · PRICE ACTION RESEARCH · PAPER MODE ONLY")
st.warning("Research prototype. No live order execution. Market-data availability and exchange access may vary.")

with st.sidebar:
    st.header("Configuration")
    limit = st.select_slider("Historical 5m candles", options=[500, 750, 1000], value=1000)
    risk = st.slider("Risk per trade (%)", 0.10, 1.00, 0.25, 0.05)
    rr = st.select_slider("Target (R)", options=[2.0, 2.5, 3.0, 4.0], value=3.0)
    max_trades = st.slider("Maximum trades / UTC day", 1, 5, 3)
    daily_loss = st.slider("Daily loss lock (%)", 0.25, 2.0, 0.75, 0.25)
    require_htf = st.checkbox("Require 15m + 1h confirmation", True)
    refresh = st.button("Fetch latest public data", type="primary")

@st.cache_data(ttl=30, show_spinner=False)
def load_data(n):
    d5 = fetch_klines(limit=n)
    d15 = resample_ohlcv(d5, "15min")
    d1h = resample_ohlcv(d5, "1h")
    # A production version should fetch native 15m/1h history independently.
    return d5, d15, d1h

try:
    with st.spinner("Loading public BTCUSDT Futures candles..."):
        d5, d15, d1h = load_data(limit)
    sig = generate_signals(d5, d15, d1h, require_htf=require_htf)
    latest = sig.iloc[-1]
    price = float(latest.close)
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("BTCUSDT last closed 5m", f"${price:,.2f}")
    bias = "LONG" if latest.signal == 1 else "SHORT" if latest.signal == -1 else "NO TRADE"
    c2.metric("Latest setup", bias)
    c3.metric("15m bias", "BULLISH" if latest.bias_15m > 0 else "BEARISH" if latest.bias_15m < 0 else "NEUTRAL")
    c4.metric("1h bias", "BULLISH" if latest.bias_1h > 0 else "BEARISH" if latest.bias_1h < 0 else "NEUTRAL")

    st.subheader("BTCUSDT · 5-minute structure")
    fig = go.Figure(data=[go.Candlestick(x=sig.index, open=sig.open, high=sig.high,
        low=sig.low, close=sig.close, name="BTCUSDT")])
    longs = sig[sig.signal == 1]
    shorts = sig[sig.signal == -1]
    fig.add_trace(go.Scatter(x=longs.index,y=longs.low,mode="markers",name="Long setup",
                             marker=dict(symbol="triangle-up",size=10)))
    fig.add_trace(go.Scatter(x=shorts.index,y=shorts.high,mode="markers",name="Short setup",
                             marker=dict(symbol="triangle-down",size=10)))
    fig.update_layout(template="plotly_dark",height=560,xaxis_rangeslider_visible=False,
                      paper_bgcolor="#0b1018",plot_bgcolor="#0b1018")
    st.plotly_chart(fig,use_container_width=True)

    st.subheader("Latest signal assessment")
    if latest.signal == 0:
        st.info("NO TRADE — no fully validated sweep + reclaim + structure-shift setup on the latest closed candle.")
    else:
        st.success(f"{bias}: {latest.signal_reason}")
        entry = float(latest.close)
        atr = float(latest.atr)
        stop = float(latest.low - .1*atr) if latest.signal == 1 else float(latest.high + .1*atr)
        distance = abs(entry-stop)
        equity = st.number_input("Paper account equity (USDT)", min_value=100.0, value=1000.0, step=100.0)
        risk_cash = equity*risk/100
        qty = risk_cash/distance if distance else 0
        target = entry + int(latest.signal)*distance*rr
        a,b,c = st.columns(3)
        a.metric("Illustrative entry",f"{entry:,.2f}")
        b.metric("Stop",f"{stop:,.2f}")
        c.metric(f"Target ({rr:g}R)",f"{target:,.2f}")
        st.caption(f"Risk budget: {risk_cash:.2f} USDT · Approx. quantity: {qty:.6f} BTC. This is a signal illustration, not an order.")

    st.subheader("Historical paper backtest")
    if st.button("Run simplified backtest"):
        _, trades, curve, stats = run_backtest(d5,d15,d1h,risk_pct=risk,rr=rr,
                                                max_trades=max_trades,daily_loss_pct=daily_loss)
        cols=st.columns(3)
        cols[0].metric("Trades",stats["Trades"])
        cols[1].metric("Win rate",f'{stats["Win rate %"]:.1f}%')
        cols[2].metric("Net P&L",f'{stats["Net P&L"]:.2f} USDT')
        cols=st.columns(3)
        cols[0].metric("Profit factor",f'{stats["Profit factor"]:.2f}')
        cols[1].metric("Max drawdown",f'{stats["Max drawdown %"]:.2f}%')
        cols[2].metric("Ending equity",f'{stats["Ending equity"]:.2f} USDT')
        if not curve.empty:
            st.line_chart(curve["equity"])
        if not trades.empty:
            st.dataframe(trades.tail(30),use_container_width=True)
        else:
            st.info("No completed trades in this sample. That is a valid result; do not loosen rules just to force trades.")

    with st.expander("Recent signal log"):
        st.dataframe(sig[sig.signal != 0][["close","signal","signal_reason","bias_15m","bias_1h"]].tail(30),
                     use_container_width=True)
except Exception as e:
    st.error(f"Could not load market data: {e}")
    st.caption("Check internet access, try again later, or inspect the Binance USD-M public market-data documentation.")
