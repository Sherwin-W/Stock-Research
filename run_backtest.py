# =============================================================================
# run_backtest.py
# MNQ Backtest — Main Runner
#
# USAGE:
#   python run_backtest.py --data mnq_20sec.csv --strategy A
#   python run_backtest.py --data mnq_20sec.csv --strategy B
#   python run_backtest.py --data mnq_20sec.csv --strategy both
#   python run_backtest.py --data mnq_20sec.csv --strategy both --optimize
#   python run_backtest.py --data mnq_20sec.csv --strategy both --bar-size 30
#
# REQUIRED: Your CSV must have columns: timestamp, open, high, low, close, volume
# See data_loader.py for full format description.
# =============================================================================

import argparse
import os
import sys
from copy import deepcopy

from config import STRATEGY_A, STRATEGY_B, STRATEGY_C, TRAIN_RATIO
from data_loader import load_data, get_daily_sessions, split_train_test
from engine import run_backtest, strategy_c_signal
from metrics import (
    compute_metrics,
    breakdown_by_time_of_day,
    breakdown_by_day_of_week,
    breakdown_by_month,
    breakdown_long_vs_short,
    breakdown_exit_reasons,
    breakdown_by_tier,
    compare_strategies,
)
from optimizer import optimize, validate_out_of_sample
from charts import plot_all, plot_equity_curve


# -----------------------------------------------------------------------------
# ARGUMENT PARSING
# -----------------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description='MNQ Scalping Backtest — Strategy A (EMA+RSI) & B (MACD+RSI)'
    )
    parser.add_argument(
        '--data', required=True,
        help='Path to CSV file with 20-second MNQ bar data'
    )
    parser.add_argument(
        '--strategy', default='both', choices=['A', 'B', 'C', 'both'],
        help='Which strategy to backtest (default: both)'
    )
    parser.add_argument(
        '--bar-size', type=int, default=None,
        help='Resample bars to this size in seconds (e.g. 30). '
             'Default: use CSV native resolution.'
    )
    parser.add_argument(
        '--optimize', action='store_true',
        help='Run parameter optimization (grid search on training set)'
    )
    parser.add_argument(
        '--oos', action='store_true',
        help='Run out-of-sample validation after optimization'
    )
    parser.add_argument(
        '--charts', action='store_true',
        help='Generate and save charts to ./charts/ directory'
    )
    parser.add_argument(
        '--export', action='store_true',
        help='Export trade logs to CSV files'
    )
    parser.add_argument(
        '--verbose', action='store_true',
        help='Print detailed output during optimization'
    )
    return parser.parse_args()


# -----------------------------------------------------------------------------
# SINGLE STRATEGY RUNNER
# -----------------------------------------------------------------------------

def run_strategy(strategy: str, sessions: dict, params: dict,
                 label: str, charts: bool = False,
                 export: bool = False) -> tuple:
    """
    Run backtest for one strategy, compute full metrics and breakdowns.
    Returns (trades, metrics).
    """
    print(f"\n{'#' * 60}")
    print(f"  RUNNING STRATEGY {strategy}: {label}")
    print(f"{'#' * 60}")

    trades = run_backtest(sessions, strategy, params)

    if not trades:
        print(f"[Runner] Strategy {strategy}: No trades generated. "
              f"Check your data and session filter settings.")
        return [], {}

    metrics = compute_metrics(trades, label=label)

    # Full breakdowns (Section 7)
    breakdown_by_time_of_day(trades)
    breakdown_by_day_of_week(trades)
    breakdown_by_month(trades)
    breakdown_long_vs_short(trades)
    breakdown_exit_reasons(trades)
    if strategy == 'B':
        breakdown_by_tier(trades)

    # Charts
    if charts:
        os.makedirs('charts', exist_ok=True)
        plot_all(metrics, trades, save_dir='charts')
        print(f"[Charts] Saved to ./charts/")

    # Export trade log
    if export:
        import pandas as pd
        df = pd.DataFrame(trades)
        filename = f"trades_strategy_{strategy}.csv"
        df.to_csv(filename, index=False)
        print(f"[Export] Trade log saved: {filename}")

    return trades, metrics


