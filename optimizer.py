# =============================================================================
# optimizer.py
# MNQ Backtest — Parameter Optimization with Overfitting Guards
# Implements Section 8 of MNQ_Backtest_Strategies.md:
#   - Grid search over parameter space
#   - 75/25 train/test split (by date, not bar count)
#   - Anti-overfitting checks
#   - Out-of-sample validation
# =============================================================================

import itertools
import pandas as pd
from copy import deepcopy
from typing import Optional

from config import (
    STRATEGY_A, STRATEGY_B,
    STRATEGY_A_GRID, STRATEGY_B_GRID,
    TRAIN_RATIO, WARMUP_BARS_A, WARMUP_BARS_B,
)
from data_loader import get_daily_sessions, split_train_test
from engine import run_backtest
from metrics import compute_metrics


# -----------------------------------------------------------------------------
# GRID SEARCH
# -----------------------------------------------------------------------------

def optimize(df: pd.DataFrame,
             strategy: str,
             param_grid: dict = None,
             verbose: bool = False) -> pd.DataFrame:
    """
    Run a grid search over all parameter combinations on the TRAINING set only.
    Never touches the test set during optimization.

    Args:
        df:         Full dataset (will be split internally).
        strategy:   'A' or 'B'
        param_grid: Dict of {param_name: [values]}. Defaults to config grids.
        verbose:    Print result for each parameter combination.

    Returns:
        DataFrame of results sorted by profit_factor descending.
    """
    if param_grid is None:
        param_grid = STRATEGY_A_GRID if strategy == 'A' else STRATEGY_B_GRID

    base_params = deepcopy(STRATEGY_A if strategy == 'A' else STRATEGY_B)

    # Split data — optimization only uses training portion
    train_df, _ = split_train_test(df, TRAIN_RATIO)
    train_sessions = get_daily_sessions(train_df)

    if not train_sessions:
        print("[Optimizer] No training sessions found.")
        return pd.DataFrame()

    # Get baseline performance with default parameters
    baseline_trades  = run_backtest(train_sessions, strategy, base_params)
    baseline_metrics = compute_metrics(baseline_trades, label='Baseline')
    baseline_pf      = baseline_metrics.get('profit_factor', 1.0)

    print(f"\n[Optimizer] Strategy {strategy} — Baseline Profit Factor: {baseline_pf:.3f}")
    print(f"[Optimizer] Searching {_grid_size(param_grid)} parameter combinations...\n")

    # Build all combinations
    keys   = list(param_grid.keys())
    values = list(param_grid.values())
    results = []

    for combo in itertools.product(*values):
        params = deepcopy(base_params)
        for k, v in zip(keys, combo):
            params[k] = v

        trades = run_backtest(train_sessions, strategy, params)
        if not trades:
            continue

        m = _quick_metrics(trades)
        m['params'] = dict(zip(keys, combo))
        m['params_str'] = str(dict(zip(keys, combo)))
        results.append(m)

        if verbose:
            print(f"  PF={m['profit_factor']:.3f}  WR={m['win_rate']:.1f}%  "
                  f"Trades={m['total_trades']}  Params={dict(zip(keys, combo))}")

    if not results:
        print("[Optimizer] No valid results found.")
        return pd.DataFrame()

    results_df = pd.DataFrame(results).sort_values('profit_factor', ascending=False)

    # Apply anti-overfitting filter
    results_df = _apply_overfitting_filter(results_df, baseline_pf)

    print(f"\n[Optimizer] Top 5 parameter sets (in-sample, after overfitting filter):")
    cols = ['profit_factor', 'win_rate', 'total_trades', 'max_drawdown', 'params_str']
    print(results_df[cols].head(5).to_string(index=False))

    return results_df


# -----------------------------------------------------------------------------
# OUT-OF-SAMPLE VALIDATION
# -----------------------------------------------------------------------------

def validate_out_of_sample(df: pd.DataFrame,
                            strategy: str,
                            best_params: dict,
                            in_sample_pf: float) -> dict:
    """
    Run the best parameter set on the held-out test set (ONCE only).
    Check that out-of-sample performance is within 30% of in-sample.

    Args:
        df:            Full dataset
        strategy:      'A' or 'B'
        best_params:   The winning parameter dict from optimize()
        in_sample_pf:  The in-sample profit factor to compare against

    Returns:
        Dict with out-of-sample metrics and pass/fail verdict.
    """
    _, test_df = split_train_test(df, TRAIN_RATIO)
    test_sessions = get_daily_sessions(test_df)

    if not test_sessions:
        print("[Validator] No test sessions found.")
        return {}

    print(f"\n[Validator] Running out-of-sample test with best params...")
    trades = run_backtest(test_sessions, strategy, best_params)

    if not trades:
        print("[Validator] No trades in out-of-sample period.")
        return {}

    label = f'Strategy {strategy} — Out-of-Sample'
    m = compute_metrics(trades, label=label)

    oos_pf = m['profit_factor']
    pf_ratio = oos_pf / in_sample_pf if in_sample_pf > 0 else 0

    # Section 8 rule: OOS must be within 30% of in-sample
    passed = pf_ratio >= 0.70

    print(f"\n[Validator] In-Sample PF:    {in_sample_pf:.3f}")
    print(f"[Validator] Out-of-Sample PF: {oos_pf:.3f}")
    print(f"[Validator] OOS / In-Sample:  {pf_ratio:.2%}")
    print(f"[Validator] OOS Validation:   {'✅ PASSED' if passed else '❌ FAILED'}")
    if not passed:
        print(f"[Validator] WARNING: Out-of-sample performance dropped by more than 30%.")
        print(f"[Validator] This strategy may be overfit. Do NOT trade live.")

    m['oos_passed']  = passed
    m['pf_ratio_oos'] = round(pf_ratio, 4)
    return m


