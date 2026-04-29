# Trading Sim Coach — Project Specification

A Flask-based web app that turns historical MNQ/MES futures data into a deliberate-practice trading simulator with built-in AI coaching feedback after every trade.

The goal: compress months of screen time into focused practice sessions, with immediate feedback that helps the user develop pattern recognition and trade discipline without risking real money.

---

## Core Concept

The user loads historical MNQ/MES data, picks a day and time window, and the chart "replays" candle by candle as if it's happening live. They can buy, sell, set stops, and manage positions just like a real platform. After each trade closes (or even during), the app analyzes what they did and tells them — honestly — whether the trade was good, what they did right, what they did wrong, and what to look for next time.

Think of it as a flight simulator with a coach sitting next to you.

---

## Tech Stack

- **Backend:** Python 3.11+, Flask
- **Frontend:** HTML/CSS/JavaScript (vanilla or lightweight framework — no React build complexity needed)
- **Charting:** Lightweight Charts by TradingView (free, embeddable, performant) or Chart.js as fallback
- **Data storage:** CSV files for historical data, SQLite for trade journal/sessions
- **AI feedback:** Rule-based logic only — deterministic, free, no API calls. All feedback is computed in Python from trade data and chart context.
- **Data processing:** pandas for CSV manipulation and resampling

---

## Data Layer

### Input Data Format

Source files are 20-second OHLCV CSVs at paths like:
`C:\Users\sherw\OneDrive\Desktop\development\Trading_Testing\Stock-Research\mnq_20sec_clean.csv`

**Confirmed format:** No header row. Each line is:
```
2024-01-02 07:30:00,16828.0,16828.0,16821.75,16822.75,322
```

Columns in order:
1. `timestamp` — format `YYYY-MM-DD HH:MM:SS` (assume UTC unless specified otherwise — the app should let user toggle display timezone to CT/ET/PT)
2. `open` — float
3. `high` — float
4. `low` — float
5. `close` — float
6. `volume` — integer

Build a `DataLoader` class that:

- Reads CSVs on demand (don't load everything into memory at startup)
- Uses `pandas.read_csv` with explicit `names=['timestamp', 'open', 'high', 'low', 'close', 'volume']` and `header=None` since there's no header row
- Parses `timestamp` as datetime with `parse_dates=['timestamp']`
- Validates column structure (6 columns, expected types)
- Supports MNQ and MES (extensible to ES, NQ, other instruments) — file naming convention: `{symbol}_20sec_clean.csv` (e.g., `mnq_20sec_clean.csv`, `mes_20sec_clean.csv`)
- Indexes by timestamp for fast date/time slicing
- Caches recently used date ranges in memory using a simple dict cache keyed by `(symbol, date, timeframe)`
- Exposes a method `get_candles(symbol, start_dt, end_dt, timeframe)` that returns a list of dicts ready for JSON serialization

**Important:** MNQ tick size is 0.25 (matches the 16828.0, 16821.75 values in the sample). Validate that all prices are multiples of 0.25 during data load — log any anomalies but don't reject the file.

### Timeframe Aggregation

The base data is 20-second. The app must support resampling on the fly to:
- 20s (native)
- 30s (aggregate 1.5 candles — handle edge case by using 30s buckets aligned to clock)
- 1m (aggregate 3 candles)
- 5m (for higher-timeframe context if user wants it)

Resampling logic in pandas:
```python
df.resample('30S').agg({
    'open': 'first',
    'high': 'max',
    'low': 'min',
    'close': 'last',
    'volume': 'sum'
})
```

---

## Frontend / UI

### Layout

```
+------------------------------------------------------------+
|  [Logo] Trading Sim Coach     Account: $5,000  P&L: +$120  |
+------------------------------------------------------------+
| [Session Setup]  [Indicators]  [Trade Log]  [Coach]        |
+------------------------------------------------------------+
|                                                            |
|                  CHART AREA (main view)                    |
|                                                            |
|                                                            |
+------------------------------------------------------------+
|  [Buy Mkt] [Sell Mkt]  Qty: [1]  SL: [____] TP: [____]    |
|  [<<] [<] [Pause/Play] [>] [>>]  Speed: [5s ▼]  Time: HH:MM|
+------------------------------------------------------------+
```

### Session Setup Modal

Before each session, user picks:

- **Instrument:** MNQ or MES (more later)
- **Date:** Calendar picker, restricted to dates available in the loaded CSV
- **Start time:** Time picker (e.g., "01:00 AM")
- **End time:** Time picker (or "session end")
- **Timeframe:** 20s / 30s / 1m
- **Starting balance:** Default $5,000, configurable
- **Playback speed:** 1s / 2s / 5s / 10s per candle, plus "real time" option
- **Difficulty mode:**
  - *Practice* — can rewind freely, take retries
  - *Realistic* — no rewind, one shot per session
  - *Blind* — chart starts mid-session with hidden context, reveals as it plays

### Chart Component

Use **Lightweight Charts** by TradingView. It's:
- Free for non-commercial use
- Performant with thousands of candles
- Has built-in zoom, pan, crosshair
- Supports multiple panes (price + RSI below)
- Handles markers and trend lines

Required features on the chart:
- Candlestick rendering (green/red, configurable)
- Volume histogram beneath
- Indicator overlays (see below)
- Trade markers — entry as triangle, exit as inverted triangle
- Stop loss and take profit lines that follow the position
- Crosshair with price/time readout
- Right-side price axis with current price highlight

### Playback Controls

- **Play/Pause:** Spacebar shortcut
- **Speed selector:** 1s, 2s, 5s, 10s, 30s per candle
- **Step forward:** One candle at a time (right arrow)
- **Step back:** One candle at a time (left arrow) — *only in Practice mode*
- **Rewind to start:** Button — *only in Practice mode*
- **Skip forward:** Jump 10 candles
- **Time display:** Current candle's timestamp, prominently shown

### Indicators (Configurable)

Ship with these confirmed indicators, each toggleable from the UI:

- **EMA(9)** — exponential moving average, default cyan, plotted on price chart
- **SMA(14)** — simple moving average, default white, plotted on price chart (when both EMA and SMA visible, the crossover acts as a momentum signal)
- **Bollinger Bands(20, 2)** — upper and lower bands plus middle line, dashed style, plotted on price chart. Standard deviation multiplier configurable.
- **Parabolic SAR(0.02, 0.2)** — dot-style indicator on price chart. Acceleration factor (start/increment) and max value should be configurable. Used primarily as a trailing stop reference.
- **RSI(14)** — separate pane below price chart, with horizontal lines at 30 (oversold), 50 (midline), and 70 (overbought)
- **Volume** — histogram beneath price chart, color-coded green/red to match candle direction. This is always on by default since volume is critical context.

Each indicator has a settings modal where the user can adjust:
- Period / lookback
- Color
- Line style (solid, dashed, dotted)
- Visibility on/off
- For PSAR: acceleration factor and max
- For Bollinger: standard deviation multiplier
- For RSI: overbought/oversold thresholds

Save preferences to localStorage so they persist across sessions.

**Compute indicators server-side in Python.** Use `pandas-ta` library for clean implementations of all five — it handles edge cases properly. Sample code:

```python
import pandas_ta as ta

df['ema_9'] = ta.ema(df['close'], length=9)
df['sma_14'] = ta.sma(df['close'], length=14)

bb = ta.bbands(df['close'], length=20, std=2)
df['bb_upper'] = bb['BBU_20_2.0']
df['bb_middle'] = bb['BBM_20_2.0']
df['bb_lower'] = bb['BBL_20_2.0']

psar = ta.psar(df['high'], df['low'], df['close'], af0=0.02, af=0.02, max_af=0.2)
df['psar_long'] = psar['PSARl_0.02_0.2']
df['psar_short'] = psar['PSARs_0.02_0.2']

df['rsi_14'] = ta.rsi(df['close'], length=14)
```

Indicators are computed once when the session loads (over the full requested time range plus a warmup buffer of ~50 candles before the start time so values are valid from candle 1) and shipped to the frontend with the candle data. The frontend just renders — no calculation in JavaScript.

---

## Trading Logic

### Order Types

- **Market Buy / Market Sell:** Fills immediately at current candle close (or next candle open for realism)
- **Limit Order:** Fills only if price reaches the specified level
- **Stop Loss:** Closes position when price hits the stop level
- **Take Profit:** Closes position when price hits the target level
- **Bracket Order:** Combines entry + stop + target as one OCO unit

### Position Management

A `Position` class tracks:
- Entry price, time, side (long/short), quantity
- Current unrealized P&L based on latest candle close
- Stop loss and take profit levels
- Whether SL/TP was set at entry or modified later
- Maximum favorable excursion (MFE) — best unrealized profit reached
- Maximum adverse excursion (MAE) — worst unrealized loss reached

### P&L Calculation

For MNQ (Micro E-mini Nasdaq-100):
- $0.50 per tick (0.25 point increment)
- $2.00 per point per contract
- Commission: configurable, default $0.50 round-trip per contract

For MES (Micro E-mini S&P 500):
- $1.25 per tick (0.25 point increment)
- $5.00 per point per contract

Build these as constants in a `contracts.py` module so adding new instruments is easy.

### Fill Logic

When a candle plays and the user has a pending order:
- **Stop loss for long:** triggers if candle low <= stop price → fill at stop price
- **Take profit for long:** triggers if candle high >= target price → fill at target price
- **Stop loss for short:** triggers if candle high >= stop price
- **Take profit for short:** triggers if candle low <= target price
- **If both stop and target are hit in the same candle:** assume worst case (stop fills first) for realism. This is industry standard for backtesting.

### Realism Touches

- Add 1-tick slippage on market orders (configurable)
- Apply commission on every round trip
- Show updated account balance after every closed trade
- Track running drawdown — if account drops below a threshold (e.g., 50% of starting balance), show a warning

---

## The Coaching System (The Killer Feature)

This is what differentiates the app from a generic sim. After every closed trade, the coach analyzes the trade and gives feedback in two layers — all rule-based, all in Python, all instant.

### Layer 1: Instant Rule-Based Feedback (Always On)

Computed in Python from the trade data and chart context. Triggered immediately when a trade closes. Each check is a discrete function in `coach/rules.py` that takes `(trade, session_history, chart_context)` and returns either `None` (rule doesn't apply) or a `Feedback` object with:
- `severity`: "info" | "good" | "warning" | "critical"
- `message`: short string shown to user
- `category`: "sizing" | "entry" | "exit" | "risk" | "pattern" | "psychology"

Run all rules after each trade and display the top 3-5 most relevant pieces of feedback (prioritize by severity: critical > warning > good > info).

**Position sizing checks:**
- Risk percentage of account: warn if >2%, critical if >5%, good if 0.5-1.5%
- Consistency: flag if this trade's risk is >3x the user's average risk for the session
- "Risked 4% of account on this trade — typically 1-2% is healthier."
- "Position size was consistent with your other trades. Good discipline."

**Entry quality checks:**
- Counter-trend: long when price is below SMA(14) and EMA(9), or short when above
- Extended entry: bought near upper Bollinger Band or sold near lower band
- Momentum confirmation: RSI direction agrees with trade direction at entry
- PSAR alignment: trade direction agrees with current PSAR signal
- "Entered counter-trend (price below moving averages, you went long). High-risk setup."
- "Entered with momentum confirmation — RSI rising and price above SMA. Solid context."
- "Bought near upper Bollinger Band — extended entry, low margin for error."
- "PSAR was above price (bearish) when you went long. Trading against the trailing stop signal."

**Exit quality checks:**
- MFE vs realized: did the trade hit a meaningful favorable target before exit?
- Held too long: if MFE was 2x stop distance and exit was negative
- Cut winner early: if exit was <50% of MFE
- Stopped at obvious level: stop was within 2 ticks of recent swing high/low
- "Held this trade for 12 candles. Initial favorable move of 25 points faded — you exited at +5."
- "Stopped out at exact swing high — your stop was placed at an obvious level. Consider 1-2 ticks beyond next time."
- "Cut winner early. Trade went 25 points in your favor before reversing — you exited at +8 (32% of available move)."

**Risk management checks:**
- No stop loss set at entry: critical warning
- Stop widened during trade: critical warning, this is the cardinal sin
- Risk:reward at entry: was it at least 1:1? Was it 1:2+?
- "No stop loss set on this trade. Always set a stop before entry, even on quick scalps."
- "Moved stop further from price after entry. This is a red flag — never widen a stop."
- "Took profit at 1.5R. Above your average — trending in the right direction."

**Pattern checks (across session, not just this trade):**
- Losing streak: 3+ losses in a row
- Revenge trading: entry within 60 seconds of a loss
- Same setup repeating: detect when user takes structurally similar trades
- Trade frequency: warn if >X trades per hour (overtrading)
- "This is your 3rd losing trade in a row. Consider stepping away or going to sim-only mode."
- "Entered this trade 30 seconds after your last loss. Watch for revenge trading patterns."
- "You've taken 8 trades in 20 minutes. Overtrading is a red flag — quality over quantity."

**Psychology checks:**
- Tilt detection: combination of fast trades + counter-trend + bigger size = warning
- Discipline win: user followed plan despite drawdown earlier in session

### Layer 2: Trade Score

After each trade, generate a numerical score from -100 to +100:

**Process score (0-100):** Did the user follow good trading principles?
- +20 if stop loss was set at entry
- +15 if risk was 0.5-2% of account
- +15 if risk:reward at entry was at least 1:1.5
- +10 if entry aligned with trend (price above MAs for longs, below for shorts)
- +10 if entry had momentum confirmation (RSI agreeing)
- +10 if stop was placed beyond a meaningful level (not at obvious round numbers or exact swings)
- +10 if user did not widen stop during trade
- +10 if exit followed plan (hit stop or target, not panicked manual close)

**Outcome score (-100 to +100):**
- Based on R-multiple (P&L divided by initial risk)
- +20 per R of profit, capped at +100
- -20 per R of loss, capped at -100
- A 1R winner = +20 outcome score, a 2R winner = +40, a 3R+ winner = +60 to +100
- A 1R loss = -20, a 2R loss = -40, etc.

**Combined score:** `(process_score * 0.7) + (outcome_score * 0.3)`

This weighting favors process — because in trading, good process with bad outcome is still a good trade, and bad process with good outcome is still a bad trade (just lucky).

Show the score prominently after each trade with a visual gauge (red <0, yellow 0-50, green 50+). Include the breakdown so the user can see what dragged or boosted the score.

### Session Summary

At the end of each session (when user clicks "End Session"), display:

- **Net P&L** in dollars and percent
- **Number of trades** taken
- **Win rate**
- **Average winner / average loser**
- **R-multiple distribution** (how many trades were +1R, +2R, -1R, etc.) as a histogram
- **Largest winner and loser**
- **Average process score** across all trades — this is the most important metric to track over time
- **Average outcome score** across all trades
- **Time-of-day analysis** — break trades into 30-minute buckets, show win rate per bucket
- **Setup analysis** — if user tagged setups, which performed best
- **Top 3 actionable insights** — the rules engine compiles the most-frequently-triggered warnings across the session into a summary. Example output:
  - "You set no stop on 3 of 8 trades. Cardinal rule: every trade needs a stop."
  - "Your average risk per trade was 3.2%. Healthy range is 0.5-2%."
  - "60% of your losses came after a previous loss. Watch for revenge trading patterns."

---

## Trade Journal

Every trade is automatically logged to SQLite with:

- Trade ID, session ID, timestamp
- Instrument, side, quantity
- Entry price, exit price, stop, target
- P&L (gross and net of commissions)
- Duration in candles and minutes
- MFE, MAE
- Indicator values at entry (VWAP, RSI, etc.)
- User-provided tags (e.g., "VWAP rejection", "FVG fill", "trend continuation")
- User-provided notes (free text field, prompted after each trade)
- Coach feedback (rule-based + AI if generated)
- Trade score

A separate "Journal" page lets the user:
- Filter trades by date range, instrument, setup tag, win/loss
- See a chart visualization of each individual trade with entry/exit marked
- Export to CSV for external analysis
- See aggregate stats and charts (equity curve, win rate over time, etc.)

---

## Backend API Endpoints

```
GET  /api/instruments              # list available instruments
GET  /api/dates/<instrument>       # list dates with data for an instrument
GET  /api/candles                  # get candles for instrument/date/timeframe/range
                                   # query params: symbol, start, end, timeframe, indicators (comma-list)
POST /api/session/start            # create a new session
POST /api/session/<id>/order       # place an order
POST /api/session/<id>/modify      # modify SL/TP on open position
POST /api/session/<id>/close       # close a position manually
POST /api/session/<id>/end         # end the session, get summary
GET  /api/session/<id>/state       # get current session state
GET  /api/trades                   # list all trades (with filters)
GET  /api/trades/<id>              # get single trade with full context including coach feedback
GET  /api/stats                    # get aggregate user stats
```

---

## Project Structure

```
trading-sim-coach/
├── app.py                      # Flask app entry point
├── config.py                   # configuration (paths, API keys, contract specs)
├── requirements.txt
├── .env.example                # template for environment variables
├── README.md
│
├── data/
│   ├── loader.py               # CSV loading and caching
│   ├── resample.py             # timeframe aggregation
│   └── csv/                    # raw data files (or symlink to user's data)
│
├── trading/
│   ├── contracts.py            # MNQ, MES specs (tick value, point value)
│   ├── position.py             # Position class
│   ├── order.py                # Order types and fill logic
│   ├── session.py              # SimSession class — manages state
│   └── pnl.py                  # P&L calculations
│
├── indicators/
│   ├── __init__.py
│   ├── ema.py
│   ├── sma.py
│   ├── bollinger.py
│   ├── psar.py
│   ├── rsi.py
│   └── volume.py
│
├── coach/
│   ├── __init__.py
│   ├── rules.py                # rule-based feedback functions (one function per rule)
│   ├── feedback.py             # Feedback dataclass and severity levels
│   └── scoring.py              # trade scoring logic (process + outcome)
│
├── journal/
│   ├── db.py                   # SQLite setup and queries
│   ├── models.py               # Trade and Session models
│   └── stats.py                # aggregate statistics
│
├── api/
│   ├── routes.py               # Flask route handlers
│   └── serializers.py          # JSON serialization helpers
│
├── static/
│   ├── css/
│   ├── js/
│   │   ├── chart.js            # chart setup and update
│   │   ├── playback.js         # playback control logic
│   │   ├── trading.js          # order placement UI
│   │   └── coach.js            # feedback display
│   └── lib/                    # third-party JS (Lightweight Charts)
│
├── templates/
│   ├── base.html
│   ├── session.html            # main trading view
│   ├── journal.html            # trade journal view
│   └── stats.html              # aggregate stats view
│
└── tests/
    ├── test_data_loader.py
    ├── test_position.py
    ├── test_pnl.py
    ├── test_indicators.py
    └── test_coach_rules.py
```

---

## Build Order (For Claude Code)

Build incrementally. Don't try to do everything at once. Suggested order:

### Phase 1: Data + Chart Display (MVP)
1. Set up Flask project structure with `requirements.txt` (flask, pandas, pandas-ta, numpy)
2. Build `DataLoader` to read the no-header CSV with the 6 columns confirmed above
3. Build resampling logic for 20s/30s/1m using pandas resample
4. Create `/api/candles` Flask route that returns JSON candle data for a given symbol/date/time/timeframe
5. Create `/api/dates/<symbol>` route to enumerate available dates in the CSV
6. Build the frontend page with Lightweight Charts displaying static candles
7. Add session setup modal — user picks instrument, date, time window, timeframe

**Acceptance test:** User can load `mnq_20sec_clean.csv`, pick a date and time range, and see candles render correctly at any of the three timeframes.

### Phase 2: Playback Controls
8. Add play/pause/step controls to the UI
9. Implement candle-by-candle playback in JavaScript using `setInterval` or `requestAnimationFrame`
10. Add speed selector (1s / 2s / 5s / 10s / 30s per candle)
11. Add scrubbing/skip controls (forward/back 1 candle, forward 10 candles, restart)
12. Add keyboard shortcuts: spacebar = play/pause, arrows = step, R = restart

**Acceptance test:** User can play through a session at adjustable speed, pause, step manually, and the chart updates smoothly.

### Phase 3: Indicators
13. Install `pandas-ta` and build server-side calculation for EMA(9), SMA(14), Bollinger(20,2), PSAR(0.02, 0.2), RSI(14)
14. Compute indicators with a 50-candle warmup buffer before the user's start time
15. Send indicator values with candle data in the API response
16. Render EMA, SMA, Bollinger, and PSAR overlays on the price chart
17. Render RSI in a separate pane below the price chart with 30/50/70 lines
18. Render volume histogram below price chart
19. Build indicator settings UI — toggle visibility, change colors and periods
20. Persist indicator preferences to localStorage

**Acceptance test:** User can toggle each indicator on/off, change settings, and see correct values rendered.

### Phase 4: Trading Engine
21. Build `Position`, `Order`, `SimSession` classes in Python
22. Implement order placement endpoints (market buy/sell, limit, bracket with SL/TP)
23. Implement fill logic that runs as candles play — check pending orders against each new candle's high/low/open/close
24. Apply worst-case rule when stop and target both hit in same candle (stop fills first)
25. Apply 1-tick slippage on market orders, configurable
26. Apply commission on every round trip (default $0.50)
27. Add position display on chart — entry triangle marker, SL line (red), TP line (green)
28. Add manual close button and modify-SL/TP buttons
29. Show running unrealized P&L and account balance in header
30. Track MFE and MAE for every position

**Acceptance test:** User can place a market buy with stop and target, watch it play out, see correct P&L, and the trade is recorded with MFE/MAE.

### Phase 5: Trade Logging + Journal
31. Set up SQLite schema for sessions and trades
32. Log every trade automatically with full context (entry indicators, exit indicators, MFE/MAE)
33. Build `/journal` page showing trade history with filters
34. Build `/stats` page showing aggregate stats (equity curve, win rate, R-distribution)
35. Add CSV export for trades

**Acceptance test:** Trades persist across sessions. Journal shows full history with the ability to filter by date, instrument, win/loss.

### Phase 6: Coaching System
36. Build `Feedback` dataclass and severity levels in `coach/feedback.py`
37. Implement each rule function in `coach/rules.py` — one function per rule, all in the format `def check_X(trade, history, context) -> Optional[Feedback]`
38. Build `coach/scoring.py` with process score and outcome score calculations
39. Build `/api/session/<id>/feedback/<trade_id>` route that runs all rules against a closed trade and returns top 3-5 feedback items
40. Wire up post-trade feedback display — when a trade closes, show the feedback panel with the score gauge
41. Build end-of-session summary view that aggregates feedback patterns across the session

**Acceptance test:** After every trade, user gets relevant feedback within 100ms (it's all rule-based, no API calls). End-of-session summary surfaces the user's most-frequent issues.

### Phase 7: Polish
42. End-of-session summary export (PDF or formatted HTML)
43. Better UI styling — clean dark theme matching trading platforms
44. Error handling and edge cases (missing data, weekend dates, invalid times)
45. README with setup instructions and screenshots
46. Tests for data loader, position math, fill logic, and at least 5 coaching rules

**Acceptance test:** Fresh clone of repo + `pip install -r requirements.txt` + `python app.py` works on Windows with the user's CSV file path.

---

## Configuration

Create a `.env` file with:

```
DATA_PATH=C:\Users\sherw\OneDrive\Desktop\development\Trading_Testing\Stock-Research
DATABASE_PATH=./journal.db
DEBUG=True
```

Defaults in `config.py`:

```python
DEFAULT_STARTING_BALANCE = 5000
DEFAULT_PLAYBACK_SPEED_MS = 5000
DEFAULT_TIMEFRAME = "30s"
DEFAULT_INSTRUMENT = "MNQ"
COMMISSION_PER_RT = 0.50
SLIPPAGE_TICKS = 1
WARMUP_CANDLES = 50  # candles loaded before user's start time so indicators are valid

# Display timezone — convert from UTC stored timestamps
DISPLAY_TIMEZONE = "America/Chicago"  # CT — change to "America/New_York" for ET
```

---

## Key Design Principles

**The coach must be honest.** The point of this app is to make the user a better trader, not to make them feel good. If they took a bad trade, the feedback says so — directly but constructively. No hedging, no "great job!" for trades that were lucky.

**Process > outcome.** A profitable trade with bad process should still be flagged. A losing trade with good process should still be praised. This is the most important coaching principle to bake into the rule set.

**Realism matters more than features.** Better to have rock-solid fill logic and accurate P&L than 20 indicators that are slightly off. Every shortcut taken will train bad habits.

**Practice > variety.** Encourage the user to trade the same setup repeatedly rather than jumping between strategies. The coach should track which setups the user trades most and surface stats for those specifically.

**Friction in the right places.** Make it easy to take trades, but require the user to set a stop loss. Show a warning if they try to enter without one. The app should embody good habits.

---

## Stretch Goals (Future Phases)

- Multi-timeframe view (price chart with HTF context above)
- Multiplayer mode — two users trade the same session, compare results
- Setup tagging system with statistics per setup
- Export trades to TraderVue/Edgewonk format
- Mobile-responsive UI for tablet replay practice
- Random session generator — coach picks the date/time without showing you, train you to read context cold
- VWAP indicator with session anchoring (was on initial list, deferred to keep MVP focused on the 5 confirmed indicators)
- Multi-account mode — practice prop firm rules (max daily loss, drawdown limits)
- Add ES, NQ, CL, GC, and other major futures
- Tick-data mode for ultra-precise scalping practice
- Optional Claude API integration for deeper trade analysis (defer until rule-based system proves valuable)

---

## Success Metric

The user should be able to take 100 trades in a single weekend session and come out the other side with concrete, written feedback on what they did right and what they did wrong — feedback specific enough to actually change their behavior on the next session.

If the app helps a user identify even one bad habit they didn't know they had, it's done its job.
