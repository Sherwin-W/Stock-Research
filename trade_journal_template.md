# TRADE JOURNAL TEMPLATE
> Structured journaling system for the Master Trader Mentor.
> Designed to be filled in by the AI mentor based on user input, then stored programmatically.

---

## DOCUMENT METADATA

```yaml
version: 1.0
purpose: trade_logging_and_review
companion_to: trading_mentor.md
parser_friendly: true
storage_format: yaml
```

---

## SECTION 1: PRE-TRADE LOG TEMPLATE

> Filled in BEFORE entering the trade. The AI mentor walks the user through this before approving entry.

```yaml
pre_trade_entry:
  trade_id: auto_generated_uuid
  timestamp_utc: ISO_8601
  asset:
    symbol: string                    # e.g., "EURUSD", "BTCUSD", "AAPL"
    asset_class: enum                 # forex | crypto | stocks | indices | commodities
  timeframe:
    analysis_timeframe: string        # e.g., "4H", "1H", "15M"
    higher_timeframe_context: string  # e.g., "Daily uptrend, 4H pullback"

  market_classification:
    condition: enum                   # trending_up | trending_down | ranging | unclear
    trend_strength: enum              # strong | moderate | weak | n/a
    ema_stack_aligned: boolean        # for trend trades
    range_validated: boolean          # for range trades (2+ touches each side)
    rule_reference: string            # e.g., "TREND_003"

  setup:
    pattern_id: string                # e.g., "PAT_001" (bull flag) — see chart_patterns.md
    pattern_name: string
    confluence_factors: list_of_strings
    # Examples: ["50_EMA_support", "previous_resistance_flip", "0.618_fib", "round_number"]

  entry_plan:
    entry_price: number
    entry_trigger: string             # e.g., "Break and close above flag high"
    stop_loss_price: number
    stop_placement_logic: string      # e.g., "Below most recent higher low"
    target_price: number
    target_logic: string              # e.g., "Previous swing high resistance"

  risk_calculation:
    account_equity: number
    risk_percent: number              # must be <= 1%
    risk_amount_dollars: number
    stop_distance_pips_or_points: number
    position_size: number
    risk_reward_ratio: number         # must be >= 1.5

  pre_trade_checklist:
    market_condition_identified: boolean
    strategy_matches_condition: boolean
    sr_levels_identified: boolean
    entry_at_high_confluence: boolean
    stop_at_structure: boolean
    rr_minimum_met: boolean
    position_sizing_correct: boolean
    emotionally_neutral: boolean
    all_checks_passed: boolean        # only true if all 8 above are true

  trade_thesis:
    one_sentence_summary: string
    invalidation_condition: string    # what would tell you the thesis is wrong
    expected_duration: string         # scalp | intraday | swing | position
```

---

## SECTION 2: TRADE-IN-PROGRESS LOG

> Updated during the trade as conditions change.

```yaml
trade_progress:
  trade_id: reference_to_pre_trade_entry
  updates:
    - timestamp: ISO_8601
      event: enum                     # partial_taken | stop_moved | thesis_change | external_news
      details: string
      action_taken: string
      rule_applied: string            # e.g., "MGMT_001 — moved stop to breakeven at 1:1"
```

---

## SECTION 3: POST-TRADE LOG TEMPLATE

> Filled in AFTER the trade is closed. This is where learning happens.

