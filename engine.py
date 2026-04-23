# =============================================================================
# engine.py
# MNQ Backtest — Core Backtest Engine
# Implements the main loop, position management, exit simulation, and
# trade recording exactly as specified in Sections 6, 4, and 5 of the MD doc.
# =============================================================================

import pandas as pd
import numpy as np
from datetime import date, time, datetime
from typing import Optional

from config import (
    TICK_SIZE, TICK_VALUE, CONTRACTS,
    STOP_POINTS, TARGET_POINTS,
    SLIPPAGE_POINTS, COMMISSION_RT,
    MAX_TRADES_PER_DAY, DAILY_LOSS_LIMIT,
    FORCE_EXIT_TIME, LAST_ENTRY, SESSION_START,
    WARMUP_BARS_A, WARMUP_BARS_B, WARMUP_BARS_C,
    STRATEGY_A, STRATEGY_B, STRATEGY_C,
)
from indicators import (
    apply_strategy_a_indicators,
    apply_strategy_b_indicators,
    apply_strategy_c_indicators,
    ema_crossed_above, ema_crossed_below,
    rsi_was_below, rsi_was_above,
    macd_crossed_above, macd_crossed_below,
    histogram_flipped_positive, histogram_flipped_negative,
    sar_flipped_bullish, sar_flipped_bearish,
)


# -----------------------------------------------------------------------------
# POSITION  (open trade state)
# -----------------------------------------------------------------------------

class Position:
    def __init__(self, direction, entry_bar_idx, entry_ts,
                 entry_price, stop_price, target_price,
                 strategy, signal_tier=None):
        self.direction      = direction       # 'long' or 'short'
        self.entry_bar_idx  = entry_bar_idx
        self.entry_ts       = entry_ts
        self.entry_price    = entry_price     # actual fill (with slippage)
        self.stop_price     = stop_price
        self.target_price   = target_price
        self.strategy       = strategy        # 'A' or 'B'
        self.signal_tier    = signal_tier     # Strategy B: 1 or 2


# -----------------------------------------------------------------------------
# TRADE RECORD  (closed trade result)
# -----------------------------------------------------------------------------

def make_trade_record(position: Position,
                      exit_ts, exit_price, exit_reason,
                      bars_in_trade) -> dict:
    """
    Build a fully populated trade record dict as specified in Section 6.
    Calculates gross ticks, commission, slippage, and net P&L.
    """
    if position.direction == 'long':
        gross_points = exit_price - position.entry_price
    else:
        gross_points = position.entry_price - exit_price

    gross_ticks   = gross_points / TICK_SIZE
    gross_dollars = gross_points * (TICK_VALUE / TICK_SIZE) * CONTRACTS

    # Slippage already baked into entry_price and exit_price by the engine.
    # Commission deducted here.
    net_dollars = gross_dollars - COMMISSION_RT

    return {
        'strategy'       : position.strategy,
        'direction'      : position.direction,
        'entry_timestamp': position.entry_ts,
        'exit_timestamp' : exit_ts,
        'entry_price'    : position.entry_price,
        'exit_price'     : exit_price,
        'exit_reason'    : exit_reason,          # 'target' | 'stop' | 'session_end'
        'gross_ticks'    : round(gross_ticks, 2),
        'gross_dollars'  : round(gross_dollars, 2),
        'commission'     : COMMISSION_RT,
        'net_pnl'        : round(net_dollars, 2),
        'bars_in_trade'  : bars_in_trade,
        'day_of_week'    : position.entry_ts.weekday(),  # 0=Mon, 4=Fri
        'entry_time'     : position.entry_ts.time(),
        'signal_tier'    : position.signal_tier,
    }


# -----------------------------------------------------------------------------
# EXIT SIMULATION  (bar-level, as per Section 6)
# -----------------------------------------------------------------------------

