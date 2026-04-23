"""
Backtest two MNQ Opening Range strategies from test_2.md
using 20-second bar data from mnq_20sec.csv.

Strategy 1: Opening Range Break + Immediate FVG Entry
Strategy 2: Opening Range Break + FVG Retest Entry
"""

import pandas as pd
import numpy as np
from datetime import time

# ── MNQ contract specs ──────────────────────────────────────────────
TICK_SIZE = 0.25
DOLLAR_PER_POINT = 2.0  # MNQ = $2 per point ($0.50 per tick)
SL_BUFFER_TICKS = 2     # buffer beyond range for stop loss (in ticks)
STARTING_BALANCE = 1000.0

# ── Load & prepare data ────────────────────────────────────────────
df = pd.read_csv("mnq_20sec.csv")
df["ts_event"] = pd.to_datetime(df["ts_event"], utc=True)
df["ts_event"] = df["ts_event"].dt.tz_convert("US/Eastern")
df.set_index("ts_event", inplace=True)
df.sort_index(inplace=True)

# ── Resample helpers ────────────────────────────────────────────────
def resample_ohlcv(data, freq):
    return data.resample(freq).agg({
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum",
    }).dropna()

bars_1m = resample_ohlcv(df, "1min")
bars_5m = resample_ohlcv(df, "5min")
bars_15m = resample_ohlcv(df, "15min")

# ── FVG detection on 1-minute bars ──────────────────────────────────
def detect_fvgs(bars):
    """Return a DataFrame of FVGs with columns: time, direction, gap_top, gap_bottom."""
    fvgs = []
    arr = bars.reset_index()
    for i in range(2, len(arr)):
        c1 = arr.iloc[i - 2]
        c2 = arr.iloc[i - 1]
        c3 = arr.iloc[i]

        bull1 = c1["close"] > c1["open"]
        bull2 = c2["close"] > c2["open"]
        bull3 = c3["close"] > c3["open"]
        bear1 = c1["close"] < c1["open"]
        bear2 = c2["close"] < c2["open"]
        bear3 = c3["close"] < c3["open"]

        # Bullish FVG: all 3 bullish, gap between low of c3 and high of c1
        if bull1 and bull2 and bull3 and c3["low"] > c1["high"]:
            fvgs.append({
                "time": c3.name if isinstance(c3.name, pd.Timestamp) else arr.iloc[i]["ts_event"],
                "direction": "bull",
                "gap_top": c3["low"],
                "gap_bottom": c1["high"],
                "candle3_close": c3["close"],
            })
        # Bearish FVG: all 3 bearish, gap between high of c3 and low of c1
        elif bear1 and bear2 and bear3 and c3["high"] < c1["low"]:
            fvgs.append({
                "time": c3.name if isinstance(c3.name, pd.Timestamp) else arr.iloc[i]["ts_event"],
                "direction": "bear",
                "gap_top": c1["low"],
                "gap_bottom": c3["high"],
                "candle3_close": c3["close"],
            })

    return pd.DataFrame(fvgs)