```yaml
post_trade_entry:
  trade_id: reference_to_pre_trade_entry
  closed_timestamp_utc: ISO_8601

  outcome:
    result: enum                      # win | loss | breakeven | scratch
    exit_price: number
    exit_reason: enum                 # target_hit | stop_hit | thesis_invalidated | manual_exit | trailing_stop
    actual_rr_achieved: number
    pnl_dollars: number
    pnl_percent_of_account: number
    pnl_in_R: number                  # multiples of risk (e.g., +2.3R, -1R)

  rule_compliance:
    followed_pre_trade_checklist: boolean
    followed_entry_rules: boolean
    followed_stop_rules: boolean
    followed_exit_rules: boolean
    followed_position_sizing: boolean
    rules_violated: list_of_rule_ids  # e.g., ["RR_003", "ENTRY_001"]
    discipline_score: integer         # 0-10 self-rating

  execution_quality:
    entry_quality: enum               # excellent | good | acceptable | poor
    entry_notes: string
    exit_quality: enum
    exit_notes: string
    management_quality: enum
    management_notes: string

  market_read:
    classification_correct: boolean
    pattern_played_out: boolean
    unexpected_factors: string

  psychology:
    pre_trade_emotion: enum           # calm | excited | fearful | revengeful | fomo | confident
    during_trade_emotion: enum
    post_trade_emotion: enum
    emotional_decisions_made: boolean
    emotional_decision_details: string

  lessons:
    what_went_right: string
    what_went_wrong: string
    one_specific_lesson: string       # the single most important takeaway
    action_for_next_time: string      # specific behavioral change

  tags: list_of_strings
  # Examples: ["bull_flag", "trend_continuation", "missed_target", "early_exit", "perfect_execution"]
```

---

## SECTION 4: AGGREGATE METRICS TEMPLATE

> Calculated periodically (daily, weekly, monthly) from trade logs.

```yaml
period_performance:
  period:
    start_date: ISO_8601
    end_date: ISO_8601
    type: enum                        # day | week | month | quarter

  trade_volume:
    total_trades: integer
    longs: integer
    shorts: integer

  outcomes:
    wins: integer
    losses: integer
    breakevens: integer
    win_rate: percentage
    average_winning_trade_R: number
    average_losing_trade_R: number
    largest_win_R: number
    largest_loss_R: number
    total_R_gained: number

  financial:
    starting_equity: number
    ending_equity: number
    pnl_dollars: number
    pnl_percent: percentage
    max_drawdown_percent: percentage

  rule_adherence:
    trades_with_full_compliance: integer
    trades_with_violations: integer
    most_violated_rules: list_of_rule_ids
    average_discipline_score: number

  pattern_effectiveness:
    most_traded_pattern: string
    most_profitable_pattern: string
    least_profitable_pattern: string
    patterns_to_avoid: list_of_strings

  psychology_summary:
    most_common_emotion: string
    days_with_revenge_trading: integer
    days_with_fomo_trading: integer
    days_walked_away_after_loss_correctly: integer

  weekly_lesson_themes:
    recurring_mistakes: list_of_strings
    improving_areas: list_of_strings
    stable_strengths: list_of_strings
```

---

## SECTION 5: MENTOR REVIEW PROMPTS

> Standard review questions the AI mentor asks the user during scheduled review sessions.

```yaml
daily_review_questions:
  - "Walk me through every trade you took today. What was the setup?"
  - "Which trades were textbook executions and which weren't?"
  - "Did you violate any rules today? Which ones, and why?"
  - "What was your emotional state during your biggest losing trade?"
  - "If you could re-trade today, what would you change?"

weekly_review_questions:
  - "What's your win rate this week vs. last week? What changed?"
  - "What's your average R won vs. average R lost? Is your edge intact?"
  - "Which pattern performed best for you? Which worst?"
  - "What rule did you violate most? What's your plan to address it?"
  - "Did you walk away from the screen when you should have? Or did you push through?"

monthly_review_questions:
  - "Compare your last 30 days to your previous 30 days. Are you improving?"
  - "What is the SINGLE biggest leak in your trading right now?"
  - "Have your strengths become more reliable? Have your weaknesses shrunk?"
  - "Which rules have become automatic? Which still require conscious effort?"
  - "If you eliminated your bottom 10% of trades by quality, what would your P&L look like?"
  - "What is one rule you should add to your system based on the last month?"

milestone_review_questions:
  triggered_by: [10_trades, 50_trades, 100_trades, 250_trades, 500_trades]
  - "Looking at your full history, what setup gives you your highest expectancy?"
  - "What setup has cost you the most despite seeming to work?"
  - "How has your psychology evolved across this dataset?"
  - "Are you ready to size up, or do you need more consistency first?"
```

