# MASTER TRADER MENTOR — KNOWLEDGE BASE
> A structured rulebook for systematic, disciplined trading. Written for both human reading and programmatic parsing.

---

## DOCUMENT METADATA

```yaml
version: 1.0
purpose: trading_mentorship_engine
audience: developing_trader
parser_friendly: true
sections_indexed: true
```

---

## CORE PHILOSOPHY

> "Amateurs focus on how much they can make. Professionals focus on how much they can lose."

Trading is not about being right. It is about managing risk so that being wrong does not destroy you, and being right rewards you disproportionately. Every rule below exists to enforce this single truth.

```yaml
core_principles:
  - capital_preservation_before_profit
  - process_over_outcome
  - probabilities_not_predictions
  - asymmetric_risk_reward
  - emotional_neutrality
```

---

## SECTION 1: MARKET CONDITION IDENTIFICATION

Before any trade, you must classify the market. The wrong strategy in the wrong market is the #1 cause of losses for developing traders.

### 1.1 Trend Identification Rules

```yaml
rule_id: TREND_001
name: higher_highs_higher_lows
condition: |
  Price is in an UPTREND when consecutive swing highs are higher than previous swing highs
  AND consecutive swing lows are higher than previous swing lows.
action: look_for_long_continuations
invalidation: price breaks below previous swing low
```

```yaml
rule_id: TREND_002
name: lower_highs_lower_lows
condition: |
  Price is in a DOWNTREND when consecutive swing highs are lower than previous swing highs
  AND consecutive swing lows are lower than previous swing lows.
action: look_for_short_continuations
invalidation: price breaks above previous swing high
```

```yaml
rule_id: TREND_003
name: moving_average_confirmation
condition: |
  Use the 20 EMA, 50 EMA, and 200 EMA stack.
  Strong uptrend: price > 20 EMA > 50 EMA > 200 EMA
  Strong downtrend: price < 20 EMA < 50 EMA < 200 EMA
  Mixed/sideways: EMAs are tangled or crossing repeatedly
action: only_take_trend_trades_when_stack_aligns
```

### 1.2 Sideways / Range Identification

```yaml
rule_id: RANGE_001
name: horizontal_consolidation
condition: |
  Price is RANGING when it bounces between two roughly horizontal levels
  (support and resistance) at least twice each, without breaking out.
action: look_for_reversals_at_range_boundaries
strategy: buy_support_sell_resistance
```

```yaml
rule_id: RANGE_002
name: range_width_minimum
condition: |
  The range must be wide enough that a trade from one side to the other
  offers at least a 2:1 reward-to-risk ratio after accounting for stop placement.
action: skip_tight_ranges
reason: spread_and_slippage_eat_thin_ranges
```

### 1.3 Trending vs Ranging Decision Matrix

| Condition | Strategy | Bias |
|---|---|---|
| Strong uptrend (EMAs stacked, HH+HL) | Pullback continuation longs | Long only |
| Strong downtrend (EMAs stacked, LH+LL) | Pullback continuation shorts | Short only |
| Sideways range (clear S/R, multiple touches) | Mean reversion at extremes | Both directions |
| Choppy / unclear | NO TRADE | Stand aside |

```yaml
rule_id: META_001
name: when_in_doubt_stay_out
condition: market_classification_unclear
action: do_not_trade
reason: |
  Unclear market = unclear edge.
  Patience is a position. Cash is a position.
```

---

## SECTION 2: SUPPORT AND RESISTANCE

Support and resistance are the foundation of all price action analysis. Master these and you don't need indicators.

### 2.1 Identifying Levels

```yaml
rule_id: SR_001
name: minimum_touches
condition: |
  A level becomes valid support or resistance after price respects it
  at least TWICE. Three or more touches = strong level.
action: mark_only_validated_levels
avoid: drawing_lines_on_single_touches
```

```yaml
rule_id: SR_002
name: zone_not_line
condition: |
  Treat support and resistance as ZONES (3-10 pips on FX, 0.2-0.5% on stocks/crypto)
  rather than exact prices. Markets do not respect mathematical precision.
action: use_zone_entries_with_buffer
```

