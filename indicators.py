# =============================================================================
# indicators.py
# MNQ Backtest — Technical Indicator Calculations
# Implements EMA (Wilder's), RSI (Wilder's smoothing), and MACD exactly
# as specified in MNQ_Backtest_Strategies.md Sections 4 and 5.
# All calculations use only close prices and look backward only — no lookahead.
# =============================================================================

import numpy as np
import pandas as pd


# -----------------------------------------------------------------------------
# EMA  (Exponential Moving Average)
# Formula: EMA_t = Close_t × α + EMA_(t-1) × (1 - α)
#          where α = 2 / (period + 1)
# -----------------------------------------------------------------------------

def ema(series: pd.Series, period: int) -> pd.Series:
    """
    Standard EMA using pandas ewm (which matches the formula exactly).
    adjust=False ensures the recursive formula is used, not the weighted sum.
    Returns NaN for the first (period - 1) values.
    """
    return series.ewm(span=period, adjust=False, min_periods=period).mean()


# -----------------------------------------------------------------------------
# RSI  (Relative Strength Index — Wilder's Smoothing)
# As specified in Section 4 of the strategy document.
# First RS = simple average of first N gains / simple average of first N losses.
# Subsequent RS uses Wilder's smoothing (equivalent to EMA with α = 1/period).
# -----------------------------------------------------------------------------

def rsi(series: pd.Series, period: int) -> pd.Series:
    """
    RSI using Wilder's smoothing method (not simple moving average).
    Returns values in range [0, 100]. NaN for the first `period` bars.
    """
    delta  = series.diff()
    gain   = delta.clip(lower=0)
    loss   = (-delta).clip(lower=0)

    # Wilder's smoothing = EMA with alpha = 1/period
    alpha  = 1.0 / period
    avg_gain = gain.ewm(alpha=alpha, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=alpha, adjust=False, min_periods=period).mean()

    rs  = avg_gain / avg_loss.replace(0, np.nan)
    rsi_values = 100.0 - (100.0 / (1.0 + rs))

    # When avg_loss is 0 and avg_gain > 0, RSI = 100
    rsi_values = rsi_values.where(avg_loss != 0, 100.0)
    # When both are 0 (no movement), RSI = 50 (neutral)
    rsi_values = rsi_values.where(~(avg_gain.eq(0) & avg_loss.eq(0)), 50.0)

    return rsi_values


# -----------------------------------------------------------------------------
# MACD  (Moving Average Convergence Divergence)
# MACD Line   = EMA(fast) - EMA(slow)
# Signal Line = EMA(MACD Line, signal_period)
# Histogram   = MACD Line - Signal Line
# -----------------------------------------------------------------------------

def macd(series: pd.Series,
         fast: int = 12,
         slow: int = 26,
         signal: int = 9) -> pd.DataFrame:
    """
    Returns a DataFrame with columns:
        macd_line   — fast EMA minus slow EMA
        signal_line — EMA of macd_line over signal_period bars
        histogram   — macd_line minus signal_line

    NaN values appear for the first (slow + signal - 1) bars.
    """
    ema_fast    = ema(series, fast)
    ema_slow    = ema(series, slow)
    macd_line   = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False, min_periods=signal).mean()
    histogram   = macd_line - signal_line

    return pd.DataFrame({
        'macd_line'   : macd_line,
        'signal_line' : signal_line,
        'histogram'   : histogram,
    }, index=series.index)


# -----------------------------------------------------------------------------
# APPLY INDICATORS TO A DAY'S SESSION BARS
# Call these at the start of each trading day to compute indicator columns.
# State does NOT carry across days — each day is independent.
# -----------------------------------------------------------------------------