def check_exits(position: Position, bar: pd.Series):
    """
    Check if stop or target was hit during this bar.
    Conservative rule: if both are hit in the same bar, assume STOP hit first.

    Returns: (exit_reason, exit_price) or (None, None) if no exit.

    Slippage on exit: 1 tick worse than the actual stop/target level.
    For longs:  stop exit  = stop_price  - SLIPPAGE  (filled lower)
                target exit = target_price - SLIPPAGE  (filled lower than limit)
    For shorts: stop exit  = stop_price  + SLIPPAGE  (filled higher)
                target exit = target_price + SLIPPAGE  (filled higher than limit)
    """
    if position.direction == 'long':
        stop_hit   = bar['low']  <= position.stop_price
        target_hit = bar['high'] >= position.target_price

        if stop_hit and target_hit:
            # Conservative: stop first
            return 'stop', position.stop_price - SLIPPAGE_POINTS
        if stop_hit:
            return 'stop', position.stop_price - SLIPPAGE_POINTS
        if target_hit:
            return 'target', position.target_price - SLIPPAGE_POINTS

    elif position.direction == 'short':
        stop_hit   = bar['high'] >= position.stop_price
        target_hit = bar['low']  <= position.target_price

        if stop_hit and target_hit:
            return 'stop', position.stop_price + SLIPPAGE_POINTS
        if stop_hit:
            return 'stop', position.stop_price + SLIPPAGE_POINTS
        if target_hit:
            return 'target', position.target_price + SLIPPAGE_POINTS

    return None, None


def force_close(position: Position, bar: pd.Series):
    """
    Force-close a position at session end (10:28 AM CT).
    Uses bar close price with 1 tick slippage.
    """
    if position.direction == 'long':
        exit_price = bar['close'] - SLIPPAGE_POINTS
    else:
        exit_price = bar['close'] + SLIPPAGE_POINTS
    return 'session_end', exit_price


# -----------------------------------------------------------------------------
# STRATEGY A SIGNAL — EMA Cross + RSI
# Returns 'long', 'short', or None
# -----------------------------------------------------------------------------

def strategy_a_signal(df: pd.DataFrame, i: int, params: dict) -> Optional[str]:
    """
    Evaluate Strategy A entry conditions at bar index i.
    All conditions must pass for a signal.  Section 4 of MD doc.
    """
    if i < max(params['fast_ema'], params['slow_ema'], params['rsi_period']) + params['cross_lookback']:
        return None

    ema_fast = df['ema_fast'].values
    ema_slow = df['ema_slow'].values
    rsi_arr  = df['rsi'].values

    # Skip if any indicator value is NaN at current bar
    if np.isnan(ema_fast[i]) or np.isnan(ema_slow[i]) or np.isnan(rsi_arr[i]):
        return None
    if i >= 1 and (np.isnan(rsi_arr[i - 1])):
        return None

    # Session time check
    bar_time = df.index[i].time()
    if not (SESSION_START <= bar_time <= LAST_ENTRY):
        return None

    # ---------- LONG CONDITIONS ----------
    cond1_long = ema_crossed_above(ema_fast, ema_slow, i, params['cross_lookback'])
    cond2_long = rsi_was_below(rsi_arr, i, params['rsi_oversold'], params['rsi_lookback'])
    cond3_long = (i >= 1) and (rsi_arr[i] > rsi_arr[i - 1])
    cond4      = abs(ema_fast[i] - ema_slow[i]) > params['ema_separation']

    if cond1_long and cond2_long and cond3_long and cond4:
        return 'long'

    # ---------- SHORT CONDITIONS ----------
    cond1_short = ema_crossed_below(ema_fast, ema_slow, i, params['cross_lookback'])
    cond2_short = rsi_was_above(rsi_arr, i, params['rsi_overbought'], params['rsi_lookback'])
    cond3_short = (i >= 1) and (rsi_arr[i] < rsi_arr[i - 1])

    if cond1_short and cond2_short and cond3_short and cond4:
        return 'short'

    return None