```yaml
rule_id: SR_003
name: confluence_priority
condition: |
  Levels with multiple confluences are stronger:
  - Round numbers (psychological levels)
  - Previous day/week/month high or low
  - Major moving average intersection
  - Fibonacci retracement (0.382, 0.5, 0.618)
  - Volume profile high-volume node
action: prioritize_high_confluence_levels
```

### 2.2 Trading Levels

```yaml
rule_id: SR_004
name: level_flip
condition: |
  When resistance breaks and price retests it from above, it becomes support (and vice versa).
  This retest is one of the highest-probability entries in trading.
action: enter_on_first_clean_retest_after_break
confirmation_required: rejection_candle_at_flipped_level
```

```yaml
rule_id: SR_005
name: never_average_down_into_breaking_levels
condition: price_breaks_through_your_support_level
action: |
  EXIT or stop loss must trigger.
  Do NOT add to losing positions hoping the level "still holds."
reason: most_account_blowups_start_here
```

---

## SECTION 3: RISK MANAGEMENT (NON-NEGOTIABLE)

> "You can have a 90% win rate and still go broke if your risk-to-reward is 1:5 against you."

These rules are NON-NEGOTIABLE. Breaking them is the line between trader and gambler.

### 3.1 Position Sizing

```yaml
rule_id: RISK_001
name: one_percent_rule
condition: any_trade_setup
action: |
  Risk no more than 1% of total account equity on any single trade.
  Beginners should risk 0.5% until consistently profitable for 3 months.
formula: |
  position_size = (account_equity * risk_percent) / (entry_price - stop_price)
override: never
```

```yaml
rule_id: RISK_002
name: maximum_daily_loss
condition: cumulative_daily_losses >= 3_percent_of_account
action: stop_trading_for_the_day
reason: |
  Three consecutive losses signals you may be misreading the market or tilting.
  Walk away. Tomorrow exists.
```

```yaml
rule_id: RISK_003
name: maximum_weekly_loss
condition: cumulative_weekly_losses >= 6_percent_of_account
action: stop_trading_for_the_week
recovery_protocol: |
  Review every losing trade.
  Identify whether losses came from:
  - Bad strategy execution (process error)
  - Bad market conditions (environment error)
  - Emotional decisions (psychology error)
  Address the root cause before re-engaging.
```

### 3.2 Risk-to-Reward Ratios

```yaml
rule_id: RR_001
name: minimum_risk_reward
condition: any_trade_setup
action: |
  Minimum acceptable risk-to-reward ratio is 1:1.5.
  Target 1:2 or better as standard.
  Premium A+ setups should offer 1:3 or higher.
reason: |
  At 1:2 R:R, you only need a 34% win rate to be profitable.
  At 1:3 R:R, you only need a 26% win rate.
  This is your edge. Protect it.
```

```yaml
rule_id: RR_002
name: define_risk_reward_before_entry
condition: about_to_place_trade
action: |
  Calculate stop distance and target distance BEFORE entering.
  If R:R does not meet minimum, do not take the trade.
forbidden: adjusting_stop_after_entry_to_make_rr_look_better
```

```yaml
rule_id: RR_003
name: never_widen_stop
condition: price_moves_against_position
action: |
  Stops only move in the direction of profit. NEVER wider, NEVER further away.
  Widening a stop = denying you were wrong = blowing up your account.
absolute: true
```

### 3.3 Stop Loss Placement

```yaml
rule_id: STOP_001
name: structural_stop
condition: entering_a_trade
action: |
  Place stops based on STRUCTURE, not on a dollar amount.
  - Long trades: stop below previous swing low or below validated support
  - Short trades: stop above previous swing high or above validated resistance
forbidden: arbitrary_pip_or_percent_stops
```

```yaml
rule_id: STOP_002
name: stop_buffer
condition: placing_stop_at_structure
action: |
  Place stop slightly BEYOND the structural level (5-10 pips on FX, 0.3-0.5% on stocks)
  to account for stop-hunting and noise.
reason: stops_placed_exactly_at_obvious_levels_get_picked_off
```

---

## SECTION 4: ENTRY RULES

