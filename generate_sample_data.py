# =============================================================================
# generate_sample_data.py
# MNQ Backtest — Synthetic Data Generator
#
# Generates realistic-looking MNQ 20-second bar data for testing the backtest
# engine before you have real historical data.  This is NOT for trading —
# it is only to verify the scripts run correctly end-to-end.
#
# Usage:
#   python generate_sample_data.py
#   python generate_sample_data.py --days 60 --output my_test_data.csv
# =============================================================================

import argparse
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import pytz

CT = pytz.timezone('America/Chicago')


def generate_mnq_data(num_days: int = 30,
                      start_price: float = 18000.0,
                      output_file: str = 'mnq_sample_20sec.csv',
                      bar_seconds: int = 20,
                      seed: int = 42) -> pd.DataFrame:
    """
    Generate synthetic MNQ 20-second OHLCV bars for a specified number
    of trading days (Monday–Friday, 7:30–10:30 AM CT).

    The price follows a geometric Brownian motion with intraday mean reversion,
    realistic volatility scaled to MNQ (roughly 10–30 points per hour range),
    and volume that peaks at session open.

    Args:
        num_days:    Number of trading days to generate
        start_price: Starting price level
        output_file: Output CSV filename
        bar_seconds: Bar size in seconds (20 or 30)
        seed:        Random seed for reproducibility

    Returns:
        DataFrame with columns: timestamp, open, high, low, close, volume
    """
    np.random.seed(seed)

    session_start_h, session_start_m = 7, 30
    session_end_h,   session_end_m   = 10, 30
    bars_per_session = int((3 * 60 * 60) / bar_seconds)   # 3 hours

    # Intraday volatility: MNQ typically moves 1-3 points per 20-sec bar
    # during active sessions. Use 1.5 points std dev to generate realistic
    # EMA separation and signal conditions.
    sigma_per_bar = 1.5    # index points std dev per bar (realistic for MNQ)
    drift         = 0.0    # no directional drift in synthetic data

    all_records = []
    current_price = start_price

    # Generate trading days (skip weekends)
    start_date = datetime(2024, 1, 2)   # starts on a Tuesday
    trading_days = []
    d = start_date
    while len(trading_days) < num_days:
        if d.weekday() < 5:   # Mon–Fri
            trading_days.append(d)
        d += timedelta(days=1)

    for day in trading_days:
        # Each day has a small overnight gap
        overnight_move = np.random.normal(0, 5.0)   # ±5 points overnight
        current_price  = max(current_price + overnight_move, 1000.0)

        # Random daily regime: trending up, trending down, or choppy
        regime = np.random.choice(['trend_up', 'trend_down', 'choppy'],
                                   p=[0.35, 0.35, 0.30])

        session_dt = CT.localize(
            datetime(day.year, day.month, day.day,
                     session_start_h, session_start_m, 0)
        )

        open_price = current_price

        for bar_num in range(bars_per_session):
            ts = session_dt + timedelta(seconds=bar_num * bar_seconds)

            # Regime-based drift
            if regime == 'trend_up':
                bar_drift = 0.3
            elif regime == 'trend_down':
                bar_drift = -0.3
            else:
                bar_drift = np.random.normal(0, 0.1)

            # Bar return
            ret      = np.random.normal(bar_drift, sigma_per_bar)
            bar_open = current_price
            bar_close = round(bar_open + ret, 2)

            # Generate intra-bar high/low
            bar_range = abs(np.random.normal(0, sigma_per_bar * 1.5)) + 0.25
            bar_high  = round(max(bar_open, bar_close) + abs(np.random.normal(0, bar_range * 0.5)), 2)
            bar_low   = round(min(bar_open, bar_close) - abs(np.random.normal(0, bar_range * 0.5)), 2)

            # Snap to tick size (0.25)
            bar_open  = _snap(bar_open)
            bar_close = _snap(bar_close)
            bar_high  = _snap(bar_high)
            bar_low   = _snap(bar_low)

            # Ensure OHLC relationships
            bar_high  = max(bar_high, bar_open, bar_close)
            bar_low   = min(bar_low,  bar_open, bar_close)

            # Volume: higher at open, lower mid-session, slight uptick at 9:30
            minutes_elapsed = bar_num * bar_seconds / 60
            if minutes_elapsed < 10:
                vol_factor = 3.0   # first 10 min = high volume
            elif 120 < minutes_elapsed < 130:
                vol_factor = 2.0   # 9:30 NYSE open spike
            else:
                vol_factor = 1.0

            volume = max(1, int(np.random.poisson(20 * vol_factor)))

            all_records.append({
                'timestamp': ts.strftime('%Y-%m-%d %H:%M:%S'),
                'open'     : bar_open,
                'high'     : bar_high,
                'low'      : bar_low,
                'close'    : bar_close,
                'volume'   : volume,
            })

            current_price = bar_close

    df = pd.DataFrame(all_records)
    df.to_csv(output_file, index=False)
    print(f"[SampleData] Generated {len(df):,} bars across {num_days} trading days")
    print(f"[SampleData] Price range: {df['low'].min():.2f} – {df['high'].max():.2f}")
    print(f"[SampleData] Saved to: {output_file}")
    return df


def _snap(price: float, tick: float = 0.25) -> float:
    """Snap price to nearest tick."""
    return round(round(price / tick) * tick, 2)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate synthetic MNQ sample data')
    parser.add_argument('--days',   type=int,   default=90,
                        help='Number of trading days (default: 90)')
    parser.add_argument('--price',  type=float, default=18000.0,
                        help='Starting price (default: 18000)')
    parser.add_argument('--output', type=str,   default='mnq_sample_20sec.csv',
                        help='Output filename (default: mnq_sample_20sec.csv)')
    parser.add_argument('--bar-size', type=int, default=20,
                        help='Bar size in seconds (default: 20)')
    parser.add_argument('--seed',   type=int,   default=42,
                        help='Random seed (default: 42)')
    args = parser.parse_args()

    generate_mnq_data(
        num_days   = args.days,
        start_price= args.price,
        output_file= args.output,
        bar_seconds= args.bar_size,
        seed       = args.seed,
    )