# -----------------------------------------------------------------------------
# STRATEGY B SIGNAL — MACD + RSI
# Returns ('long', tier), ('short', tier), or (None, None)
# -----------------------------------------------------------------------------

def strategy_b_signal(df: pd.DataFrame, i: int, params: dict):
    """
    Evaluate Strategy B entry conditions at bar index i.
    Returns (direction, tier) where tier is 1 (MACD in trend direction)
    or 2 (MACD against trend). Section 5 of MD doc.
    """
    min_bars = params['macd_slow'] + params['macd_signal'] + params['cross_lookback']
    if i < min_bars:
        return None, None

    macd_line   = df['macd_line'].values
    signal_line = df['signal_line'].values
    hist        = df['histogram'].values
    rsi_arr     = df['rsi'].values

    if any(np.isnan(v) for v in [macd_line[i], signal_line[i], hist[i], rsi_arr[i]]):
        return None, None
    if i >= 1 and np.isnan(rsi_arr[i - 1]):
        return None, None

    bar_time = df.index[i].time()
    if not (SESSION_START <= bar_time <= LAST_ENTRY):
        return None, None

    # Find the cross bar within lookback — histogram size check on the cross bar
    def find_cross_bar_above(lookback):
        for offset in range(lookback):
            k = i - offset
            if k < 1:
                break
            if (macd_line[k] > signal_line[k]) and (macd_line[k-1] <= signal_line[k-1]):
                return k
        return None

    def find_cross_bar_below(lookback):
        for offset in range(lookback):
            k = i - offset
            if k < 1:
                break
            if (macd_line[k] < signal_line[k]) and (macd_line[k-1] >= signal_line[k-1]):
                return k
        return None

    # ---------- LONG CONDITIONS ----------
    cross_bar_long = find_cross_bar_above(params['cross_lookback'])
    if cross_bar_long is not None:
        # c2: histogram turned positive at or after cross bar
        hist_positive_since_cross = any(
            hist[j] > 0 for j in range(cross_bar_long, i + 1)
            if not np.isnan(hist[j])
        )
        # c3: histogram reached minimum size at some point since cross
        hist_size_reached = any(
            abs(hist[j]) >= params['hist_min_size'] for j in range(cross_bar_long, i + 1)
            if not np.isnan(hist[j])
        )
        # c4: RSI not overbought AND showing any upward movement in lookback
        rsi_ok_long = (rsi_arr[i] < params['rsi_upper'])
        # c5: RSI was below threshold in recent bars
        c5_long = rsi_was_below(rsi_arr, i, params['rsi_os_threshold'], params['rsi_lookback'])

        if hist_positive_since_cross and hist_size_reached and rsi_ok_long and c5_long:
            tier = 1 if macd_line[i] > 0 else 2
            return 'long', tier

    # ---------- SHORT CONDITIONS ----------
    cross_bar_short = find_cross_bar_below(params['cross_lookback'])
    if cross_bar_short is not None:
        hist_negative_since_cross = any(
            hist[j] < 0 for j in range(cross_bar_short, i + 1)
            if not np.isnan(hist[j])
        )
        hist_size_reached = any(
            abs(hist[j]) >= params['hist_min_size'] for j in range(cross_bar_short, i + 1)
            if not np.isnan(hist[j])
        )
        rsi_ok_short = (rsi_arr[i] > params['rsi_lower'])
        c5_short = rsi_was_above(rsi_arr, i, params['rsi_ob_threshold'], params['rsi_lookback'])

        if hist_negative_since_cross and hist_size_reached and rsi_ok_short and c5_short:
            tier = 1 if macd_line[i] < 0 else 2
            return 'short', tier

    return None, None


# -----------------------------------------------------------------------------
# OPEN POSITION  (builds the Position object on bar[i+1] open)
# -----------------------------------------------------------------------------

