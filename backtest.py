import pandas as pd
from strategy import generate_signals

def run_backtest(df5, df15, df1h, equity=10000, risk_pct=0.25,
                 rr=3.0, max_trades=3, daily_loss_pct=0.75,
                 fee_rate=0.0005, slippage_bps=2):
    """
    Simplified single-position OHLCV backtest.
    Conservative same-bar ambiguity: stop is assumed hit before target.
    """
    x = generate_signals(df5, df15, df1h)
    cash = float(equity)
    peak = cash
    trades, curve = [], []
    position = None
    day_count, day_pnl, current_day = 0, 0.0, None
    slip = slippage_bps / 10000

    for ts, row in x.iterrows():
        day = ts.date()
        if day != current_day:
            current_day, day_count, day_pnl = day, 0, 0.0

        if position:
            side = position["side"]
            stop_hit = row["low"] <= position["stop"] if side == 1 else row["high"] >= position["stop"]
            target_hit = row["high"] >= position["target"] if side == 1 else row["low"] <= position["target"]
            exit_price, reason = None, None
            if stop_hit:
                exit_price, reason = position["stop"], "STOP"
            elif target_hit:
                exit_price, reason = position["target"], "TARGET"
            if exit_price is not None:
                exit_price *= (1-slip) if side == 1 else (1+slip)
                gross = (exit_price-position["entry"]) * position["qty"] * side
                fees = (position["entry"]*position["qty"] + exit_price*position["qty"]) * fee_rate
                pnl = gross - fees
                cash += pnl
                day_pnl += pnl
                trades.append({**position, "exit_time":ts, "exit":exit_price,
                               "pnl":pnl, "reason":reason, "fees":fees})
                position = None

        if position is None and row["signal"] != 0 and day_count < max_trades:
            if day_pnl <= -equity * daily_loss_pct / 100:
                curve.append({"time":ts,"equity":cash})
                continue
            side = int(row["signal"])
            entry = float(row["close"]) * (1+slip if side == 1 else 1-slip)
            atr = float(row["atr"]) if pd.notna(row["atr"]) else 0
            if atr <= 0:
                curve.append({"time":ts,"equity":cash})
                continue
            # Use sweep candle extreme as invalidation reference.
            stop = float(row["low"] - 0.10*atr) if side == 1 else float(row["high"] + 0.10*atr)
            distance = abs(entry-stop)
            if distance <= 0:
                curve.append({"time":ts,"equity":cash})
                continue
            risk_cash = cash * risk_pct / 100
            qty = risk_cash / distance
            target = entry + side * distance * rr
            position = {"entry_time":ts,"side":side,"entry":entry,"stop":stop,
                        "target":target,"qty":qty,"risk_cash":risk_cash,
                        "reason":row["signal_reason"]}
            day_count += 1

        curve.append({"time":ts,"equity":cash})

    trades_df = pd.DataFrame(trades)
    curve_df = pd.DataFrame(curve).drop_duplicates("time").set_index("time") if curve else pd.DataFrame()
    if len(trades_df):
        wins = (trades_df.pnl > 0).sum()
        gross_profit = trades_df.loc[trades_df.pnl > 0, "pnl"].sum()
        gross_loss = -trades_df.loc[trades_df.pnl < 0, "pnl"].sum()
        stats = {
            "Trades":len(trades_df),
            "Win rate %":100*wins/len(trades_df),
            "Net P&L":trades_df.pnl.sum(),
            "Profit factor":gross_profit/gross_loss if gross_loss else float("inf"),
            "Max drawdown %":100*((curve_df.equity/curve_df.equity.cummax())-1).min(),
            "Ending equity":cash
        }
    else:
        stats = {"Trades":0,"Win rate %":0,"Net P&L":0,"Profit factor":0,
                 "Max drawdown %":0,"Ending equity":cash}
    return x, trades_df, curve_df, stats