# -----------------------------------------------------------------------------
# OPTIMIZATION RUNNER
# -----------------------------------------------------------------------------

def run_optimization(df, strategy: str, verbose: bool = False,
                     run_oos: bool = False) -> dict:
    """
    Run grid search and optionally validate on out-of-sample data.
    Returns the best params dict.
    """
    print(f"\n{'#' * 60}")
    print(f"  OPTIMIZATION — Strategy {strategy}")
    print(f"{'#' * 60}")

    results_df = optimize(df, strategy, verbose=verbose)

    if results_df.empty:
        print("[Optimizer] No results. Using default params.")
        return deepcopy(STRATEGY_A if strategy == 'A' else STRATEGY_B)

    # Best params = top row by profit factor
    best_row    = results_df.iloc[0]
    best_pf     = best_row['profit_factor']
    best_params = deepcopy(STRATEGY_A if strategy == 'A' else STRATEGY_B)
    best_params.update(best_row['params'])

    print(f"\n[Optimizer] Best params: {best_row['params']}")
    print(f"[Optimizer] In-sample Profit Factor: {best_pf:.3f}")

    # Save optimization results
    opt_filename = f"optimization_strategy_{strategy}.csv"
    results_df.drop(columns=['params'], errors='ignore').to_csv(
        opt_filename, index=False)
    print(f"[Optimizer] Results saved: {opt_filename}")

    if run_oos:
        validate_out_of_sample(df, strategy, best_params, in_sample_pf=best_pf)

    return best_params


# -----------------------------------------------------------------------------
# COMBINATION STRATEGY  (Section 11 — both strategies must agree)
# -----------------------------------------------------------------------------

def run_combination(sessions: dict, params_a: dict, params_b: dict,
                    charts: bool = False, export: bool = False) -> tuple:
    """
    Combination strategy: only trade when both A and B signal the same direction
    on the same bar.
    """
    print(f"\n{'#' * 60}")
    print(f"  RUNNING COMBINATION STRATEGY (A ∩ B)")
    print(f"{'#' * 60}")

    from engine import (apply_strategy_a_indicators, apply_strategy_b_indicators,
                         strategy_a_signal, strategy_b_signal, open_position,
                         check_exits, force_close, make_trade_record)
    from config import (MAX_TRADES_PER_DAY, DAILY_LOSS_LIMIT,
                         LAST_ENTRY, FORCE_EXIT_TIME, SESSION_START,
                         WARMUP_BARS_B)

    all_trades = []

    for trading_date, day_df in sorted(sessions.items()):
        df_a = apply_strategy_a_indicators(day_df, params_a)
        df_b = apply_strategy_b_indicators(day_df, params_b)

        # Align on same index
        df_b = df_b.reindex(df_a.index)

        trades_today = 0
        daily_pnl    = 0.0
        position     = None
        bars_a       = df_a.reset_index()
        bars_b       = df_b.reset_index()
        n            = len(bars_a)

        for i in range(WARMUP_BARS_B, n):
            bar   = bars_a.iloc[i]
            bar_t = bar['timestamp'].time()

            if bar_t >= FORCE_EXIT_TIME and position is not None:
                reason, exit_px = force_close(position, bar)
                record = make_trade_record(
                    position, bar['timestamp'], exit_px, reason,
                    bars_in_trade=i - position.entry_bar_idx)
                all_trades.append(record)
                break

            if position is not None:
                reason, exit_px = check_exits(position, bar)
                if reason:
                    record = make_trade_record(
                        position, bar['timestamp'], exit_px, reason,
                        bars_in_trade=i - position.entry_bar_idx)
                    all_trades.append(record)
                    daily_pnl += record['net_pnl']
                    position = None
                continue

            if trades_today >= MAX_TRADES_PER_DAY:
                continue
            if daily_pnl <= DAILY_LOSS_LIMIT:
                continue
            if bar_t > LAST_ENTRY:
                continue
            if i + 1 >= n:
                continue

            dir_a = strategy_a_signal(df_a, i, params_a)
            dir_b, _ = strategy_b_signal(df_b, i, params_b)

            if dir_a is not None and dir_a == dir_b:
                next_bar = bars_a.iloc[i + 1]
                position = open_position(dir_a, next_bar, 'A+B')
                position.entry_bar_idx = i + 1
                trades_today += 1

    label   = 'Strategy A+B (Combined)'
    trades  = all_trades
    metrics = compute_metrics(trades, label=label) if trades else {}

    if trades:
        breakdown_by_time_of_day(trades)
        breakdown_long_vs_short(trades)
        if export:
            import pandas as pd
            pd.DataFrame(trades).to_csv('trades_combination.csv', index=False)
            print("[Export] trades_combination.csv saved.")

    return trades, metrics