def apply_strategy_a_indicators(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    """
    Add EMA9, EMA21, and RSI columns to a single day's session bars.
    Args:
        df:     DataFrame with at least a 'close' column, sorted ascending.
        params: Strategy A parameters dict (from config.STRATEGY_A).
    Returns:
        DataFrame with added columns: ema_fast, ema_slow, rsi
    """
    df = df.copy()
    df['ema_fast'] = ema(df['close'], params['fast_ema'])
    df['ema_slow'] = ema(df['close'], params['slow_ema'])
    df['rsi']      = rsi(df['close'], params['rsi_period'])
    return df


def apply_strategy_b_indicators(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    """
    Add MACD and RSI columns to a single day's session bars.
    Args:
        df:     DataFrame with at least a 'close' column, sorted ascending.
        params: Strategy B parameters dict (from config.STRATEGY_B).
    Returns:
        DataFrame with added columns: macd_line, signal_line, histogram, rsi
    """
    df = df.copy()
    macd_df        = macd(df['close'],
                          fast=params['macd_fast'],
                          slow=params['macd_slow'],
                          signal=params['macd_signal'])
    df['macd_line']   = macd_df['macd_line']
    df['signal_line'] = macd_df['signal_line']
    df['histogram']   = macd_df['histogram']
    df['rsi']         = rsi(df['close'], params['rsi_period'])
    return df


# -----------------------------------------------------------------------------
# SIGNAL DETECTION HELPERS
# All helpers take numpy arrays (via .values) and a current bar index.
# They look BACKWARD only — no lookahead.
# -----------------------------------------------------------------------------

def ema_crossed_above(ema_fast: np.ndarray,
                      ema_slow: np.ndarray,
                      bar_idx: int,
                      lookback: int = 3) -> bool:
    """
    Returns True if ema_fast crossed above ema_slow within the last
    `lookback` bars (inclusive of bar_idx).
    A cross at bar k means: ema_fast[k] > ema_slow[k] AND ema_fast[k-1] <= ema_slow[k-1]
    """
    for offset in range(lookback):
        k = bar_idx - offset
        if k < 1:
            return False
        if (ema_fast[k] > ema_slow[k]) and (ema_fast[k - 1] <= ema_slow[k - 1]):
            return True
    return False


def ema_crossed_below(ema_fast: np.ndarray,
                      ema_slow: np.ndarray,
                      bar_idx: int,
                      lookback: int = 3) -> bool:
    """
    Returns True if ema_fast crossed below ema_slow within the last
    `lookback` bars (inclusive of bar_idx).
    """
    for offset in range(lookback):
        k = bar_idx - offset
        if k < 1:
            return False
        if (ema_fast[k] < ema_slow[k]) and (ema_fast[k - 1] >= ema_slow[k - 1]):
            return True
    return False


def rsi_was_below(rsi_arr: np.ndarray,
                  bar_idx: int,
                  threshold: float,
                  lookback: int = 5) -> bool:
    """
    Returns True if RSI was below `threshold` at any bar in the last
    `lookback` bars (not including current bar).
    Used to check that the move came from an oversold condition.
    """
    start = max(0, bar_idx - lookback)
    window = rsi_arr[start:bar_idx]
    if len(window) == 0:
        return False
    return bool(np.any(window < threshold))


def rsi_was_above(rsi_arr: np.ndarray,
                  bar_idx: int,
                  threshold: float,
                  lookback: int = 5) -> bool:
    """
    Returns True if RSI was above `threshold` at any bar in the last
    `lookback` bars (not including current bar).
    """
    start = max(0, bar_idx - lookback)
    window = rsi_arr[start:bar_idx]
    if len(window) == 0:
        return False
    return bool(np.any(window > threshold))


def macd_crossed_above(macd_line: np.ndarray,
                       signal_line: np.ndarray,
                       bar_idx: int,
                       lookback: int = 3) -> bool:
    """
    Returns True if MACD line crossed above signal line within last `lookback` bars.
    """
    for offset in range(lookback):
        k = bar_idx - offset
        if k < 1:
            return False
        if (macd_line[k] > signal_line[k]) and (macd_line[k - 1] <= signal_line[k - 1]):
            return True
    return False


def macd_crossed_below(macd_line: np.ndarray,
                       signal_line: np.ndarray,
                       bar_idx: int,
                       lookback: int = 3) -> bool:
    """
    Returns True if MACD line crossed below signal line within last `lookback` bars.
    """
    for offset in range(lookback):
        k = bar_idx - offset
        if k < 1:
            return False
        if (macd_line[k] < signal_line[k]) and (macd_line[k - 1] >= signal_line[k - 1]):
            return True
    return False


def histogram_flipped_positive(hist: np.ndarray, bar_idx: int) -> bool:
    """Returns True if histogram just crossed from <= 0 to > 0."""
    if bar_idx < 1:
        return False
    return (hist[bar_idx] > 0) and (hist[bar_idx - 1] <= 0)


def histogram_flipped_negative(hist: np.ndarray, bar_idx: int) -> bool:
    """Returns True if histogram just crossed from >= 0 to < 0."""
    if bar_idx < 1:
        return False
    return (hist[bar_idx] < 0) and (hist[bar_idx - 1] >= 0)


# -----------------------------------------------------------------------------
# PARABOLIC SAR
# Classic Wilder Parabolic SAR calculation.
# Returns a Series of SAR values and a Series of direction (1=long, -1=short).
# -----------------------------------------------------------------------------

def parabolic_sar(high: pd.Series, low: pd.Series,
                  step: float = 0.04, max_af: float = 0.26):
    """
    Compute Parabolic SAR using Wilder's original algorithm.

    Args:
        high:   Series of bar highs
        low:    Series of bar lows
        step:   Acceleration factor increment (e.g. 0.04)
        max_af: Maximum acceleration factor (e.g. 0.26)

    Returns:
        sar_values:  pd.Series — SAR price level for each bar
        sar_dir:     pd.Series — 1 = dots below price (bullish), -1 = dots above (bearish)
    """
    n      = len(high)
    sar    = np.full(n, np.nan)
    direction = np.zeros(n)   # 1 = long (SAR below), -1 = short (SAR above)

    if n < 2:
        return pd.Series(sar, index=high.index), pd.Series(direction, index=high.index)

    high_arr = high.values
    low_arr  = low.values

    # Initialize — start bullish
    sar[0]       = low_arr[0]
    direction[0] = 1
    af           = step
    ep           = high_arr[0]   # extreme point

    for i in range(1, n):
        prev_sar = sar[i - 1]
        prev_dir = direction[i - 1]

        if prev_dir == 1:
            # Currently bullish — SAR is below price
            new_sar = prev_sar + af * (ep - prev_sar)

            # SAR cannot be above the two prior lows
            new_sar = min(new_sar, low_arr[i - 1])
            if i >= 2:
                new_sar = min(new_sar, low_arr[i - 2])

            if low_arr[i] < new_sar:
                # Reversal — flip to bearish
                direction[i] = -1
                sar[i]       = ep          # SAR jumps to the prior EP (highest high)
                ep           = low_arr[i]  # new EP is current low
                af           = step        # reset AF
            else:
                direction[i] = 1
                sar[i]       = new_sar
                if high_arr[i] > ep:
                    ep = high_arr[i]
                    af = min(af + step, max_af)

        else:
            # Currently bearish — SAR is above price
            new_sar = prev_sar + af * (ep - prev_sar)

            # SAR cannot be below the two prior highs
            new_sar = max(new_sar, high_arr[i - 1])
            if i >= 2:
                new_sar = max(new_sar, high_arr[i - 2])

            if high_arr[i] > new_sar:
                # Reversal — flip to bullish
                direction[i] = 1
                sar[i]       = ep           # SAR jumps to prior EP (lowest low)
                ep           = high_arr[i]  # new EP is current high
                af           = step         # reset AF
            else:
                direction[i] = -1
                sar[i]       = new_sar
                if low_arr[i] < ep:
                    ep = low_arr[i]
                    af = min(af + step, max_af)

    return (
        pd.Series(sar, index=high.index, name='sar'),
        pd.Series(direction, index=high.index, name='sar_dir'),
    )


def apply_strategy_c_indicators(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    """
    Add SAR, 20 EMA, 50 EMA, and RSI columns for Strategy C.
    """
    df = df.copy()
    sar_vals, sar_dir = parabolic_sar(df['high'], df['low'],
                                       params['sar_step'], params['sar_max'])
    df['sar']      = sar_vals
    df['sar_dir']  = sar_dir
    df['ema_fast'] = ema(df['close'], params['fast_ema'])   # 20 EMA
    df['ema_slow'] = ema(df['close'], params['slow_ema'])   # 50 EMA
    df['rsi']      = rsi(df['close'], params['rsi_period'])
    return df


def sar_flipped_bullish(sar_dir: np.ndarray, bar_idx: int,
                         lookback: int = 3) -> bool:
    """
    Returns True if SAR flipped from bearish (-1) to bullish (1)
    within the last `lookback` bars.
    A flip at bar k: sar_dir[k] == 1 AND sar_dir[k-1] == -1
    """
    for offset in range(lookback):
        k = bar_idx - offset
        if k < 1:
            return False
        if sar_dir[k] == 1 and sar_dir[k - 1] == -1:
            return True
    return False


def sar_flipped_bearish(sar_dir: np.ndarray, bar_idx: int,
                         lookback: int = 3) -> bool:
    """
    Returns True if SAR flipped from bullish (1) to bearish (-1)
    within the last `lookback` bars.
    """
    for offset in range(lookback):
        k = bar_idx - offset
        if k < 1:
            return False
        if sar_dir[k] == -1 and sar_dir[k - 1] == 1:
            return True
    return False
