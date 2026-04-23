# =============================================================================
# metrics.py
# MNQ Backtest — Performance Metrics and Reporting
# Computes every metric listed in Section 7 of MNQ_Backtest_Strategies.md
# including time-of-day, day-of-week, monthly, long/short, and equity curve.
# =============================================================================

import pandas as pd
import numpy as np
from datetime import time


# -----------------------------------------------------------------------------
# MAIN METRICS FUNCTION
# -----------------------------------------------------------------------------

def compute_metrics(trades: list, label: str = 'Strategy') -> dict:
    """
    Compute all performance metrics from a list of trade record dicts.
    Returns a dict of metrics.  Also prints a formatted summary.
    """
    if not trades:
        print(f"\n[{label}] No trades to analyze.")
        return {}

    df = pd.DataFrame(trades)
    df['entry_timestamp'] = pd.to_datetime(df['entry_timestamp'])
    df['exit_timestamp']  = pd.to_datetime(df['exit_timestamp'])
    df['entry_date']      = df['entry_timestamp'].dt.date
    df['entry_month']     = df['entry_timestamp'].dt.to_period('M')
    df['is_winner']       = df['net_pnl'] > 0

    total_trades  = len(df)
    winners       = df[df['is_winner']]
    losers        = df[~df['is_winner']]
    win_rate      = len(winners) / total_trades * 100

    gross_profit  = winners['net_pnl'].sum() if len(winners) > 0 else 0
    gross_loss    = abs(losers['net_pnl'].sum()) if len(losers) > 0 else 0
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')

    avg_win  = winners['net_pnl'].mean() if len(winners) > 0 else 0
    avg_loss = losers['net_pnl'].mean()  if len(losers) > 0 else 0
    total_net_pnl = df['net_pnl'].sum()
    expectancy    = (win_rate / 100 * avg_win) + ((1 - win_rate / 100) * avg_loss)

    # Consecutive wins / losses
    max_cons_wins   = _max_consecutive(df['is_winner'].values, True)
    max_cons_losses = _max_consecutive(df['is_winner'].values, False)

    # Equity curve and drawdown
    equity_curve = df['net_pnl'].cumsum().values
    max_dd, max_dd_pct = _max_drawdown(equity_curve)

    # Daily P&L for Sharpe
    daily = df.groupby('entry_date')['net_pnl'].sum()
    sharpe = _sharpe_ratio(daily.values)

    # Trades per day
    trades_per_day = total_trades / max(daily.shape[0], 1)

    metrics = {
        'label'             : label,
        'total_trades'      : total_trades,
        'win_rate_pct'      : round(win_rate, 2),
        'profit_factor'     : round(profit_factor, 3),
        'total_net_pnl'     : round(total_net_pnl, 2),
        'gross_profit'      : round(gross_profit, 2),
        'gross_loss'        : round(gross_loss, 2),
        'avg_win'           : round(avg_win, 2),
        'avg_loss'          : round(avg_loss, 2),
        'expectancy'        : round(expectancy, 2),
        'max_cons_wins'     : max_cons_wins,
        'max_cons_losses'   : max_cons_losses,
        'max_drawdown_$'    : round(max_dd, 2),
        'max_drawdown_pct'  : round(max_dd_pct, 2),
        'sharpe_ratio'      : round(sharpe, 3),
        'trades_per_day'    : round(trades_per_day, 2),
        'total_trading_days': daily.shape[0],
        'equity_curve'      : equity_curve.tolist(),
        'trades_df'         : df,
    }

    _print_summary(metrics)
    return metrics


# -----------------------------------------------------------------------------
# BREAKDOWN ANALYSES  (Section 7 — required)
# -----------------------------------------------------------------------------

def breakdown_by_time_of_day(trades: list) -> pd.DataFrame:
    """
    Bucket trades into 30-minute windows and report win rate + avg P&L.
    Windows: 7:30, 8:00, 8:30, 9:00, 9:30, 10:00 (CT)
    """
    if not trades:
        return pd.DataFrame()

    df = pd.DataFrame(trades)
    df['entry_timestamp'] = pd.to_datetime(df['entry_timestamp'])
    df['entry_hour_min']  = df['entry_timestamp'].dt.time

    buckets = [
        (time(7, 30), time(8,  0),  '07:30–08:00'),
        (time(8,  0), time(8, 30),  '08:00–08:30'),
        (time(8, 30), time(9,  0),  '08:30–09:00'),
        (time(9,  0), time(9, 30),  '09:00–09:30'),
        (time(9, 30), time(10, 0),  '09:30–10:00'),
        (time(10, 0), time(10, 30), '10:00–10:30'),
    ]

    rows = []
    for start, end, label in buckets:
        mask   = df['entry_hour_min'].apply(lambda t: start <= t < end)
        subset = df[mask]
        if len(subset) == 0:
            rows.append({'window': label, 'trades': 0, 'win_rate': None,
                         'avg_pnl': None, 'total_pnl': 0})
            continue
        rows.append({
            'window'   : label,
            'trades'   : len(subset),
            'win_rate' : round((subset['net_pnl'] > 0).mean() * 100, 1),
            'avg_pnl'  : round(subset['net_pnl'].mean(), 2),
            'total_pnl': round(subset['net_pnl'].sum(), 2),
        })

    result = pd.DataFrame(rows)
    print("\n── Time of Day Breakdown ──")
    print(result.to_string(index=False))
    return result