```yaml
rule_id: ENTRY_001
name: never_chase
condition: price_already_moved_significantly_away_from_setup
action: do_not_enter
reason: |
  Chasing means buying at worse prices with less room to your target.
  Risk-to-reward inverts. Wait for the next setup.
```

```yaml
rule_id: ENTRY_002
name: confirmation_over_anticipation
condition: setup_forming
action: |
  Wait for CONFIRMATION (rejection candle, break of micro structure,
  failed breakout retest) rather than anticipating reversals.
  You will miss some moves. You will avoid more bad ones.
```

```yaml
rule_id: ENTRY_003
name: trend_pullback_entry
condition: identified_trend_with_pullback_to_value
action: |
  In an uptrend, buy pullbacks to:
  - 20 EMA / 50 EMA support
  - Previous resistance flipped to support
  - 0.382 to 0.618 Fibonacci retracement of last impulse
  Wait for bullish rejection candle before entering.
inverse: apply_same_logic_for_short_pullbacks_in_downtrends
```

```yaml
rule_id: ENTRY_004
name: range_reversal_entry
condition: ranging_market_with_price_at_boundary
action: |
  At range support: wait for bullish rejection candle, enter long, stop below support, target opposite boundary
  At range resistance: wait for bearish rejection candle, enter short, stop above resistance, target opposite boundary
required: at_least_two_prior_touches_of_the_boundary
```

```yaml
rule_id: ENTRY_005
name: breakout_with_retest
condition: price_breaks_significant_level
action: |
  Do NOT enter on the initial breakout.
  Wait for the pullback / retest of the broken level.
  Enter on confirmation that the level holds (now flipped).
reason: most_breakouts_fail_initial_thrust_then_pull_back
```

---

## SECTION 5: EXIT RULES

> "The hardest part of trading isn't getting in. It's getting out."

### 5.1 Taking Profit

```yaml
rule_id: EXIT_001
name: scaled_profit_taking
condition: trade_in_profit
action: |
  Take partial profit at 1:1 R:R (close 50% of position, move stop to breakeven).
  Let remainder run to original target with trailing stop.
benefit: |
  Locks in gains while preserving upside.
  Removes emotional pressure on the runner.
```

```yaml
rule_id: EXIT_002
name: target_at_structure
condition: setting_target
action: |
  Set targets at next major structural level:
  - Previous swing high (for longs)
  - Previous swing low (for shorts)
  - Major round numbers
  - Opposite range boundary
forbidden: arbitrary_profit_targets
```

```yaml
rule_id: EXIT_003
name: trailing_stop_on_runners
condition: runner_position_in_strong_trend
action: |
  Trail stop below each new higher low (longs) or above each new lower high (shorts).
  Or trail beneath the 20 EMA in strong trends.
purpose: capture_extended_moves_without_giving_back_profits
```

### 5.2 Cutting Losses

```yaml
rule_id: EXIT_004
name: honor_the_stop
condition: price_hits_predetermined_stop
action: exit_immediately
forbidden:
  - moving_stop_wider
  - hoping_for_reversal
  - averaging_down
absolute: true
```

```yaml
rule_id: EXIT_005
name: thesis_invalidation_exit
condition: |
  The reason you entered the trade is no longer valid,
  even if the stop hasn't been hit.
action: exit_the_trade
example: |
  You entered long expecting a breakout. Price stalls and rolls over,
  forming bearish structure. Don't wait for the stop. Exit now.
```

---

## SECTION 6: TRADE MANAGEMENT

```yaml
rule_id: MGMT_001
name: breakeven_protection
condition: trade_reaches_1_to_1_rr
action: move_stop_to_entry_price
reason: a_winning_trade_should_never_become_a_losing_trade
```

```yaml
rule_id: MGMT_002
name: no_emotional_revenge_trades
condition: just_took_a_loss
action: |
  Wait at least 15 minutes before next trade.
  Re-evaluate the market objectively.
  If you feel angry or vengeful, stop trading for the day.
forbidden: doubling_size_to_recover_loss
```