# -----------------------------------------------------------------------------
# MAIN
# -----------------------------------------------------------------------------

def main():
    args = parse_args()

    # Load data
    df = load_data(args.data, resample_seconds=args.bar_size)

    # Split into sessions
    print(f"\n[Runner] Using {'full dataset' if not args.optimize else 'train/test split'}")

    if args.optimize:
        # Optimization uses only training data; test is held out
        train_df, _ = split_train_test(df, TRAIN_RATIO)
        sessions = get_daily_sessions(train_df)
    else:
        sessions = get_daily_sessions(df)

    if not sessions:
        print("[Runner] ERROR: No valid trading sessions found. "
              "Check your data file and session time filter.")
        sys.exit(1)

    print(f"[Runner] Trading days in dataset: {len(sessions)}")

    # ---- STRATEGY A ----
    metrics_a, trades_a = {}, []
    if args.strategy in ('A', 'both'):
        params_a = STRATEGY_A
        if args.optimize:
            params_a = run_optimization(df, 'A', verbose=args.verbose,
                                         run_oos=args.oos)
        trades_a, metrics_a = run_strategy(
            'A', sessions, params_a,
            label='Strategy A — EMA Cross + RSI',
            charts=args.charts, export=args.export)

    # ---- STRATEGY B ----
    metrics_b, trades_b = {}, []
    if args.strategy in ('B', 'both'):
        params_b = STRATEGY_B
        if args.optimize:
            params_b = run_optimization(df, 'B', verbose=args.verbose,
                                         run_oos=args.oos)
        trades_b, metrics_b = run_strategy(
            'B', sessions, params_b,
            label='Strategy B — MACD + RSI',
            charts=args.charts, export=args.export)

    # ---- STRATEGY C ----
    metrics_c, trades_c = {}, []
    if args.strategy in ('C', 'both'):
        params_c = STRATEGY_C
        if args.optimize:
            params_c = run_optimization(df, 'C', verbose=args.verbose,
                                         run_oos=args.oos)
        trades_c, metrics_c = run_strategy(
            'C', sessions, params_c,
            label='Strategy C — Parabolic SAR + EMA + RSI',
            charts=args.charts, export=args.export)

    # ---- COMPARISON ----
    if args.strategy == 'both' and metrics_a and metrics_b:
        compare_strategies(metrics_a, metrics_b)
    if args.strategy == 'both' and metrics_a and metrics_c:
        compare_strategies(metrics_a, metrics_c)
    if args.strategy == 'both' and metrics_b and metrics_c:
        compare_strategies(metrics_b, metrics_c)

        # Combined equity curve chart
        if args.charts:
            plot_equity_curve(
                [metrics_a, metrics_b],
                title='Strategy A vs B — Equity Curves',
                save_path='charts/comparison_equity.png'
            )

        # Combination strategy
        print("\nRunning combination strategy (A ∩ B)...")
        params_a_final = deepcopy(STRATEGY_A)
        params_b_final = deepcopy(STRATEGY_B)
        combo_trades, combo_metrics = run_combination(
            sessions, params_a_final, params_b_final,
            charts=args.charts, export=args.export)

        if combo_metrics:
            compare_strategies(metrics_a, combo_metrics)


if __name__ == '__main__':
    main()