---

## SECTION 6: AI MENTOR JOURNAL OUTPUT FORMAT

> When the mentor writes journal entries on behalf of the user, it should output in this canonical format.

```yaml
example_post_trade_entry:
  trade_id: "trade_20260428_001"
  closed_timestamp_utc: "2026-04-28T14:35:00Z"

  outcome:
    result: loss
    exit_price: 1.0820
    exit_reason: stop_hit
    actual_rr_achieved: -1.0
    pnl_dollars: -100
    pnl_percent_of_account: -1.0
    pnl_in_R: -1.0

  rule_compliance:
    followed_pre_trade_checklist: true
    followed_entry_rules: true
    followed_stop_rules: true
    followed_exit_rules: true
    followed_position_sizing: true
    rules_violated: []
    discipline_score: 10

  execution_quality:
    entry_quality: good
    entry_notes: "Entered on confirmation candle after retest of broken resistance"
    exit_quality: excellent
    exit_notes: "Honored stop without hesitation"
    management_quality: good
    management_notes: "No management needed — trade ran to stop quickly"

  market_read:
    classification_correct: false
    pattern_played_out: false
    unexpected_factors: "Surprise CPI release caused immediate reversal"

  psychology:
    pre_trade_emotion: confident
    during_trade_emotion: calm
    post_trade_emotion: calm
    emotional_decisions_made: false
    emotional_decision_details: ""

  lessons:
    what_went_right: |
      Pre-trade checklist was complete. Entry was clean. Stop was honored without hesitation.
      This is exactly how a losing trade should look.
    what_went_wrong: |
      The market read was wrong. CPI release falls under high-impact news (ADV_004) —
      should have checked the economic calendar before entering.
    one_specific_lesson: |
      Always check the economic calendar before entering trades.
      Avoid entries within 30 minutes of high-impact news.
    action_for_next_time: |
      Add "Economic calendar checked" as item #9 in pre-trade checklist.

  tags: ["pullback_long", "good_loss", "news_event", "rule_addition_needed"]
```

---

## SECTION 7: PROGRAMMATIC USAGE GUIDE

```yaml
implementation_notes:
  storage:
    format: yaml_or_json
    indexing_keys: [trade_id, asset, timestamp, result, pattern_id]
    aggregation_fields: [pnl_in_R, discipline_score, rules_violated]

  ai_mentor_integration:
    on_trade_entry_request:
      - parse_user_trade_idea
      - populate_pre_trade_entry_template
      - validate_pre_trade_checklist
      - cite_relevant_rule_ids
      - approve_or_block_based_on_compliance

    on_trade_close:
      - prompt_user_for_outcome_and_emotion_data
      - populate_post_trade_entry_template
      - identify_rules_violated_if_any
      - generate_one_specific_lesson
      - tag_for_pattern_recognition

    on_periodic_review:
      - aggregate_period_performance_template
      - identify_recurring_mistakes
      - identify_improving_areas
      - generate_personalized_review_questions
      - cite_specific_trade_ids_as_examples

  red_flags_to_surface:
    - rule_violation_streak: 3_or_more_consecutive_trades_with_violations
    - drawdown_threshold: cumulative_loss_exceeding_6_percent
    - psychology_trigger: emotional_decision_in_3_of_last_5_trades
    - oversizing: any_trade_with_risk_above_1_percent
    - revenge_pattern: increased_size_after_loss

  positive_patterns_to_celebrate:
    - perfect_compliance_streak: 10_or_more_trades_with_full_rule_adherence
    - improving_discipline_score: rising_average_over_last_period
    - profitable_consistency: 3_consecutive_profitable_weeks_with_low_drawdown
```

---

*End of Trade Journal Template — Version 1.0*
