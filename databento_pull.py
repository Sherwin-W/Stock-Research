# =============================================================================
# databento_pull.py
# MNQ Backtest — Databento Data Puller
#
# Downloads historical MNQ 1-second OHLCV bars from Databento (CME Globex),
# resamples to 20-second (or 30-second) bars, and saves a clean CSV ready
# to feed directly into run_backtest.py.
#
# BEFORE RUNNING:
#   1. pip install databento pandas pytz
#   2. Set your API key: export DATABENTO_API_KEY=your_key_here
#      OR pass it with --api-key flag
#
# USAGE:
#   # Check cost BEFORE downloading (free, no credits used)
#   python databento_pull.py --check-cost --start 2024-01-01 --end 2024-05-01
#
#   # Download 4 months of data
#   python databento_pull.py --start 2024-01-01 --end 2024-05-01
#
#   # Download with specific output file and 30-second bars
#   python databento_pull.py --start 2024-01-01 --end 2024-05-01 --bar-size 30 --output mnq_30sec.csv
#
#   # Download month by month (safest — see cost per chunk)
#   python databento_pull.py --start 2024-01-01 --end 2024-02-01 --output mnq_jan2024.csv
#
# HOW CREDITS WORK:
#   Databento charges per GB of raw data.
#   GLBX.MDP3 ohlcv-1s schema is very compact — typically costs very little.
#   Always run --check-cost first to see the exact dollar cost before pulling.
#   $125 in credits goes a long way on OHLCV data.
#
# SYMBOL GUIDE (MNQ continuous contract):
#   MNQ.c.0  = front month continuous (recommended)
#   MNQH4    = specific contract (March 2024 expiry)
#   MNQM4    = June 2024 expiry
#   MNQU4    = September 2024 expiry
#   MNQZ4    = December 2024 expiry
#   Use MNQ.c.0 for a continuous back-adjusted series across rollovers.
# =============================================================================

import os
import sys
import argparse
from datetime import datetime, date
from pathlib import Path

import pandas as pd
import pytz

# Databento dataset for CME Globex futures
DATASET        = 'GLBX.MDP3'
SYMBOL         = 'MNQ.c.0'        # continuous front-month MNQ
SCHEMA_1S      = 'ohlcv-1s'       # 1-second OHLCV bars (smallest granularity)
STYPE          = 'continuous'      # required for .c.0 continuous symbols
CT             = pytz.timezone('America/Chicago')

# Session window to keep (CT)
SESSION_START_H = 7
SESSION_START_M = 30
SESSION_END_H   = 10
SESSION_END_M   = 30


# -----------------------------------------------------------------------------
# COST CHECK  (free — never spends credits)
# -----------------------------------------------------------------------------

def check_cost(client, start: str, end: str) -> float:
    """
    Query Databento for the exact cost of this request WITHOUT downloading.
    Prints a breakdown and returns the cost in USD.
    This call is always free — no credits consumed.
    """
    print(f"\n[CostCheck] Querying cost for:")
    print(f"  Dataset : {DATASET}")
    print(f"  Symbol  : {SYMBOL}")
    print(f"  Schema  : {SCHEMA_1S}")
    print(f"  Range   : {start}  →  {end}")

    try:
        cost = client.metadata.get_cost(
            dataset    = DATASET,
            symbols    = SYMBOL,
            schema     = SCHEMA_1S,
            stype_in   = STYPE,
            start      = start,
            end        = end,
        )
        size = client.metadata.get_billable_size(
            dataset    = DATASET,
            symbols    = SYMBOL,
            schema     = SCHEMA_1S,
            stype_in   = STYPE,
            start      = start,
            end        = end,
        )
        size_mb = size / (1024 * 1024)
        print(f"\n  Billable size : {size_mb:.2f} MB")
        print(f"  Estimated cost: ${cost:.4f} USD")
        print(f"  Your credits  : $125.00 USD (approximate)")
        remaining = 125.00 - cost
        print(f"  After download: ~${remaining:.2f} USD remaining")

        if cost > 125.00:
            print(f"\n  ⚠️  WARNING: This request exceeds your $125 credit balance.")
            print(f"  Reduce the date range and try again.")
        else:
            print(f"\n  ✅ Cost is within your credit balance. Safe to download.")

        return cost

    except Exception as e:
        print(f"\n[CostCheck] Error: {e}")
        print("  Could not retrieve cost estimate. Check your API key and date range.")
        return -1.0