def open_position(direction: str, next_bar: pd.Series,
                  strategy: str, signal_tier=None) -> Position:
    """
    Enter at next_bar open with 1 tick slippage.
    Set stop and target from the actual fill price.
    """
    if direction == 'long':
        fill  = next_bar['open'] + SLIPPAGE_POINTS   # 1 tick worse
        stop  = fill - STOP_POINTS
        tgt   = fill + TARGET_POINTS
    else:
        fill  = next_bar['open'] - SLIPPAGE_POINTS   # 1 tick worse
        stop  = fill + STOP_POINTS
        tgt   = fill - TARGET_POINTS

    # entry_ts is set by caller after open_position returns
    return Position(
        direction     = direction,
        entry_bar_idx = None,
        entry_ts      = None,          # overwritten by caller
        entry_price   = fill,
        stop_price    = stop,
        target_price  = tgt,
        strategy      = strategy,
        signal_tier   = signal_tier,
    )


# -----------------------------------------------------------------------------
# MAIN BACKTEST LOOP  (one strategy, full dataset of daily sessions)
# -----------------------------------------------------------------------------

def run_backtest(sessions: dict, strategy: str, params: dict = None) -> list:
    """
    Run the full backtest over all trading days.

    Args:
        sessions: dict of {date: DataFrame} from data_loader.get_daily_sessions()
        strategy: 'A' or 'B'
        params:   parameter dict (defaults to config.STRATEGY_A or STRATEGY_B)

    Returns:
        List of trade record dicts.
    """
    if params is None:
        if strategy == 'A':
            params = STRATEGY_A
        elif strategy == 'B':
            params = STRATEGY_B
        else:
            params = STRATEGY_C

    if strategy == 'A':
        warmup = WARMUP_BARS_A
    elif strategy == 'B':
        warmup = WARMUP_BARS_B
    else:
        warmup = WARMUP_BARS_C
    all_trades = []

    for trading_date, day_df in sorted(sessions.items()):
        trades = _run_day(day_df, strategy, params, warmup)
        all_trades.extend(trades)

    return all_trades


# -----------------------------------------------------------------------------
# SINGLE DAY LOOP
# -----------------------------------------------------------------------------

def _run_day(day_df: pd.DataFrame, strategy: str,
             params: dict, warmup: int) -> list:
    """
    Execute the backtest for a single trading day.
    Resets all state (position, trade count, daily P&L) at the start.
    """
    # Apply indicators fresh for this day only
    if strategy == 'A':
        df = apply_strategy_a_indicators(day_df, params)
    elif strategy == 'B':
        df = apply_strategy_b_indicators(day_df, params)
    else:
        df = apply_strategy_c_indicators(day_df, params)

    trades_today  = 0
    daily_pnl     = 0.0
    position      = None
    day_trades    = []
    bars          = df.reset_index()   # integer-indexed for clean array access
    n             = len(bars)

    for i in range(warmup, n):
        bar     = bars.iloc[i]
        bar_ts  = bar['timestamp']
        bar_t   = pd.Timestamp(bar_ts).time()

        # ---- FORCE CLOSE at session end ----
        if bar_t >= FORCE_EXIT_TIME and position is not None:
            reason, exit_px = force_close(position, bar)
            record = make_trade_record(
                position, bar['timestamp'], exit_px, reason,
                bars_in_trade=i - position.entry_bar_idx
            )
            day_trades.append(record)
            daily_pnl += record['net_pnl']
            position = None
            break   # done for the day

        # ---- CHECK EXITS if in a position ----
        if position is not None:
            reason, exit_px = check_exits(position, bar)
            if reason:
                record = make_trade_record(
                    position, bar['timestamp'], exit_px, reason,
                    bars_in_trade=i - position.entry_bar_idx
                )
                day_trades.append(record)
                daily_pnl += record['net_pnl']
                position = None
            continue   # don't look for new entries while in a trade

        # ---- ENTRY GATE checks ----
        if trades_today >= MAX_TRADES_PER_DAY:
            continue
        if daily_pnl <= DAILY_LOSS_LIMIT:
            continue
        if bar_t > LAST_ENTRY:
            continue

        # ---- NEED a next bar to enter on ----
        if i + 1 >= n:
            continue

        next_bar = bars.iloc[i + 1]

        # ---- GENERATE SIGNAL ----
        if strategy == 'A':
            direction = strategy_a_signal(df, i, params)
            tier      = None
        elif strategy == 'B':
            direction, tier = strategy_b_signal(df, i, params)
        else:
            direction = strategy_c_signal(df, i, params)
            tier      = None

        if direction is None:
            continue

        # ---- OPEN POSITION ----
        position = open_position(direction, next_bar, strategy, tier)
        position.entry_bar_idx = i + 1
        position.entry_ts = next_bar['timestamp']
        trades_today += 1

    # Handle position still open at end of day data (shouldn't happen with force exit)
    if position is not None and len(bars) > 0:
        last_bar = bars.iloc[-1]
        reason, exit_px = force_close(position, last_bar)
        record = make_trade_record(
            position, last_bar['timestamp'], exit_px, reason,
            bars_in_trade=len(bars) - 1 - position.entry_bar_idx
        )
        day_trades.append(record)

    return day_trades


