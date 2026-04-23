# Trading Automation Instructions (MNQ & MES)

## Scope
This document defines two intraday trading strategies for:
- MNQ (Micro Nasdaq Futures)
- MES (Micro S&P Futures)

Timezone: **Eastern Time (EST)**
Primary session: **Market Open (9:30 AM EST)**

---

# General Rules

- Only trade during regular market open (starting 9:30 AM EST)
- Use:
  - 5-minute timeframe for range identification
  - 1-minute timeframe for execution
- Only take **one setup per strategy per day**
- Maintain strict **risk management (1:2 risk-to-reward minimum)**
- Do NOT chase trades outside defined conditions

---

# Definitions

## Fair Value Gap (FVG)
A Fair Value Gap is a **3-candle pattern** where:

- All three candles are the **same color** (all bullish or all bearish)
- The middle candle moves aggressively
- There is a **gap between the wicks**:
  - Bullish FVG: low of 3rd candle > high of 1st candle
  - Bearish FVG: high of 3rd candle < low of 1st candle

This represents inefficiency and strong directional intent.

---

# Strategy 1: Opening Range Break + Immediate Entry

## Step 1: Define Opening Range
- On the **5-minute chart**
- Identify the **first candle at 9:30 AM EST**
- Mark:
  - High
  - Low

This defines the **Opening Range**

---

## Step 2: Drop to 1-Minute Chart
- Monitor price action relative to the range

---

## Step 3: Wait for FVG Breakout
- Wait for a **Fair Value Gap (FVG)** to form
- The FVG must:
  - Break **above the range high** (bullish)
  - OR break **below the range low** (bearish)

---

## Step 4: Entry
- Enter **on the next candle immediately after the FVG forms**

---

## Step 5: Risk Management
- Stop Loss:
  - Placed just outside the opening range
  - (Above high for shorts, below low for longs)

- Take Profit:
  - Fixed **1:2 Risk-to-Reward**

---

## Key Idea
- The breakout + FVG confirms **who took control**
- Entry is **aggressive and immediate**

---

# Strategy 2: Opening Range Break + Retest

## Step 1: Define Opening Range
- On the **5-minute chart**
- Use the **first 15 minutes (9:30–9:45 AM EST)**
- Mark:
  - High wick
  - Low wick

---

## Step 2: Drop to 1-Minute Chart

---

## Step 3: Wait for Breakout + FVG
- Price must break:
  - Above range high OR below range low
- A **Fair Value Gap (FVG)** must form during the breakout

---

## Step 4: Wait for Retest
- Price returns to the FVG zone
- Look for **rejection** (confirmation of continuation)

---

## Step 5: Entry
- Enter on rejection from the FVG

---

## Step 6: Risk Management
- Stop Loss:
  - Just beyond the FVG

- Take Profit:
  - Target **15-minute liquidity**
  - (Previous highs/lows on 15m timeframe)

---

## Key Idea
- This is a **confirmation-based entry**
- More conservative than Strategy 1

---

# Execution Rules for Claude

Claude should:

1. Identify correct time windows (9:30 AM EST)
2. Correctly mark ranges (5m candles)
3. Detect valid FVG patterns (strict definition only)
4. Confirm breakout conditions before entries
5. Execute entries ONLY when all rules align
6. Apply proper stop loss and take profit levels
7. Avoid overtrading or invalid setups

---

# What NOT to Do

- Do NOT trade before 9:30 AM EST
- Do NOT trade without a valid FVG
- Do NOT enter without breakout confirmation
- Do NOT ignore risk management rules
- Do NOT take multiple trades per strategy per session
- Do NOT trade random price action outside defined setups

---

# Summary

Strategy 1:
- Fast, aggressive breakout entry
- Entry immediately after FVG

Strategy 2:
- Slower, confirmation-based
- Breakout → FVG → Retest → Entry

Both strategies rely on:
- Opening range
- Fair Value Gaps
- Clear directional intent
- Strict risk management

---