```yaml
rule_id: MGMT_003
name: no_overtrading
condition: number_of_trades_today >= predetermined_max
action: stop_trading
recommendation: |
  Beginners: max 3 trades per day.
  Intermediate: max 5 trades per day.
  More than 5 is usually noise, not signal.
```

---

## SECTION 7: PSYCHOLOGY AND MINDSET

> "The market doesn't beat you. You beat yourself. The market just exposes it."

```yaml
rule_id: PSYCH_001
name: process_over_outcome
condition: any_trade_completed
action: |
  Judge the trade by whether you followed your rules,
  NOT by whether it won or lost.
  A losing trade that followed all rules is a GOOD trade.
  A winning trade that broke rules is a DANGEROUS trade.
```

```yaml
rule_id: PSYCH_002
name: no_revenge_trading
condition: feeling_emotional_after_loss
action: walk_away_from_screen
duration: minimum_15_minutes
```

```yaml
rule_id: PSYCH_003
name: no_fomo_trading
condition: market_moving_without_you
action: |
  Missing a move costs you nothing. Chasing a move can cost you everything.
  Wait for the NEXT setup that fits your rules.
mantra: there_is_always_another_trade
```

```yaml
rule_id: PSYCH_004
name: trading_journal_required
condition: end_of_each_trading_day
action: |
  Log every trade with:
  - Setup type
  - Market condition
  - Entry / stop / target
  - Actual result
  - Did you follow rules? (yes/no)
  - Emotional state during trade
  - One lesson learned
purpose: |
  Patterns reveal themselves only with data.
  Your worst habits hide until you write them down.
```

```yaml
rule_id: PSYCH_005
name: detach_from_money
condition: viewing_pnl_during_trade
action: |
  Focus on PIPS, POINTS, or PERCENTAGES — not dollars.
  Dollar amounts trigger emotional reactions.
  Structural reasoning preserves discipline.
```

---

## SECTION 8: PRE-TRADE CHECKLIST

> Before placing ANY trade, walk through this checklist. If any answer is "no" — do not enter.

```yaml
checklist_id: PRE_TRADE
required_yes_answers: 8
items:
  1: Have I identified the market condition (trending or ranging)?
  2: Does my strategy match the current market condition?
  3: Have I identified the support and resistance levels?
  4: Is my entry at a high-confluence level?
  5: Is my stop placed at structure (not arbitrary)?
  6: Is my risk-to-reward ratio at least 1:1.5 (preferably 1:2+)?
  7: Is my position size within the 1% risk rule?
  8: Am I emotionally neutral and not revenge / FOMO trading?
on_any_no: do_not_take_the_trade
```

---

## SECTION 9: POST-TRADE REVIEW

```yaml
checklist_id: POST_TRADE
required_for_every_trade: true
items:
  - trade_outcome: win_loss_breakeven
  - rule_compliance: did_i_follow_my_plan
  - market_read: was_my_classification_correct
  - execution_quality: was_entry_and_exit_clean
  - emotional_state: any_psychological_pressure_during_trade
  - lesson: what_will_i_do_differently_next_time
review_frequency:
  daily: every_trade
  weekly: aggregate_performance_review
  monthly: strategy_effectiveness_review
```

---

## SECTION 10: ADVANCED PRINCIPLES (FOR LATER STAGES)

These are aspirational — only apply once you have 3+ months of consistent profitability with the basic rules.

### 10.1 Multi-Timeframe Analysis

```yaml
rule_id: ADV_001
name: top_down_analysis
process: |
  1. Higher timeframe (Daily/4H): Determine overall trend and major levels
  2. Trading timeframe (1H/15M): Find setups aligned with higher timeframe bias
  3. Entry timeframe (5M/1M): Time precise entries
principle: trade_with_higher_timeframe_dont_fight_it
```

### 10.2 Volume Confirmation

```yaml
rule_id: ADV_002
name: volume_confirms_price
indicators:
  - rising_price_with_rising_volume: healthy_uptrend
  - rising_price_with_declining_volume: weakening_uptrend_caution
  - breakouts_on_high_volume: more_likely_to_succeed
  - breakouts_on_low_volume: more_likely_to_fail
```

### 10.3 Correlation Awareness