# -----------------------------------------------------------------------------
# STRATEGY C SIGNAL — Parabolic SAR + EMA + RSI
# Returns 'long', 'short', or None
# -----------------------------------------------------------------------------

def strategy_c_signal(df: pd.DataFrame, i: int, params: dict) -> str | None:
    """
    Evaluate Strategy C entry conditions at bar index i.

    Long:  SAR flips bullish + price near 20 EMA + RSI below 55 + RSI turning up
           Optional: price above 50 EMA trend filter (use_trend_filter param)
    Short: SAR flips bearish + price near 20 EMA + RSI above 45 + RSI turning down
           Optional: price below 50 EMA trend filter
    """
    min_bars = params['slow_ema'] + params['sar_lookback'] + 2
    if i < min_bars:
        return None

    sar_dir  = df['sar_dir'].values
    ema_fast = df['ema_fast'].values
    ema_slow = df['ema_slow'].values
    rsi_arr  = df['rsi'].values
    close    = df['close'].values

    if any(np.isnan(v) for v in [ema_fast[i], ema_slow[i], rsi_arr[i]]):
        return None
    if i >= 1 and np.isnan(rsi_arr[i - 1]):
        return None

    bar_time = df.index[i].time()
    if not (SESSION_START <= bar_time <= LAST_ENTRY):
        return None

    price     = close[i]
    proximity = params['ema_proximity']
    use_trend = params.get('use_trend_filter', False)

    # ---------- LONG CONDITIONS ----------
    c1_long = (price > ema_slow[i]) if use_trend else True
    c2_long = sar_flipped_bullish(sar_dir, i, params['sar_lookback'])
    c3_long = sar_dir[i] == 1
    c4_long = abs(price - ema_fast[i]) <= proximity
    c5_long = rsi_arr[i] < params['rsi_oversold']
    c6_long = (i >= 1) and (rsi_arr[i] > rsi_arr[i - 1])

    if c1_long and c2_long and c3_long and c4_long and c5_long and c6_long:
        return 'long'

    # ---------- SHORT CONDITIONS ----------
    c1_short = (price < ema_slow[i]) if use_trend else True
    c2_short = sar_flipped_bearish(sar_dir, i, params['sar_lookback'])
    c3_short = sar_dir[i] == -1
    c4_short = abs(price - ema_fast[i]) <= proximity
    c5_short = rsi_arr[i] > params['rsi_overbought']
    c6_short = (i >= 1) and (rsi_arr[i] < rsi_arr[i - 1])

    if c1_short and c2_short and c3_short and c4_short and c5_short and c6_short:
        return 'short'

    return None
