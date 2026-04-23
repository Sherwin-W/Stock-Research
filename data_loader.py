# =============================================================================
# data_loader.py
# MNQ Backtest — Data Loading, Validation, and Session Filtering
# =============================================================================

import pandas as pd
import numpy as np
import pytz
from datetime import time
from config import SESSION_START, SESSION_END

CT = pytz.timezone('America/Chicago')
REQUIRED_COLUMNS = {'open', 'high', 'low', 'close', 'volume'}


# -----------------------------------------------------------------------------
# PUBLIC ENTRY POINT
# -----------------------------------------------------------------------------

def load_data(filepath: str, resample_seconds: int = None) -> pd.DataFrame:
    """
    Load MNQ bar data from a CSV file, validate it, localize timestamps to CT,
    and optionally resample to a target bar size.

    Expected CSV columns (case-insensitive):
        timestamp, open, high, low, close, volume

    The timestamp column can be in any format pandas can parse.
    If the data is already in CT, set tz='America/Chicago' in your CSV export.
    If data is in UTC, this function converts automatically.

    Args:
        filepath:          Path to CSV file
        resample_seconds:  If provided, resample bars to this size (e.g. 30 for 30-sec bars).
                           Pass None to use the file's native resolution.

    Returns:
        Clean DataFrame indexed by CT timestamp, columns: open high low close volume
    """
    print(f"[DataLoader] Loading: {filepath}")
    df = _read_csv(filepath)
    df = _normalize_columns(df)
    df = _validate_columns(df)
    df = _localize_timestamps(df)
    df = _remove_zero_volume(df)
    df = _remove_duplicates(df)
    df = df.sort_index()

    if resample_seconds:
        df = _resample(df, resample_seconds)

    print(f"[DataLoader] Loaded {len(df):,} bars spanning "
          f"{df.index[0].date()} to {df.index[-1].date()}")
    return df


def get_session_bars(df: pd.DataFrame) -> pd.DataFrame:
    """
    Filter dataframe to only include bars within the trading session
    (7:30 AM – 10:30 AM CT).  Returns a copy.
    """
    mask = df.index.map(lambda ts: SESSION_START <= ts.time() <= SESSION_END)
    return df[mask].copy()


def split_train_test(df: pd.DataFrame, train_ratio: float = 0.75):
    """
    Split data into in-sample (train) and out-of-sample (test) sets by date.
    The split is done on calendar days, not bar count, to avoid data leakage.

    Returns: (train_df, test_df)
    """
    unique_days = sorted(df.index.normalize().unique())
    split_idx   = int(len(unique_days) * train_ratio)
    split_date  = unique_days[split_idx]

    train = df[df.index.normalize() < split_date].copy()
    test  = df[df.index.normalize() >= split_date].copy()

    print(f"[DataLoader] Train: {len(train):,} bars  "
          f"({unique_days[0].date()} to {split_date.date()})")
    print(f"[DataLoader] Test:  {len(test):,} bars  "
          f"({split_date.date()} to {unique_days[-1].date()})")
    return train, test


def get_daily_sessions(df: pd.DataFrame) -> dict:
    """
    Split a session-filtered DataFrame into a dict keyed by date,
    each value being the bars for that trading day.
    Useful for the main backtest loop which resets state each day.
    """
    sessions = {}
    for date, group in df.groupby(df.index.normalize()):
        day_bars = group[
            (group.index.time >= SESSION_START) &
            (group.index.time <= SESSION_END)
        ].copy()
        if len(day_bars) > 0:
            sessions[date.date()] = day_bars
    return sessions


# -----------------------------------------------------------------------------
# INTERNAL HELPERS
# -----------------------------------------------------------------------------