# ── Strategy 1: Opening Range Break + Immediate Entry ───────────────
def run_strategy_1(bars_1m, bars_5m):
    trades = []
    trading_days = bars_1m.index.normalize().unique()

    for day in trading_days:
        # First 5-min candle at market open (9:30 ET)
        open_bar = bars_5m[(bars_5m.index.normalize() == day) &
                           (bars_5m.index.time >= time(9, 30)) &
                           (bars_5m.index.time < time(9, 35))]
        if open_bar.empty:
            continue
        open_bar = open_bar.iloc[0]
        range_high = open_bar["high"]
        range_low = open_bar["low"]

        # Get 1-min bars for the day AFTER the opening range
        day_bars = bars_1m[(bars_1m.index.normalize() == day) &
                           (bars_1m.index.time >= time(9, 35))]
        if len(day_bars) < 3:
            continue

        # Detect FVGs on the day's 1-min bars
        fvg_list = detect_fvgs(day_bars)
        if fvg_list.empty:
            continue

        trade_taken = False
        for _, fvg in fvg_list.iterrows():
            if trade_taken:
                break

            fvg_time = fvg["time"]

            # Bullish FVG that breaks above range high
            if fvg["direction"] == "bull" and fvg["candle3_close"] > range_high:
                # Entry on next candle after FVG
                future = day_bars[day_bars.index > fvg_time]
                if future.empty:
                    continue
                entry_bar = future.iloc[0]
                entry_price = entry_bar["open"]
                stop_loss = range_low - SL_BUFFER_TICKS * TICK_SIZE
                risk = entry_price - stop_loss
                take_profit = entry_price + 2 * risk  # 1:2 R:R

                # Simulate bar-by-bar
                result = simulate_trade(future, entry_price, stop_loss, take_profit, "long")
                if result is not None:
                    trades.append(result)
                    trade_taken = True

            # Bearish FVG that breaks below range low
            elif fvg["direction"] == "bear" and fvg["candle3_close"] < range_low:
                future = day_bars[day_bars.index > fvg_time]
                if future.empty:
                    continue
                entry_bar = future.iloc[0]
                entry_price = entry_bar["open"]
                stop_loss = range_high + SL_BUFFER_TICKS * TICK_SIZE
                risk = stop_loss - entry_price
                take_profit = entry_price - 2 * risk

                result = simulate_trade(future, entry_price, stop_loss, take_profit, "short")
                if result is not None:
                    trades.append(result)
                    trade_taken = True

    return pd.DataFrame(trades)


# ── Strategy 2: Opening Range Break + FVG Retest ────────────────────
def run_strategy_2(bars_1m, bars_5m, bars_15m):
    trades = []
    trading_days = bars_1m.index.normalize().unique()

    for day in trading_days:
        # Opening range = first 15 minutes (9:30-9:45 ET)
        range_bars = bars_1m[(bars_1m.index.normalize() == day) &
                             (bars_1m.index.time >= time(9, 30)) &
                             (bars_1m.index.time < time(9, 45))]
        if range_bars.empty:
            continue
        range_high = range_bars["high"].max()
        range_low = range_bars["low"].min()

        # 1-min bars after the range
        day_bars = bars_1m[(bars_1m.index.normalize() == day) &
                           (bars_1m.index.time >= time(9, 45))]
        if len(day_bars) < 5:
            continue

        # Get previous 15m highs/lows for TP target
        prev_15m = bars_15m[(bars_15m.index.normalize() == day) &
                            (bars_15m.index.time < time(9, 30))]

        # Detect FVGs
        fvg_list = detect_fvgs(day_bars)
        if fvg_list.empty:
            continue

        trade_taken = False
        for _, fvg in fvg_list.iterrows():
            if trade_taken:
                break

            fvg_time = fvg["time"]

            # Bullish breakout + FVG above range high
            if fvg["direction"] == "bull" and fvg["candle3_close"] > range_high:
                # Wait for retest: price must come back into FVG zone
                future = day_bars[day_bars.index > fvg_time]
                entry_price = None
                entry_idx = None
                for j in range(len(future)):
                    bar = future.iloc[j]
                    # Price retests into FVG zone (low dips into gap)
                    if bar["low"] <= fvg["gap_top"]:
                        # Rejection = candle closes above FVG bottom (still bullish)
                        if bar["close"] > fvg["gap_bottom"]:
                            # Enter on next candle
                            if j + 1 < len(future):
                                entry_bar = future.iloc[j + 1]
                                entry_price = entry_bar["open"]
                                entry_idx = j + 1
                            break

                if entry_price is None:
                    continue

                stop_loss = fvg["gap_bottom"] - SL_BUFFER_TICKS * TICK_SIZE
                risk = entry_price - stop_loss

                # TP = next 15m high above entry, or 1:2 fallback
                tp_target = entry_price + 2 * risk
                day_15m = bars_15m[(bars_15m.index.normalize() == day) &
                                   (bars_15m.index > fvg_time)]
                if not day_15m.empty:
                    potential = day_15m["high"].max()
                    if potential > entry_price + risk:
                        tp_target = potential

                remaining = future.iloc[entry_idx:]
                result = simulate_trade(remaining, entry_price, stop_loss, tp_target, "long")
                if result is not None:
                    trades.append(result)
                    trade_taken = True

            # Bearish breakout + FVG below range low
            elif fvg["direction"] == "bear" and fvg["candle3_close"] < range_low:
                future = day_bars[day_bars.index > fvg_time]
                entry_price = None
                entry_idx = None
                for j in range(len(future)):
                    bar = future.iloc[j]
                    if bar["high"] >= fvg["gap_bottom"]:
                        if bar["close"] < fvg["gap_top"]:
                            if j + 1 < len(future):
                                entry_bar = future.iloc[j + 1]
                                entry_price = entry_bar["open"]
                                entry_idx = j + 1
                            break

                if entry_price is None:
                    continue

                stop_loss = fvg["gap_top"] + SL_BUFFER_TICKS * TICK_SIZE
                risk = stop_loss - entry_price

                tp_target = entry_price - 2 * risk
                day_15m = bars_15m[(bars_15m.index.normalize() == day) &
                                   (bars_15m.index < fvg_time)]
                if not day_15m.empty:
                    potential = day_15m["low"].min()
                    if potential < entry_price - risk:
                        tp_target = potential

                remaining = future.iloc[entry_idx:]
                result = simulate_trade(remaining, entry_price, stop_loss, tp_target, "short")
                if result is not None:
                    trades.append(result)
                    trade_taken = True

    return pd.DataFrame(trades)