# -----------------------------------------------------------------------------
# DATA DOWNLOAD
# -----------------------------------------------------------------------------

def download_mnq(client, start: str, end: str,
                 output_file: str, bar_size: int = 20) -> pd.DataFrame:
    """
    Download MNQ 1-second bars from Databento, resample to target bar size,
    filter to session hours, and save as CSV.

    Args:
        client:      Databento Historical client (authenticated)
        start:       Start date string 'YYYY-MM-DD'
        end:         End date string 'YYYY-MM-DD' (exclusive)
        output_file: Output CSV path
        bar_size:    Target bar size in seconds (default 20)

    Returns:
        Final processed DataFrame
    """
    print(f"\n[Download] Fetching {SYMBOL} from {start} to {end}...")
    print(f"[Download] Schema: {SCHEMA_1S} → resampling to {bar_size}-second bars")
    print(f"[Download] This will consume credits. Ctrl+C to cancel.\n")

    # Stream data to a temp DBN file to avoid memory issues on large pulls
    temp_path = Path(output_file).with_suffix('.dbn')

    try:
        data = client.timeseries.get_range(
            dataset    = DATASET,
            symbols    = SYMBOL,
            schema     = SCHEMA_1S,
            stype_in   = STYPE,
            start      = start,
            end        = end,
            path       = str(temp_path),   # stream to disk
        )
        print(f"[Download] Download complete. Processing...")

    except KeyboardInterrupt:
        print("\n[Download] Cancelled by user.")
        if temp_path.exists():
            temp_path.unlink()
        sys.exit(0)

    except Exception as e:
        print(f"[Download] Error during download: {e}")
        if temp_path.exists():
            temp_path.unlink()
        sys.exit(1)

    # Convert to DataFrame
    df_raw = data.to_df()
    print(f"[Download] Raw bars received: {len(df_raw):,}")

    if df_raw.empty:
        print("[Download] No data returned. Check symbol and date range.")
        if temp_path.exists():
            temp_path.unlink()
        sys.exit(1)

    # Clean up temp file
    if temp_path.exists():
        temp_path.unlink()

    # Process and save
    df_final = process_raw_data(df_raw, bar_size, output_file)
    return df_final


# -----------------------------------------------------------------------------
# PROCESSING PIPELINE
# -----------------------------------------------------------------------------

def process_raw_data(df_raw: pd.DataFrame,
                     bar_size: int,
                     output_file: str) -> pd.DataFrame:
    """
    Takes raw Databento OHLCV DataFrame and:
    1. Normalizes column names
    2. Converts timestamps to CT
    3. Filters to session hours (7:30–10:30 AM CT)
    4. Resamples from 1-second to target bar size
    5. Removes zero-volume bars
    6. Saves clean CSV
    """
    print(f"[Process] Normalizing columns...")
    df = _normalize_columns(df_raw)

    print(f"[Process] Converting timestamps to CT...")
    df = _localize_to_ct(df)

    print(f"[Process] Filtering to session hours (7:30–10:30 AM CT)...")
    df = _filter_session(df)
    print(f"[Process] Bars in session window: {len(df):,}")

    if df.empty:
        print("[Process] No bars in session window. Check timezone handling.")
        sys.exit(1)

    print(f"[Process] Resampling 1-second → {bar_size}-second bars...")
    df = _resample_bars(df, bar_size)
    print(f"[Process] Bars after resampling: {len(df):,}")

    print(f"[Process] Removing zero-volume bars...")
    before = len(df)
    df = df[df['volume'] > 0].copy()
    print(f"[Process] Removed {before - len(df)} zero-volume bars.")

    # Final validation
    df = _validate_ohlc(df)

    # Save
    df_export = df.reset_index()
    df_export.columns = [c.lower() for c in df_export.columns]
    df_export.rename(columns={'index': 'timestamp'}, inplace=True)

    # Make sure timestamp column is named correctly
    if 'timestamp' not in df_export.columns:
        df_export = df_export.rename(columns={df_export.columns[0]: 'timestamp'})

    df_export.to_csv(output_file, index=False)

    print(f"\n[Process] ✅ Done!")
    print(f"[Process] Total bars saved : {len(df_export):,}")
    print(f"[Process] Date range       : {df_export['timestamp'].iloc[0]} → {df_export['timestamp'].iloc[-1]}")
    print(f"[Process] Output file      : {output_file}")
    print(f"\n[Process] Ready to run:")
    print(f"  python run_backtest.py --data {output_file} --strategy both\n")

    return df_export