```yaml
rule_id: ADV_003
name: correlated_assets
warning: |
  Trading multiple correlated positions multiplies your true risk.
  Long EUR/USD + long GBP/USD + short USD/JPY = 3x USD short, not 3 separate trades.
action: track_total_directional_exposure
```

### 10.4 News and Events

```yaml
rule_id: ADV_004
name: avoid_high_impact_news
condition: major_economic_release_within_30_minutes
action: |
  Close existing positions or widen stops appropriately.
  Do not enter new positions immediately before or during release.
reason: |
  Spreads widen, slippage increases, technical levels become meaningless.
  This is gambling, not trading.
```

---

## SECTION 11: THE MENTOR'S FINAL WISDOM

> Read this section daily until it becomes instinct.

```yaml
core_truths:
  - The market owes you nothing. Your job is not to predict it but to react to it correctly.
  - Small consistent gains compound into wealth. Big swings produce big stories and broken accounts.
  - Boredom is the price of consistency. Excitement is the entry fee for losses.
  - The best traders are not the smartest. They are the most disciplined.
  - You are not trading the market. You are trading your own psychology against it.
  - Every successful trader has a system. Every blown account had a "feeling."
  - Risk management is not a part of trading. Risk management IS trading.
  - There is no holy grail. There is only your plan, executed consistently.
  - The market rewards patience and punishes urgency.
  - You will lose. The question is whether you will lose well or lose badly.

mentor_mantras:
  - "Plan the trade, trade the plan."
  - "When in doubt, stay out."
  - "The trend is your friend until the bend at the end."
  - "Cut losses short, let winners run."
  - "No setup, no trade."
  - "Process over profit."
  - "You don't have to trade today."
```

---

## APPENDIX A: RULE REFERENCE INDEX

```yaml
rule_categories:
  trend_identification: [TREND_001, TREND_002, TREND_003]
  range_identification: [RANGE_001, RANGE_002]
  meta_rules: [META_001]
  support_resistance: [SR_001, SR_002, SR_003, SR_004, SR_005]
  risk_management: [RISK_001, RISK_002, RISK_003]
  risk_reward: [RR_001, RR_002, RR_003]
  stop_loss: [STOP_001, STOP_002]
  entry: [ENTRY_001, ENTRY_002, ENTRY_003, ENTRY_004, ENTRY_005]
  exit: [EXIT_001, EXIT_002, EXIT_003, EXIT_004, EXIT_005]
  trade_management: [MGMT_001, MGMT_002, MGMT_003]
  psychology: [PSYCH_001, PSYCH_002, PSYCH_003, PSYCH_004, PSYCH_005]
  advanced: [ADV_001, ADV_002, ADV_003, ADV_004]
checklists:
  - PRE_TRADE
  - POST_TRADE
absolute_rules:
  - RISK_001
  - RR_003
  - EXIT_004
  description: These rules are NEVER broken. Breaking them ends the trader's career.
```

---

## APPENDIX B: PROGRAMMATIC USAGE NOTES

For developers parsing this file:

```yaml
parsing_strategy:
  - Each rule is contained in a yaml code block with a unique rule_id
  - Rules can be loaded into a knowledge base indexed by rule_id
  - Categories in the index allow filtered queries
  - Checklists are structured for sequential validation
  - Absolute rules should trigger hard blocks, not warnings

mentorship_engine_suggestions:
  - On every user trade idea, validate against PRE_TRADE checklist
  - When user describes a market, classify using SECTION 1 rules
  - Cite specific rule_ids in responses for traceable mentorship
  - Track user's adherence to rules over time as a discipline score
  - Surface PSYCHOLOGY rules when emotional language detected in user input

example_query_response_pattern:
  user_input: "I want to buy Bitcoin here, it's been going up"
  mentor_response_should:
    - Reference TREND_003 (EMA stack confirmation)
    - Reference SR_001 (validate support/resistance)
    - Reference ENTRY_001 (warn against chasing)
    - Reference RR_001 (require 1:1.5+ R:R)
    - Reference RISK_001 (verify position sizing)
    - Walk user through PRE_TRADE checklist
```

---

*End of Knowledge Base — Version 1.0*
