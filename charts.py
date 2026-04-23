# =============================================================================
# charts.py
# MNQ Backtest — Visualization
# Produces equity curves, drawdown charts, and breakdown charts.
# =============================================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime


def plot_equity_curve(metrics_list: list, title: str = "Equity Curve",
                      save_path: str = None):
    """
    Plot one or more equity curves on the same chart.

    Args:
        metrics_list: List of metric dicts from compute_metrics().
                      Each must have 'equity_curve' and 'label' keys.
        title:        Chart title.
        save_path:    If provided, save figure to this path instead of showing.
    """
    fig, axes = plt.subplots(2, 1, figsize=(14, 9),
                              gridspec_kw={'height_ratios': [3, 1]})
    fig.suptitle(title, fontsize=14, fontweight='bold')

    colors = ['#2196F3', '#FF5722', '#4CAF50', '#9C27B0']

    for idx, m in enumerate(metrics_list):
        ec    = np.array(m['equity_curve'])
        label = m['label']
        color = colors[idx % len(colors)]

        # Equity curve
        axes[0].plot(ec, label=label, color=color, linewidth=1.5)
        axes[0].axhline(0, color='grey', linestyle='--', linewidth=0.8, alpha=0.6)

        # Drawdown
        peak = np.maximum.accumulate(ec)
        dd   = ec - peak
        axes[1].fill_between(range(len(dd)), dd, 0,
                              alpha=0.4, color=color, label=label)

    axes[0].set_ylabel('Cumulative Net P&L ($)')
    axes[0].legend(loc='upper left')
    axes[0].grid(True, alpha=0.3)
    axes[0].yaxis.set_major_formatter(
        plt.FuncFormatter(lambda x, _: f'${x:,.0f}'))

    axes[1].set_ylabel('Drawdown ($)')
    axes[1].set_xlabel('Trade Number')
    axes[1].grid(True, alpha=0.3)
    axes[1].yaxis.set_major_formatter(
        plt.FuncFormatter(lambda x, _: f'${x:,.0f}'))

    plt.tight_layout()
    _save_or_show(fig, save_path)


def plot_monthly_pnl(trades: list, label: str = "Strategy",
                     save_path: str = None):
    """Bar chart of monthly net P&L."""
    if not trades:
        return

    df = pd.DataFrame(trades)
    df['entry_timestamp'] = pd.to_datetime(df['entry_timestamp'])
    df['month'] = df['entry_timestamp'].dt.to_period('M')
    monthly = df.groupby('month')['net_pnl'].sum()

    fig, ax = plt.subplots(figsize=(12, 5))
    colors  = ['#4CAF50' if v >= 0 else '#F44336' for v in monthly.values]
    ax.bar(range(len(monthly)), monthly.values, color=colors, edgecolor='white')
    ax.set_xticks(range(len(monthly)))
    ax.set_xticklabels([str(m) for m in monthly.index], rotation=45, ha='right')
    ax.axhline(0, color='black', linewidth=0.8)
    ax.set_title(f'{label} — Monthly Net P&L', fontweight='bold')
    ax.set_ylabel('Net P&L ($)')
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f'${x:,.0f}'))
    ax.grid(True, axis='y', alpha=0.3)
    plt.tight_layout()
    _save_or_show(fig, save_path)


def plot_time_of_day(breakdown_df: pd.DataFrame, label: str = "Strategy",
                     save_path: str = None):
    """Bar chart showing win rate by time of day bucket."""
    if breakdown_df.empty:
        return

    fig, ax = plt.subplots(figsize=(10, 5))
    bd = breakdown_df.dropna(subset=['win_rate'])
    colors = ['#4CAF50' if w >= 50 else '#F44336' for w in bd['win_rate']]
    ax.bar(bd['window'], bd['win_rate'], color=colors, edgecolor='white')
    ax.axhline(50, color='black', linestyle='--', linewidth=0.8, label='50% break-even')
    ax.set_title(f'{label} — Win Rate by Time of Day (CT)', fontweight='bold')
    ax.set_ylabel('Win Rate (%)')
    ax.set_ylim(0, 100)
    ax.legend()
    ax.grid(True, axis='y', alpha=0.3)
    plt.tight_layout()
    _save_or_show(fig, save_path)


def plot_trade_distribution(trades: list, label: str = "Strategy",
                             save_path: str = None):
    """Histogram of trade P&L distribution."""
    if not trades:
        return

    df  = pd.DataFrame(trades)
    pnl = df['net_pnl'].values

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.hist(pnl, bins=30, color='#2196F3', edgecolor='white', alpha=0.8)
    ax.axvline(0, color='red', linestyle='--', linewidth=1.2, label='Break-even')
    ax.axvline(pnl.mean(), color='green', linestyle='-', linewidth=1.2,
               label=f'Mean: ${pnl.mean():.2f}')
    ax.set_title(f'{label} — Trade P&L Distribution', fontweight='bold')
    ax.set_xlabel('Net P&L per Trade ($)')
    ax.set_ylabel('Frequency')
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    _save_or_show(fig, save_path)


def plot_optimization_heatmap(results_df: pd.DataFrame,
                               x_param: str, y_param: str,
                               metric: str = 'profit_factor',
                               label: str = "Optimization",
                               save_path: str = None):
    """
    2D heatmap of two parameters vs a performance metric.
    Useful for visualizing the optimization landscape.
    """
    if results_df.empty:
        return

    pivot = results_df.pivot_table(
        values=metric,
        index=y_param,
        columns=x_param,
        aggfunc='mean'
    )

    fig, ax = plt.subplots(figsize=(10, 6))
    im = ax.imshow(pivot.values, cmap='RdYlGn', aspect='auto')
    ax.set_xticks(range(len(pivot.columns)))
    ax.set_yticks(range(len(pivot.index)))
    ax.set_xticklabels(pivot.columns)
    ax.set_yticklabels(pivot.index)
    ax.set_xlabel(x_param)
    ax.set_ylabel(y_param)
    ax.set_title(f'{label} — {metric} Heatmap', fontweight='bold')
    plt.colorbar(im, ax=ax, label=metric)

    # Annotate cells
    for i in range(len(pivot.index)):
        for j in range(len(pivot.columns)):
            val = pivot.values[i, j]
            if not np.isnan(val):
                ax.text(j, i, f'{val:.2f}', ha='center', va='center',
                        fontsize=8, color='black')

    plt.tight_layout()
    _save_or_show(fig, save_path)


def plot_all(metrics: dict, trades: list, save_dir: str = None):
    """
    Convenience function — generate all charts for a single strategy.
    """
    from metrics import (breakdown_by_time_of_day, breakdown_by_month,
                          breakdown_long_vs_short)

    label = metrics.get('label', 'Strategy')

    plot_equity_curve(
        [metrics], title=f"{label} — Equity Curve",
        save_path=f"{save_dir}/{label}_equity.png" if save_dir else None)

    plot_monthly_pnl(
        trades, label=label,
        save_path=f"{save_dir}/{label}_monthly.png" if save_dir else None)

    tod = breakdown_by_time_of_day(trades)
    plot_time_of_day(
        tod, label=label,
        save_path=f"{save_dir}/{label}_time_of_day.png" if save_dir else None)

    plot_trade_distribution(
        trades, label=label,
        save_path=f"{save_dir}/{label}_distribution.png" if save_dir else None)


# -----------------------------------------------------------------------------
# HELPER
# -----------------------------------------------------------------------------

def _save_or_show(fig, save_path):
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"[Chart] Saved: {save_path}")
        plt.close(fig)
    else:
        plt.show()
        plt.close(fig)