# -----------------------------------------------------------------------------
# HELPERS
# -----------------------------------------------------------------------------

def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize Databento OHLCV column names to standard format."""
    df = df.copy()
    df.columns = [c.lower() for c in df.columns]

    # Databento ohlcv-1s columns: ts_event, open, high, low, close, volume
    # Prices are in fixed-point format (divide by 1e9 for actual price)
    rename_map = {
        'ts_event' : 'timestamp',
        'ts_recv'  : 'timestamp',
        'open'     : 'open',
        'high'     : 'high',
        'low'      : 'low',
        'close'    : 'close',
        'volume'   : 'volume',
    }

    # Use ts_recv if available (more accurate for historical data)
    if 'ts_recv' in df.columns and 'ts_event' in df.columns:
        df = df.drop(columns=['ts_event'])
    
    df = df.rename(columns=rename_map)

    # Databento stores prices as integers scaled by 1e9
    # Check if prices need scaling (they should be > 1000 for MNQ which trades ~18000+)
    for col in ['open', 'high', 'low', 'close']:
        if col in df.columns:
            sample = df[col].dropna().iloc[0] if len(df) > 0 else 0
            if sample > 1_000_000_000:  # prices stored as fixed-point integers
                df[col] = df[col] / 1_000_000_000.0

    # Keep only what we need
    keep_cols = [c for c in ['timestamp', 'open', 'high', 'low', 'close', 'volume']
                 if c in df.columns]
    df = df[keep_cols]

    return df


def _localize_to_ct(df: pd.DataFrame) -> pd.DataFrame:
    """Convert timestamp column/index to CT timezone."""
    # Databento returns UTC timestamps
    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True)
        df['timestamp'] = df['timestamp'].dt.tz_convert(CT)
        df = df.set_index('timestamp')
    elif df.index.name == 'timestamp' or hasattr(df.index, 'tz'):
        if df.index.tz is None:
            df.index = pd.to_datetime(df.index, utc=True)
        df.index = df.index.tz_convert(CT)
    return df


def _filter_session(df: pd.DataFrame) -> pd.DataFrame:
    """Keep only bars within 7:30–10:30 AM CT on weekdays."""
    from datetime import time as dtime
    session_start = dtime(SESSION_START_H, SESSION_START_M)
    session_end   = dtime(SESSION_END_H,   SESSION_END_M)

    # Weekdays only (Mon=0, Fri=4)
    weekday_mask = df.index.weekday < 5
    time_mask    = (df.index.time >= session_start) & (df.index.time <= session_end)

    return df[weekday_mask & time_mask].copy()


def _resample_bars(df: pd.DataFrame, seconds: int) -> pd.DataFrame:
    """Resample 1-second OHLCV to target bar size."""
    rule = f'{seconds}s'
    resampled = df.resample(rule, closed='left', label='left').agg({
        'open'  : 'first',
        'high'  : 'max',
        'low'   : 'min',
        'close' : 'last',
        'volume': 'sum',
    })
    return resampled.dropna(subset=['open', 'close'])


def _validate_ohlc(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure OHLC relationships are valid."""
    df = df.copy()
    df['high']  = df[['high', 'open', 'close']].max(axis=1)
    df['low']   = df[['low',  'open', 'close']].min(axis=1)
    return df


