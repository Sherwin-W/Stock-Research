# =============================================================================
# config.py
# MNQ Backtest — Global Configuration
# All values sourced directly from MNQ_Backtest_Strategies.md
# =============================================================================

from datetime import time

# -----------------------------------------------------------------------------
# INSTRUMENT
# -----------------------------------------------------------------------------
TICK_SIZE           = 0.25          # index points per tick
TICK_VALUE          = 0.50          # dollars per tick per contract
POINT_VALUE         = 2.00          # dollars per full index point
CONTRACTS           = 1             # fixed position size

# -----------------------------------------------------------------------------
# SESSION FILTER  (Central Time)
# -----------------------------------------------------------------------------
SESSION_START       = time(7, 30)   # no signals before this
SESSION_END         = time(10, 30)  # session closes
LAST_ENTRY          = time(10, 15)  # no new entries after this
FORCE_EXIT_TIME     = time(10, 28)  # force-close any open position

# -----------------------------------------------------------------------------
# RISK PARAMETERS
# -----------------------------------------------------------------------------
STOP_TICKS          = 10            # 2.5 index points
TARGET_TICKS        = 20            # 5.0 index points
STOP_POINTS         = STOP_TICKS   * TICK_SIZE   # 2.5
TARGET_POINTS       = TARGET_TICKS * TICK_SIZE   # 5.0

MAX_TRADES_PER_DAY  = 5
DAILY_LOSS_LIMIT    = -15.00        # dollars — stop trading the day if hit

# -----------------------------------------------------------------------------
# COSTS
# -----------------------------------------------------------------------------
COMMISSION_RT       = 0.70          # dollars, round trip
SLIPPAGE_TICKS      = 1             # ticks per side (entry AND exit)
SLIPPAGE_POINTS     = SLIPPAGE_TICKS * TICK_SIZE   # 0.25 per side
SLIPPAGE_DOLLARS    = SLIPPAGE_TICKS * TICK_VALUE  # $0.50 per side
TOTAL_FRICTION      = COMMISSION_RT + (SLIPPAGE_DOLLARS * 2)  # $1.70

# Net P&L on a winner:  TARGET_TICKS * TICK_VALUE - TOTAL_FRICTION =  8.30
# Net P&L on a loser:  -STOP_TICKS  * TICK_VALUE - TOTAL_FRICTION = -6.70

# -----------------------------------------------------------------------------
# WARM-UP BARS
# -----------------------------------------------------------------------------
WARMUP_BARS_A       = 50            # Strategy A minimum before signals valid
WARMUP_BARS_B       = 60            # Strategy B (MACD needs more)

# -----------------------------------------------------------------------------
# STRATEGY A — EMA CROSS + RSI
# -----------------------------------------------------------------------------
STRATEGY_A = {
    'fast_ema'          : 9,
    'slow_ema'          : 21,
    'rsi_period'        : 9,
    'rsi_oversold'      : 40,        # RSI must have been below this (long)
    'rsi_overbought'    : 60,        # RSI must have been above this (short)
    'rsi_lookback'      : 5,         # bars to look back for oversold/overbought
    'cross_lookback'    : 3,         # bars a cross is still considered fresh
    'ema_separation'    : 0.5,       # minimum |EMA9 - EMA21| to avoid chop
}

# Strategy A optimization grid (Section 8)
STRATEGY_A_GRID = {
    'fast_ema'       : [5, 8, 9, 13],
    'slow_ema'       : [17, 21, 26],
    'rsi_period'     : [7, 9, 14],
    'rsi_oversold'   : [35, 40, 45],
    'rsi_overbought' : [55, 60, 65],
    'ema_separation' : [0.25, 0.5, 1.0],
}

# -----------------------------------------------------------------------------
# STRATEGY B — MACD + RSI
# -----------------------------------------------------------------------------
STRATEGY_B = {
    'macd_fast'         : 12,
    'macd_slow'         : 26,
    'macd_signal'       : 9,
    'rsi_period'        : 9,
    'rsi_upper'         : 55,        # RSI must be below this for longs
    'rsi_lower'         : 45,        # RSI must be above this for shorts
    'rsi_lookback'      : 8,         # bars to check for prior overbought/oversold
    'rsi_os_threshold'  : 45,        # RSI must have been below this (long filter)
    'rsi_ob_threshold'  : 55,        # RSI must have been above this (short filter)
    'hist_min_size'     : 0.5,       # minimum |histogram| to accept signal
    'cross_lookback'    : 3,         # bars a MACD cross is still considered fresh
}

# Strategy B optimization grid (Section 8)
STRATEGY_B_GRID = {
    'macd_fast'      : [8, 12],
    'macd_slow'      : [17, 26],
    'hist_min_size'  : [0.25, 0.5, 1.0],
    'rsi_period'     : [7, 9, 14],
    'rsi_upper'      : [50, 55, 60],
    'rsi_lower'      : [40, 45, 50],
}

# -----------------------------------------------------------------------------
# TRAIN / TEST SPLIT  (Section 8)
# -----------------------------------------------------------------------------
TRAIN_RATIO         = 0.75          # 75% in-sample, 25% out-of-sample

# -----------------------------------------------------------------------------
# STRATEGY C — PARABOLIC SAR + EMA + RSI
# -----------------------------------------------------------------------------
# How it works:
#   50 EMA  = big picture trend filter (only trade in EMA direction)
#   20 EMA  = dynamic support/resistance — SAR flips cluster here
#   SAR     = precise entry timing — flip gives the signal
#   RSI     = confirmation — avoids entries into exhausted moves
#
# Long:  price above 50 EMA + SAR flips below price + RSI confirms
# Short: price below 50 EMA + SAR flips above price + RSI confirms
# -----------------------------------------------------------------------------
STRATEGY_C = {
    'sar_step'          : 0.04,     # acceleration factor step (your setting)
    'sar_max'           : 0.26,     # maximum acceleration factor (your setting)
    'fast_ema'          : 20,       # dynamic support/resistance
    'slow_ema'          : 50,       # trend filter
    'rsi_period'        : 9,
    'rsi_oversold'      : 55,       # RSI below this for longs (relaxed for 20s bars)
    'rsi_overbought'    : 45,       # RSI above this for shorts (relaxed for 20s bars)
    'ema_proximity'     : 10.0,     # price within this many points of 20 EMA (real MNQ)
    'sar_lookback'      : 3,        # bars a SAR flip is still considered fresh
    'use_trend_filter'  : False,    # 50 EMA trend filter (disable — too restrictive on 20s)
}

# Strategy C optimization grid
STRATEGY_C_GRID = {
    'sar_step'       : [0.02, 0.04, 0.05, 0.06],
    'sar_max'        : [0.20, 0.26, 0.30],
    'fast_ema'       : [15, 20, 25],
    'slow_ema'       : [40, 50, 60],
    'rsi_period'     : [7, 9, 14],
    'rsi_oversold'   : [35, 40, 45],
    'rsi_overbought' : [55, 60, 65],
    'ema_proximity'  : [1.5, 2.5, 5.0],
}

WARMUP_BARS_C       = 60            # Strategy C — needs 50 EMA to stabilize