# -----------------------------------------------------------------------------
# FORWARD TESTING VALIDATOR  (Section 9)
# -----------------------------------------------------------------------------

def validate_forward_test(backtest_metrics: dict,
                           forward_trades: list) -> dict:
    """
    Compare forward/paper trading results to backtest expectations.
    Checks all four criteria from Section 9.

    Args:
        backtest_metrics: Output of compute_metrics() from the backtest.
        forward_trades:   List of trade records from paper trading period.

    Returns:
        Dict with pass/fail results per criterion.
    """
    if not forward_trades:
        print("[ForwardTest] No forward trades provided.")
        return {}

    fwd = compute_metrics(forward_trades, label='Forward Test')

    bt_wr  = backtest_metrics['win_rate_pct']
    bt_pf  = backtest_metrics['profit_factor']
    bt_avg = backtest_metrics.get('expectancy', 0)

    fwd_wr  = fwd['win_rate_pct']
    fwd_pf  = fwd['profit_factor']
    fwd_avg = fwd.get('expectancy', 0)

    # Criterion 1: Win rate within 8 percentage points
    c1 = abs(fwd_wr - bt_wr) <= 8.0

    # Criterion 2: Profit factor within 0.3
    c2 = abs(fwd_pf - bt_pf) <= 0.3

    # Criterion 3: Avg trade P&L within 20%
    c3 = abs(fwd_avg - bt_avg) <= abs(bt_avg) * 0.20 if bt_avg != 0 else True

    # Criterion 4: No single-day loss exceeds 3x average daily expected loss
    fwd_df   = pd.DataFrame(forward_trades)
    daily_pnl = fwd_df.groupby(
        pd.to_datetime(fwd_df['entry_timestamp']).dt.date
    )['net_pnl'].sum()
    avg_daily_expected = backtest_metrics.get('expectancy', -6.70) * backtest_metrics.get('trades_per_day', 3)
    worst_day = daily_pnl.min()
    c4 = worst_day >= (avg_daily_expected * 3)

    results = {
        'c1_win_rate_pass'  : c1,
        'c2_profit_factor_pass': c2,
        'c3_avg_pnl_pass'   : c3,
        'c4_max_day_loss_pass': c4,
        'all_passed'        : all([c1, c2, c3, c4]),
    }

    print(f"\n{'=' * 55}")
    print(f"  FORWARD TEST VALIDATION")
    print(f"{'=' * 55}")
    print(f"  C1 Win Rate     BT={bt_wr:.1f}%  FWD={fwd_wr:.1f}%  {'✅' if c1 else '❌'}")
    print(f"  C2 Prof Factor  BT={bt_pf:.3f}   FWD={fwd_pf:.3f}   {'✅' if c2 else '❌'}")
    print(f"  C3 Avg P&L      BT=${bt_avg:.2f}  FWD=${fwd_avg:.2f}  {'✅' if c3 else '❌'}")
    print(f"  C4 Worst Day    FWD=${worst_day:.2f}  Limit=3x avg   {'✅' if c4 else '❌'}")
    print(f"{'=' * 55}")
    print(f"  Overall: {'✅ PASSED — Strategy ready for live testing' if results['all_passed'] else '❌ FAILED — Do not trade live yet'}")
    print(f"{'=' * 55}\n")

    return results


# -----------------------------------------------------------------------------
# HELPERS
# -----------------------------------------------------------------------------

def _quick_metrics(trades: list) -> dict:
    """Fast metric computation for grid search (no printing)."""
    df = pd.DataFrame(trades)
    total  = len(df)
    wins   = (df['net_pnl'] > 0).sum()
    gp     = df[df['net_pnl'] > 0]['net_pnl'].sum()
    gl     = abs(df[df['net_pnl'] <= 0]['net_pnl'].sum())
    pf     = gp / gl if gl > 0 else float('inf')
    equity = df['net_pnl'].cumsum().values
    peak   = pd.Series(equity).cummax().values
    max_dd = float((equity - peak).min())

    return {
        'total_trades'  : total,
        'win_rate'      : wins / total * 100,
        'profit_factor' : round(pf, 4),
        'total_pnl'     : round(df['net_pnl'].sum(), 2),
        'max_drawdown'  : round(max_dd, 2),
    }


def _grid_size(param_grid: dict) -> int:
    total = 1
    for v in param_grid.values():
        total *= len(v)
    return total


def _apply_overfitting_filter(results_df: pd.DataFrame,
                               baseline_pf: float) -> pd.DataFrame:
    """
    Section 8 rule: Reject any param set that improves in-sample PF by
    more than 40% over baseline. This is a sign of curve-fitting.
    """
    max_allowed_pf = baseline_pf * 1.40
    before = len(results_df)
    filtered = results_df[results_df['profit_factor'] <= max_allowed_pf].copy()
    removed = before - len(filtered)

    if removed > 0:
        print(f"[Optimizer] Overfitting filter removed {removed} parameter sets "
              f"(PF > {max_allowed_pf:.3f} = baseline {baseline_pf:.3f} × 1.40)")

    # If filter removes everything, warn and return all (sorted)
    if len(filtered) == 0:
        print("[Optimizer] WARNING: All results exceeded the overfitting threshold. "
              "Returning unfiltered results — review carefully.")
        return results_df

    return filtered