def breakdown_by_day_of_week(trades: list) -> pd.DataFrame:
    """Report win rate and P&L per day of week (0=Monday, 4=Friday)."""
    if not trades:
        return pd.DataFrame()

    df   = pd.DataFrame(trades)
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    rows = []
    for dow, name in enumerate(days):
        subset = df[df['day_of_week'] == dow]
        if len(subset) == 0:
            rows.append({'day': name, 'trades': 0,
                         'win_rate': None, 'total_pnl': 0})
            continue
        rows.append({
            'day'      : name,
            'trades'   : len(subset),
            'win_rate' : round((subset['net_pnl'] > 0).mean() * 100, 1),
            'avg_pnl'  : round(subset['net_pnl'].mean(), 2),
            'total_pnl': round(subset['net_pnl'].sum(), 2),
        })

    result = pd.DataFrame(rows)
    print("\n── Day of Week Breakdown ──")
    print(result.to_string(index=False))
    return result


def breakdown_by_month(trades: list) -> pd.DataFrame:
    """Report win rate and P&L per calendar month."""
    if not trades:
        return pd.DataFrame()

    df = pd.DataFrame(trades)
    df['entry_timestamp'] = pd.to_datetime(df['entry_timestamp'])
    df['month'] = df['entry_timestamp'].dt.to_period('M')

    rows = []
    for month, subset in df.groupby('month'):
        rows.append({
            'month'    : str(month),
            'trades'   : len(subset),
            'win_rate' : round((subset['net_pnl'] > 0).mean() * 100, 1),
            'avg_pnl'  : round(subset['net_pnl'].mean(), 2),
            'total_pnl': round(subset['net_pnl'].sum(), 2),
        })

    result = pd.DataFrame(rows)
    print("\n── Monthly Breakdown ──")
    print(result.to_string(index=False))
    return result


def breakdown_long_vs_short(trades: list) -> pd.DataFrame:
    """Report all metrics separately for long and short trades."""
    if not trades:
        return pd.DataFrame()

    df   = pd.DataFrame(trades)
    rows = []
    for direction in ['long', 'short']:
        subset = df[df['direction'] == direction]
        if len(subset) == 0:
            continue
        rows.append({
            'direction': direction,
            'trades'   : len(subset),
            'win_rate' : round((subset['net_pnl'] > 0).mean() * 100, 1),
            'avg_pnl'  : round(subset['net_pnl'].mean(), 2),
            'total_pnl': round(subset['net_pnl'].sum(), 2),
        })

    result = pd.DataFrame(rows)
    print("\n── Long vs Short Breakdown ──")
    print(result.to_string(index=False))
    return result


def breakdown_exit_reasons(trades: list) -> pd.DataFrame:
    """Show how many trades exited via target, stop, or session end."""
    if not trades:
        return pd.DataFrame()

    df   = pd.DataFrame(trades)
    rows = []
    for reason in ['target', 'stop', 'session_end']:
        subset = df[df['exit_reason'] == reason]
        rows.append({
            'exit_reason': reason,
            'count'      : len(subset),
            'total_pnl'  : round(subset['net_pnl'].sum(), 2) if len(subset) > 0 else 0,
        })

    result = pd.DataFrame(rows)
    print("\n── Exit Reason Breakdown ──")
    print(result.to_string(index=False))
    return result


def breakdown_by_tier(trades: list) -> pd.DataFrame:
    """Strategy B only: compare Tier 1 vs Tier 2 signals."""
    df = pd.DataFrame(trades)
    if 'signal_tier' not in df.columns or df['signal_tier'].isna().all():
        return pd.DataFrame()

    rows = []
    for tier in [1, 2]:
        subset = df[df['signal_tier'] == tier]
        if len(subset) == 0:
            continue
        rows.append({
            'tier'     : tier,
            'trades'   : len(subset),
            'win_rate' : round((subset['net_pnl'] > 0).mean() * 100, 1),
            'avg_pnl'  : round(subset['net_pnl'].mean(), 2),
            'total_pnl': round(subset['net_pnl'].sum(), 2),
        })

    result = pd.DataFrame(rows)
    print("\n── MACD Tier Breakdown (Strategy B) ──")
    print(result.to_string(index=False))
    return result


# -----------------------------------------------------------------------------
# STRATEGY COMPARISON  (Section 11)
# -----------------------------------------------------------------------------