# ── Trade simulator ─────────────────────────────────────────────────
def simulate_trade(bars, entry, sl, tp, direction):
    """Walk bars after entry; return trade result dict or None."""
    for i in range(len(bars)):
        bar = bars.iloc[i]
        if direction == "long":
            # Check SL first (conservative)
            if bar["low"] <= sl:
                pnl = sl - entry
                return {"direction": direction, "entry": entry, "sl": sl, "tp": tp,
                        "exit": sl, "pnl_pts": pnl, "result": "loss",
                        "date": bars.index[i]}
            if bar["high"] >= tp:
                pnl = tp - entry
                return {"direction": direction, "entry": entry, "sl": sl, "tp": tp,
                        "exit": tp, "pnl_pts": pnl, "result": "win",
                        "date": bars.index[i]}
        else:  # short
            if bar["high"] >= sl:
                pnl = entry - sl
                return {"direction": direction, "entry": entry, "sl": sl, "tp": tp,
                        "exit": sl, "pnl_pts": pnl, "result": "loss",
                        "date": bars.index[i]}
            if bar["low"] <= tp:
                pnl = entry - tp
                return {"direction": direction, "entry": entry, "sl": sl, "tp": tp,
                        "exit": tp, "pnl_pts": pnl, "result": "win",
                        "date": bars.index[i]}
    # End of day — close at last bar close
    last = bars.iloc[-1]["close"]
    pnl = (last - entry) if direction == "long" else (entry - last)
    result = "win" if pnl > 0 else "loss"
    return {"direction": direction, "entry": entry, "sl": sl, "tp": tp,
            "exit": last, "pnl_pts": pnl, "result": result,
            "date": bars.index[-1]}