def _read_csv(filepath: str) -> pd.DataFrame:
    try:
        df = pd.read_csv(filepath, parse_dates=True)
    except Exception as e:
        raise ValueError(f"[DataLoader] Failed to read CSV: {e}")
    if df.empty:
        raise ValueError("[DataLoader] CSV file is empty.")
    return df


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Lowercase all column names and find the timestamp column."""
    df.columns = [c.strip().lower() for c in df.columns]

    # Detect timestamp column — could be named 'timestamp', 'time', 'date',
    # 'datetime', 'bar_time', etc.
    ts_candidates = ['timestamp', 'time', 'datetime', 'date', 'bar_time', 'bartime']
    ts_col = None
    for candidate in ts_candidates:
        if candidate in df.columns:
            ts_col = candidate
            break

    if ts_col is None:
        # If first column looks like a date, use it
        first_col = df.columns[0]
        try:
            pd.to_datetime(df[first_col].iloc[0])
            ts_col = first_col
        except Exception:
            raise ValueError(
                f"[DataLoader] Cannot find timestamp column. "
                f"Found columns: {list(df.columns)}"
            )

    df[ts_col] = pd.to_datetime(df[ts_col])
    df = df.set_index(ts_col)
    df.index.name = 'timestamp'
    return df


def _validate_columns(df: pd.DataFrame) -> pd.DataFrame:
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"[DataLoader] Missing required columns: {missing}")
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    rows_before = len(df)
    df = df.dropna(subset=['open', 'high', 'low', 'close'])
    dropped = rows_before - len(df)
    if dropped > 0:
        print(f"[DataLoader] Dropped {dropped} bars with NaN OHLC values.")
    return df


def _localize_timestamps(df: pd.DataFrame) -> pd.DataFrame:
    """
    Ensure index is timezone-aware in CT.
    Handles three cases:
      1. Already CT-aware  → return as-is
      2. UTC-aware         → convert to CT
      3. Naive (no tz)     → assume CT and localize
    """
    if df.index.tz is not None:
        if str(df.index.tz) in ('UTC', 'utc', 'Etc/UTC'):
            df.index = df.index.tz_convert(CT)
        else:
            df.index = df.index.tz_convert(CT)
    else:
        # Naive timestamps — assume already in CT
        df.index = df.index.tz_localize(CT, ambiguous='infer',
                                         nonexistent='shift_forward')
    return df


def _remove_zero_volume(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)
    df = df[df['volume'] > 0].copy()
    removed = before - len(df)
    if removed > 0:
        print(f"[DataLoader] Removed {removed} zero-volume bars.")
    return df


def _remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)
    df = df[~df.index.duplicated(keep='first')]
    removed = before - len(df)
    if removed > 0:
        print(f"[DataLoader] Removed {removed} duplicate timestamps.")
    return df


def _resample(df: pd.DataFrame, seconds: int) -> pd.DataFrame:
    """Resample OHLCV bars to a new bar size."""
    rule = f'{seconds}s'
    resampled = df.resample(rule).agg({
        'open'  : 'first',
        'high'  : 'max',
        'low'   : 'min',
        'close' : 'last',
        'volume': 'sum',
    }).dropna(subset=['open', 'close'])
    resampled = resampled[resampled['volume'] > 0]
    print(f"[DataLoader] Resampled to {seconds}-second bars: {len(resampled):,} bars.")
    return resampled


# -----------------------------------------------------------------------------
# CSV FORMAT GUIDE (printed when run directly)
# -----------------------------------------------------------------------------

if __name__ == '__main__':
    print("""
MNQ Backtest — Data Loader
==========================

Expected CSV format:

    timestamp,open,high,low,close,volume
    2024-01-02 07:30:00,16800.00,16802.50,16798.75,16801.25,45
    2024-01-02 07:30:20,16801.25,16803.00,16800.00,16802.75,32
    ...

Notes:
  - Timestamps can be in UTC or CT (the loader auto-detects timezone)
  - Bar size should be 20 seconds (or 30 seconds for alternate test)
  - Use a back-adjusted continuous MNQ contract
  - Recommended data sources: Rithmic, Kinetick, Tradovate export, IB API

Usage:
    from data_loader import load_data, get_daily_sessions, split_train_test

    df = load_data('mnq_20sec.csv')
    train_df, test_df = split_train_test(df)
    sessions = get_daily_sessions(train_df)
""")