# -----------------------------------------------------------------------------
# SYMBOL LOOKUP HELPER
# -----------------------------------------------------------------------------

def list_available_mnq_symbols(client, start: str, end: str):
    """
    List available MNQ contract symbols for a date range.
    Useful for finding the correct symbol strings.
    """
    print(f"\n[Symbols] Looking up MNQ symbols for {start} → {end}...")
    try:
        result = client.symbology.resolve(
            dataset    = DATASET,
            symbols    = ['MNQ.c.0', 'MNQ.c.1'],
            stype_in   = 'continuous',
            stype_out  = 'instrument_id',
            start_date = start,
            end_date   = end,
        )
        print(f"[Symbols] Result: {result}")
    except Exception as e:
        print(f"[Symbols] Error: {e}")
        print("[Symbols] Try using MNQ.c.0 directly as the symbol.")


# -----------------------------------------------------------------------------
# BATCH PULL HELPER  (month by month — safest approach)
# -----------------------------------------------------------------------------

def pull_month_by_month(client, start: str, end: str,
                        output_dir: str = '.', bar_size: int = 20,
                        check_only: bool = False):
    """
    Pull data one calendar month at a time.
    Safer than one big pull — you see cost per chunk and can stop anytime.

    Args:
        client:     Databento Historical client
        start:      Overall start date 'YYYY-MM-DD'
        end:        Overall end date 'YYYY-MM-DD'
        output_dir: Directory to save monthly CSV files
        bar_size:   Target bar size in seconds
        check_only: If True, only show costs without downloading
    """
    os.makedirs(output_dir, exist_ok=True)

    start_dt = datetime.strptime(start, '%Y-%m-%d')
    end_dt   = datetime.strptime(end,   '%Y-%m-%d')

    # Build list of month ranges
    months = []
    current = start_dt
    while current < end_dt:
        # End of this month
        if current.month == 12:
            next_month = current.replace(year=current.year + 1, month=1, day=1)
        else:
            next_month = current.replace(month=current.month + 1, day=1)

        chunk_end = min(next_month, end_dt)
        months.append((
            current.strftime('%Y-%m-%d'),
            chunk_end.strftime('%Y-%m-%d'),
        ))
        current = next_month

    print(f"\n[BatchPull] {len(months)} month(s) to pull:")
    total_cost = 0.0

    for chunk_start, chunk_end in months:
        print(f"\n{'─' * 50}")
        cost = check_cost(client, chunk_start, chunk_end)
        if cost > 0:
            total_cost += cost

        if not check_only and cost >= 0:
            month_label = chunk_start[:7].replace('-', '_')
            out_file = os.path.join(output_dir,
                                     f'mnq_{bar_size}sec_{month_label}.csv')
            download_mnq(client, chunk_start, chunk_end, out_file, bar_size)

    print(f"\n{'=' * 50}")
    print(f"[BatchPull] Total estimated cost: ${total_cost:.4f} USD")
    if not check_only:
        print(f"[BatchPull] All files saved to: {output_dir}/")
        print(f"\n[BatchPull] To combine all monthly files into one:")
        print(f"  python databento_pull.py --combine --input-dir {output_dir} --output mnq_combined.csv")


# -----------------------------------------------------------------------------
# COMBINE MONTHLY FILES
# -----------------------------------------------------------------------------

def combine_monthly_files(input_dir: str, output_file: str):
    """
    Combine multiple monthly CSV files into a single file for the backtest.
    """
    csv_files = sorted(Path(input_dir).glob('mnq_*.csv'))

    if not csv_files:
        print(f"[Combine] No MNQ CSV files found in {input_dir}")
        return

    print(f"[Combine] Found {len(csv_files)} files to combine:")
    dfs = []
    for f in csv_files:
        print(f"  {f.name}")
        df = pd.read_csv(f)
        dfs.append(df)

    combined = pd.concat(dfs, ignore_index=True)
    combined = combined.drop_duplicates(subset=['timestamp'])
    combined = combined.sort_values('timestamp').reset_index(drop=True)
    combined.to_csv(output_file, index=False)

    print(f"\n[Combine] Combined {len(combined):,} bars into: {output_file}")
    print(f"[Combine] Ready to run:")
    print(f"  python run_backtest.py --data {output_file} --strategy both")