# ── Report helper ───────────────────────────────────────────────────
def print_report(name, trades_df, starting_balance):
    print(f"\n{'='*60}")
    print(f"  {name}")
    print(f"{'='*60}")

    if trades_df.empty:
        print("  No trades generated.\n")
        return

    total = len(trades_df)
    wins = (trades_df["result"] == "win").sum()
    losses = total - wins
    win_pct = wins / total * 100

    trades_df["pnl_dollars"] = trades_df["pnl_pts"] * DOLLAR_PER_POINT
    total_pnl = trades_df["pnl_dollars"].sum()
    final_balance = starting_balance + total_pnl

    avg_win = trades_df.loc[trades_df["result"] == "win", "pnl_dollars"].mean() if wins else 0
    avg_loss = trades_df.loc[trades_df["result"] == "loss", "pnl_dollars"].mean() if losses else 0
    max_win = trades_df["pnl_dollars"].max()
    max_loss = trades_df["pnl_dollars"].min()

    # Equity curve & drawdown
    equity = starting_balance + trades_df["pnl_dollars"].cumsum()
    peak = equity.cummax()
    drawdown = equity - peak
    max_dd = drawdown.min()

    print(f"  Total Trades:      {total}")
    print(f"  Wins:              {wins}  ({win_pct:.1f}%)")
    print(f"  Losses:            {losses}  ({100 - win_pct:.1f}%)")
    print(f"  ---")
    print(f"  Avg Win:           ${avg_win:>+.2f}")
    print(f"  Avg Loss:          ${avg_loss:>+.2f}")
    print(f"  Max Win:           ${max_win:>+.2f}")
    print(f"  Max Loss:          ${max_loss:>+.2f}")
    print(f"  ---")
    print(f"  Starting Balance:  ${starting_balance:,.2f}")
    print(f"  Total P&L:         ${total_pnl:>+,.2f}")
    print(f"  Final Balance:     ${final_balance:>,.2f}")
    print(f"  Return:            {(final_balance / starting_balance - 1) * 100:>+.1f}%")
    print(f"  Max Drawdown:      ${max_dd:>,.2f}")
    print()

    # Per-trade log
    print(f"  {'Date':<22} {'Dir':<6} {'Entry':>10} {'Exit':>10} {'P&L':>10} {'Result'}")
    print(f"  {'-'*22} {'-'*6} {'-'*10} {'-'*10} {'-'*10} {'-'*6}")
    for _, t in trades_df.iterrows():
        d = t["date"].strftime("%Y-%m-%d %H:%M")
        print(f"  {d:<22} {t['direction']:<6} {t['entry']:>10.2f} {t['exit']:>10.2f} "
              f"${t['pnl_dollars']:>+9.2f} {t['result']}")
    print()


# ── Run ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\nBacktesting MNQ strategies from test_2.md")
    print(f"Data: mnq_20sec.csv | Period: {df.index[0].date()} to {df.index[-1].date()}")
    print(f"Starting balance: ${STARTING_BALANCE:,.2f} | Contract: 1 MNQ")

    s1_trades = run_strategy_1(bars_1m, bars_5m)
    print_report("Strategy 1: Opening Range Break + Immediate FVG Entry", s1_trades, STARTING_BALANCE)

    s2_trades = run_strategy_2(bars_1m, bars_5m, bars_15m)
    print_report("Strategy 2: Opening Range Break + FVG Retest Entry", s2_trades, STARTING_BALANCE)

    # Combined summary
    print("=" * 60)
    print("  COMBINED SUMMARY")
    print("=" * 60)
    for label, tdf in [("Strategy 1", s1_trades), ("Strategy 2", s2_trades)]:
        if tdf.empty:
            print(f"  {label}: No trades")
            continue
        tdf["pnl_dollars"] = tdf["pnl_pts"] * DOLLAR_PER_POINT
        w = (tdf["result"] == "win").sum()
        t = len(tdf)
        pnl = tdf["pnl_dollars"].sum()
        print(f"  {label}: {w}/{t} wins ({w/t*100:.1f}%) | "
              f"P&L: ${pnl:>+,.2f} | Final: ${STARTING_BALANCE + pnl:>,.2f}")
    print()