def compare_strategies(metrics_a: dict, metrics_b: dict) -> pd.DataFrame:
    """
    Score Strategy A vs B using the weighted decision matrix from Section 11.
    Profit Factor: 25%, Win Rate: 15%, Max Drawdown: 20%,
    Trade Frequency: 10%, printed note on out-of-sample: 30% (manual).
    """
    rows = []
    for m in [metrics_a, metrics_b]:
        rows.append({
            'Strategy'     : m['label'],
            'Total Trades' : m['total_trades'],
            'Win Rate %'   : m['win_rate_pct'],
            'Profit Factor': m['profit_factor'],
            'Total P&L $'  : m['total_net_pnl'],
            'Max DD $'     : m['max_drawdown_$'],
            'Sharpe'       : m['sharpe_ratio'],
            'Avg Win $'    : m['avg_win'],
            'Avg Loss $'   : m['avg_loss'],
            'Expectancy $' : m['expectancy'],
        })

    result = pd.DataFrame(rows)
    print("\n" + "=" * 60)
    print("STRATEGY COMPARISON")
    print("=" * 60)
    print(result.to_string(index=False))

    # Simple weighted score (out-of-sample consistency excluded — manual review)
    def score_metric(a_val, b_val, higher_is_better=True):
        if higher_is_better:
            best = max(a_val, b_val)
            return (10 if a_val == best else round(10 * a_val / best, 1),
                    10 if b_val == best else round(10 * b_val / best, 1))
        else:
            best = min(a_val, b_val)
            return (10 if a_val == best else round(10 * best / a_val, 1),
                    10 if b_val == best else round(10 * best / b_val, 1))

    pf_a,  pf_b  = score_metric(metrics_a['profit_factor'], metrics_b['profit_factor'])
    wr_a,  wr_b  = score_metric(metrics_a['win_rate_pct'],  metrics_b['win_rate_pct'])
    dd_a,  dd_b  = score_metric(abs(metrics_a['max_drawdown_$']),
                                 abs(metrics_b['max_drawdown_$']), higher_is_better=False)

    score_a = pf_a * 0.25 + wr_a * 0.15 + dd_a * 0.20
    score_b = pf_b * 0.25 + wr_b * 0.15 + dd_b * 0.20

    print(f"\nWeighted Score (70% of criteria — OOS consistency excluded):")
    print(f"  {metrics_a['label']}: {score_a:.2f}")
    print(f"  {metrics_b['label']}: {score_b:.2f}")
    print(f"  Note: manually assess out-of-sample consistency (30% weight) "
          f"before final decision.\n")

    return result


# -----------------------------------------------------------------------------
# HELPERS
# -----------------------------------------------------------------------------

def _max_consecutive(bool_arr: np.ndarray, target: bool) -> int:
    max_run = 0
    current = 0
    for val in bool_arr:
        if val == target:
            current += 1
            max_run = max(max_run, current)
        else:
            current = 0
    return max_run


def _max_drawdown(equity_curve: np.ndarray):
    """Return (max_drawdown_dollars, max_drawdown_pct_of_peak)."""
    if len(equity_curve) == 0:
        return 0, 0
    peak   = np.maximum.accumulate(equity_curve)
    dd     = equity_curve - peak
    max_dd = float(dd.min())

    # Percent of peak
    peak_val = peak[np.argmin(dd)]
    if peak_val <= 0:
        max_dd_pct = 0.0
    else:
        max_dd_pct = (max_dd / peak_val) * 100

    return max_dd, max_dd_pct


def _sharpe_ratio(daily_pnl: np.ndarray, periods_per_year: int = 252) -> float:
    """Annualized Sharpe Ratio assuming risk-free rate = 0."""
    if len(daily_pnl) < 2:
        return 0.0
    mean = np.mean(daily_pnl)
    std  = np.std(daily_pnl, ddof=1)
    if std == 0:
        return 0.0
    return float(mean / std * np.sqrt(periods_per_year))


def _print_summary(m: dict):
    print(f"\n{'=' * 50}")
    print(f"  BACKTEST RESULTS — {m['label']}")
    print(f"{'=' * 50}")
    print(f"  Total Trades      : {m['total_trades']}")
    print(f"  Trading Days      : {m['total_trading_days']}")
    print(f"  Trades/Day (avg)  : {m['trades_per_day']}")
    print(f"  Win Rate          : {m['win_rate_pct']}%")
    print(f"  Profit Factor     : {m['profit_factor']}")
    print(f"  Total Net P&L     : ${m['total_net_pnl']:,.2f}")
    print(f"  Gross Profit      : ${m['gross_profit']:,.2f}")
    print(f"  Gross Loss        : ${m['gross_loss']:,.2f}")
    print(f"  Avg Win           : ${m['avg_win']:.2f}")
    print(f"  Avg Loss          : ${m['avg_loss']:.2f}")
    print(f"  Expectancy/Trade  : ${m['expectancy']:.2f}")
    print(f"  Max Consec. Wins  : {m['max_cons_wins']}")
    print(f"  Max Consec. Losses: {m['max_cons_losses']}")
    print(f"  Max Drawdown      : ${m['max_drawdown_$']:.2f}  ({m['max_drawdown_pct']:.1f}%)")
    print(f"  Sharpe Ratio      : {m['sharpe_ratio']}")
    print(f"{'=' * 50}\n")