# -----------------------------------------------------------------------------
# MAIN
# -----------------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description='Download MNQ historical data from Databento'
    )
    parser.add_argument('--api-key', type=str, default=None,
        help='Databento API key (or set DATABENTO_API_KEY env var)')
    parser.add_argument('--start', type=str, default=None,
        help='Start date YYYY-MM-DD (default: 4 months ago)')
    parser.add_argument('--end', type=str, default=None,
        help='End date YYYY-MM-DD (default: today)')
    parser.add_argument('--output', type=str, default='mnq_20sec.csv',
        help='Output CSV filename (default: mnq_20sec.csv)')
    parser.add_argument('--bar-size', type=int, default=20,
        help='Target bar size in seconds: 20 or 30 (default: 20)')
    parser.add_argument('--check-cost', action='store_true',
        help='Check cost only — do NOT download (free, no credits used)')
    parser.add_argument('--monthly', action='store_true',
        help='Pull month by month instead of one big request (recommended)')
    parser.add_argument('--output-dir', type=str, default='data',
        help='Directory for monthly files (used with --monthly)')
    parser.add_argument('--combine', action='store_true',
        help='Combine monthly CSV files into one file')
    parser.add_argument('--input-dir', type=str, default='data',
        help='Directory containing monthly CSV files (used with --combine)')
    parser.add_argument('--list-symbols', action='store_true',
        help='List available MNQ symbols for the date range')
    return parser.parse_args()


def main():
    args = parse_args()

    # Default dates: last 4 months
    if args.end is None:
        args.end = date.today().strftime('%Y-%m-%d')
    if args.start is None:
        from dateutil.relativedelta import relativedelta
        start_dt = date.today() - relativedelta(months=4)
        args.start = start_dt.strftime('%Y-%m-%d')

    # Combine only — no API needed
    if args.combine:
        combine_monthly_files(args.input_dir, args.output)
        return

    # Get API key
    api_key = args.api_key or os.environ.get('DATABENTO_API_KEY')
    if not api_key:
        print("\n[Error] No API key found.")
        print("  Option 1: export DATABENTO_API_KEY=your_key_here")
        print("  Option 2: python databento_pull.py --api-key your_key_here\n")
        sys.exit(1)

    # Initialize client
    try:
        import databento as db
        client = db.Historical(api_key)
        print(f"[Auth] Connected to Databento ✅")
    except Exception as e:
        print(f"[Auth] Failed to connect: {e}")
        sys.exit(1)

    # Validate bar size
    if args.bar_size not in [20, 30, 60]:
        print(f"[Warning] Bar size {args.bar_size}s is unusual. Recommended: 20 or 30.")

    print(f"\n{'=' * 55}")
    print(f"  MNQ Databento Data Puller")
    print(f"{'=' * 55}")
    print(f"  Symbol    : {SYMBOL}")
    print(f"  Dataset   : {DATASET}")
    print(f"  Schema    : {SCHEMA_1S} → {args.bar_size}s bars")
    print(f"  Date range: {args.start}  →  {args.end}")
    print(f"  Output    : {args.output}")
    print(f"{'=' * 55}")

    # List symbols
    if args.list_symbols:
        list_available_mnq_symbols(client, args.start, args.end)
        return

    # Monthly pull
    if args.monthly:
        pull_month_by_month(
            client, args.start, args.end,
            output_dir = args.output_dir,
            bar_size   = args.bar_size,
            check_only = args.check_cost,
        )
        return

    # Cost check only
    if args.check_cost:
        check_cost(client, args.start, args.end)
        return

    # Full download
    check_cost(client, args.start, args.end)
    print(f"\n[Download] Proceeding with download in 3 seconds...")
    print(f"[Download] Press Ctrl+C to cancel.\n")
    import time
    time.sleep(3)

    download_mnq(client, args.start, args.end, args.output, args.bar_size)


if __name__ == '__main__':
    main()
