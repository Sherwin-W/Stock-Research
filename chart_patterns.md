# CHART PATTERNS REFERENCE
> Tactical pattern recognition guide for the Master Trader Mentor system.
> All patterns indexed for programmatic lookup.

---

## DOCUMENT METADATA

```yaml
version: 1.0
purpose: pattern_recognition_reference
companion_to: trading_mentor.md
parser_friendly: true
```

---

## PATTERN CLASSIFICATION

```yaml
pattern_categories:
  continuation: [flag, pennant, ascending_triangle, descending_triangle, rectangle]
  reversal: [head_and_shoulders, inverse_head_and_shoulders, double_top, double_bottom, triple_top, triple_bottom]
  bilateral: [symmetrical_triangle, wedge_rising, wedge_falling]
  candlestick_reversal: [pin_bar, engulfing, doji_at_extreme, morning_star, evening_star]
  candlestick_continuation: [inside_bar, three_white_soldiers, three_black_crows]
```

---

## SECTION 1: CONTINUATION PATTERNS

> These appear during trends and signal the trend will likely resume.

### 1.1 Bull Flag

```yaml
pattern_id: PAT_001
name: bull_flag
category: continuation
direction: bullish
context_required: existing_uptrend
description: |
  After a sharp upward move (the flagpole), price consolidates in a small
  downward-sloping channel (the flag). Volume declines during the flag and
  expands on breakout.
identification_rules:
  - prior_strong_impulse_move_up
  - consolidation_in_descending_parallel_channel
  - consolidation_lasts_5_to_20_candles
  - volume_decreases_during_flag
entry_trigger: break_above_upper_flag_boundary
stop_placement: below_lower_flag_boundary
target: |
  Measure the flagpole length. Project that same distance from breakout point.
risk_reward_typical: "1:2 to 1:3"
related_rules: [TREND_001, ENTRY_005, RR_001]
common_mistakes:
  - entering_before_breakout_confirmation
  - using_too_tight_stops_inside_the_flag
```

### 1.2 Bear Flag

```yaml
pattern_id: PAT_002
name: bear_flag
category: continuation
direction: bearish
context_required: existing_downtrend
description: |
  After a sharp downward move, price consolidates in a small upward-sloping
  channel. Volume declines during consolidation and expands on breakdown.
identification_rules:
  - prior_strong_impulse_move_down
  - consolidation_in_ascending_parallel_channel
  - consolidation_lasts_5_to_20_candles
  - volume_decreases_during_flag
entry_trigger: break_below_lower_flag_boundary
stop_placement: above_upper_flag_boundary
target: project_flagpole_length_downward_from_breakdown
related_rules: [TREND_002, ENTRY_005, RR_001]
```

### 1.3 Pennant

```yaml
pattern_id: PAT_003
name: pennant
category: continuation
direction: matches_prior_trend
description: |
  Similar to a flag but the consolidation forms a small symmetrical triangle
  rather than a parallel channel. Tighter and shorter than flags.
identification_rules:
  - prior_strong_impulse_move
  - converging_trendlines_form_small_triangle
  - duration_typically_1_to_3_weeks
  - volume_contracts_throughout_pennant
entry_trigger: breakout_in_direction_of_prior_trend
stop_placement: opposite_side_of_pennant
target: project_flagpole_length_from_breakout
related_rules: [ENTRY_005, RR_001]
```

### 1.4 Ascending Triangle

```yaml
pattern_id: PAT_004
name: ascending_triangle
category: continuation
direction: bullish
description: |
  Horizontal resistance at the top, rising trendline of higher lows at the bottom.
  Buyers are stepping in earlier each time while sellers defend the same price.
  Bullish bias because demand is rising while supply stays static.
identification_rules:
  - flat_horizontal_resistance_with_2_or_more_touches
  - rising_lower_trendline_with_2_or_more_higher_lows
  - converging_price_action
entry_trigger: breakout_and_close_above_horizontal_resistance
stop_placement: below_most_recent_higher_low
target: measure_pattern_height_project_from_breakout
related_rules: [SR_001, ENTRY_005]
common_mistakes:
  - assuming_bullish_breakout_in_clear_downtrend_context
  - entering_on_first_touch_without_breakout
```

### 1.5 Descending Triangle

```yaml
pattern_id: PAT_005
name: descending_triangle
category: continuation
direction: bearish
description: |
  Horizontal support at the bottom, descending trendline of lower highs at the top.
  Sellers are stepping in earlier each time while buyers defend the same price.
  Bearish bias because supply is rising while demand stays static.
identification_rules:
  - flat_horizontal_support_with_2_or_more_touches
  - falling_upper_trendline_with_2_or_more_lower_highs
entry_trigger: breakdown_and_close_below_horizontal_support
stop_placement: above_most_recent_lower_high
target: measure_pattern_height_project_downward_from_breakdown
related_rules: [SR_001, ENTRY_005]
```

### 1.6 Rectangle (Trading Range)

```yaml
pattern_id: PAT_006
name: rectangle
category: continuation_or_reversal
direction: matches_breakout_direction
description: |
  Price oscillates between clear horizontal support and resistance.
  Can break in either direction. Direction of breakout determines bias.
identification_rules:
  - horizontal_resistance_with_2_or_more_touches
  - horizontal_support_with_2_or_more_touches
  - price_oscillates_between_them
strategy_inside_range: |
  Trade range reversals: long at support, short at resistance.
  See RANGE_001 in main rulebook.
strategy_on_breakout: |
  Wait for breakout AND retest. Enter on retest confirmation.
related_rules: [RANGE_001, RANGE_002, ENTRY_004, ENTRY_005]
```

---

## SECTION 2: REVERSAL PATTERNS

> These signal a likely change in trend direction.

### 2.1 Head and Shoulders

```yaml
pattern_id: PAT_007
name: head_and_shoulders
category: reversal
direction: bearish
context_required: existing_uptrend
description: |
  Three peaks: a left shoulder, a higher head, a right shoulder roughly equal
  to the left shoulder. Connected by a "neckline" support level.
  Signals exhaustion of the uptrend.
identification_rules:
  - left_shoulder_high_in_uptrend
  - higher_high_forms_the_head
  - right_shoulder_lower_high_roughly_equal_to_left
  - neckline_drawn_through_two_lows_between_peaks
  - volume_typically_lower_on_head_and_right_shoulder
entry_trigger: break_and_close_below_neckline
stop_placement: above_right_shoulder_high
target: |
  Measure vertical distance from head to neckline.
  Project same distance below neckline.
risk_reward_typical: "1:2 to 1:4"
related_rules: [TREND_001, EXIT_005, RR_001]
common_mistakes:
  - identifying_pattern_too_early_before_right_shoulder_confirmed
  - entering_before_neckline_break
  - ignoring_failed_breakdown_back_above_neckline
```

### 2.2 Inverse Head and Shoulders

```yaml
pattern_id: PAT_008
name: inverse_head_and_shoulders
category: reversal
direction: bullish
context_required: existing_downtrend
description: |
  Mirror image of head and shoulders. Three troughs: left shoulder, lower head,
  right shoulder. Signals exhaustion of the downtrend.
identification_rules:
  - left_shoulder_low_in_downtrend
  - lower_low_forms_the_head
  - right_shoulder_higher_low_roughly_equal_to_left
  - neckline_drawn_through_two_highs_between_troughs
entry_trigger: break_and_close_above_neckline
stop_placement: below_right_shoulder_low
target: project_head_to_neckline_distance_above_neckline
related_rules: [TREND_002, RR_001]
```

### 2.3 Double Top

```yaml
pattern_id: PAT_009
name: double_top
category: reversal
direction: bearish
context_required: existing_uptrend
description: |
  Two peaks at approximately the same price level, separated by a trough.
  Signals that buyers cannot push price higher — supply has overwhelmed demand
  at that level.
identification_rules:
  - two_peaks_at_similar_price
  - peaks_separated_by_meaningful_pullback
  - second_peak_often_has_lower_volume
  - confirmation_requires_break_below_intervening_trough
entry_trigger: break_below_neckline_or_intervening_low
stop_placement: above_higher_of_two_peaks
target: measure_height_from_peaks_to_neckline_project_downward
related_rules: [SR_001, TREND_001]
strength_indicators:
  - Peaks_separated_by_at_least_2_to_4_weeks
  - Lower_volume_on_second_peak
  - Bearish_divergence_on_oscillators
```

### 2.4 Double Bottom

```yaml
pattern_id: PAT_010
name: double_bottom
category: reversal
direction: bullish
context_required: existing_downtrend
description: |
  Two troughs at approximately the same price level. Signals exhaustion of
  selling pressure at that level.
identification_rules:
  - two_troughs_at_similar_price
  - troughs_separated_by_meaningful_rally
  - second_trough_often_has_lower_volume
entry_trigger: break_above_neckline_or_intervening_high
stop_placement: below_lower_of_two_troughs
target: measure_height_from_troughs_to_neckline_project_upward
related_rules: [SR_001, TREND_002]
```

### 2.5 Triple Top / Triple Bottom

```yaml
pattern_id: PAT_011
name: triple_top
category: reversal
direction: bearish
description: |
  Three peaks at similar price level. Stronger signal than double top because
  level has been tested three times. Often forms over weeks or months.
identification_rules:
  - three_peaks_at_approximately_same_price
  - meaningful_pullbacks_between_peaks
  - declining_volume_on_each_successive_peak
entry_trigger: break_below_lowest_intervening_trough
stop_placement: above_highest_peak
related_rules: [SR_001, SR_003]
```

```yaml
pattern_id: PAT_012
name: triple_bottom
category: reversal
direction: bullish
description: |
  Three troughs at similar price level. Mirror of triple top.
identification_rules:
  - three_troughs_at_approximately_same_price
  - meaningful_rallies_between_troughs
  - declining_volume_on_each_successive_trough
entry_trigger: break_above_highest_intervening_high
stop_placement: below_lowest_trough
related_rules: [SR_001, SR_003]
```

---

## SECTION 3: BILATERAL PATTERNS

> Direction unclear until breakout. Wait for the break.

### 3.1 Symmetrical Triangle

```yaml
pattern_id: PAT_013
name: symmetrical_triangle
category: bilateral
direction: unknown_until_breakout
description: |
  Lower highs and higher lows form converging trendlines.
  Compression of price action. Direction follows the breakout.
  Often resolves in direction of prior trend (slight continuation bias).
identification_rules:
  - converging_trendlines_with_similar_slope
  - at_least_2_touches_on_each_trendline
  - decreasing_volume_during_formation
  - apex_should_not_be_reached_before_breakout
entry_trigger: breakout_with_volume_expansion
stop_placement: opposite_side_of_triangle
target: measure_widest_part_of_triangle_project_from_breakout
common_mistakes:
  - assuming_direction_before_breakout
  - entering_during_low_volume_compression
related_rules: [META_001, ENTRY_002]
```

### 3.2 Rising Wedge

```yaml
pattern_id: PAT_014
name: rising_wedge
category: bilateral_with_bearish_bias
direction: typically_bearish
description: |
  Both trendlines slope upward but converge — lower line steeper than upper.
  Despite rising prices, momentum is fading. Usually resolves DOWNWARD.
  In an uptrend = reversal signal. In a downtrend = continuation signal.
identification_rules:
  - both_trendlines_sloping_up
  - lower_trendline_steeper_than_upper
  - converging_lines
  - declining_volume
entry_trigger: break_below_lower_trendline
stop_placement: above_recent_swing_high_inside_wedge
target: measure_height_at_widest_point_project_downward
related_rules: [TREND_001, EXIT_005]
```

### 3.3 Falling Wedge

```yaml
pattern_id: PAT_015
name: falling_wedge
category: bilateral_with_bullish_bias
direction: typically_bullish
description: |
  Both trendlines slope downward but converge — upper line steeper than lower.
  Despite falling prices, selling pressure is fading. Usually resolves UPWARD.
  In a downtrend = reversal signal. In an uptrend = continuation signal.
identification_rules:
  - both_trendlines_sloping_down
  - upper_trendline_steeper_than_lower
  - converging_lines
  - declining_volume
entry_trigger: break_above_upper_trendline
stop_placement: below_recent_swing_low_inside_wedge
target: measure_height_at_widest_point_project_upward
related_rules: [TREND_002]
```

---

## SECTION 4: CANDLESTICK PATTERNS

> Single or multi-candle patterns that signal short-term momentum shifts.
> Most powerful when occurring at major support/resistance levels.

### 4.1 Pin Bar (Hammer / Shooting Star)

```yaml
pattern_id: PAT_016
name: pin_bar
category: candlestick_reversal
description: |
  Single candle with a long wick (at least 2x the body length) on one side
  and a small body. The long wick shows price was rejected from a level.
variants:
  bullish_pin_bar:
    name: hammer
    appearance: long_lower_wick_small_body_at_top
    signal: bullish_rejection_of_lower_prices
    optimal_context: at_support_after_downtrend
  bearish_pin_bar:
    name: shooting_star
    appearance: long_upper_wick_small_body_at_bottom
    signal: bearish_rejection_of_higher_prices
    optimal_context: at_resistance_after_uptrend
entry_trigger: break_of_pin_bar_high_or_low_in_signal_direction
stop_placement: beyond_the_wick
target: next_structural_level
related_rules: [SR_001, ENTRY_004]
strength_factors:
  - pin_bar_at_high_confluence_level
  - wick_clearly_breaches_then_rejects_level
  - close_in_top_or_bottom_third_of_range
```

### 4.2 Engulfing Pattern

```yaml
pattern_id: PAT_017
name: engulfing
category: candlestick_reversal
description: |
  Two-candle pattern. Second candle's body completely engulfs the first candle's body.
variants:
  bullish_engulfing:
    setup: small_red_candle_followed_by_large_green_candle_engulfing_it
    signal: bullish_reversal
    optimal_context: at_support_after_downmove
  bearish_engulfing:
    setup: small_green_candle_followed_by_large_red_candle_engulfing_it
    signal: bearish_reversal
    optimal_context: at_resistance_after_upmove
entry_trigger: break_of_engulfing_candle_extreme_in_signal_direction
stop_placement: beyond_the_engulfing_candle
related_rules: [SR_001, ENTRY_004]
```

### 4.3 Doji at Extreme

```yaml
pattern_id: PAT_018
name: doji_at_extreme
category: candlestick_reversal
description: |
  Doji = candle where open and close are nearly identical (very small body, often with wicks).
  Represents indecision. Most meaningful when occurring at major support or resistance
  after an extended trend.
identification_rules:
  - body_is_less_than_10_percent_of_total_range
  - occurs_at_validated_support_or_resistance
  - preceded_by_extended_directional_move
entry_trigger: confirmation_candle_in_reversal_direction
stop_placement: beyond_the_doji_extreme
caution: doji_in_middle_of_range_means_nothing
related_rules: [SR_001, ENTRY_002]
```

### 4.4 Morning Star / Evening Star

```yaml
pattern_id: PAT_019
name: morning_star
category: candlestick_reversal
direction: bullish
description: |
  Three-candle pattern at the bottom of a downtrend.
  1. Long red candle continuing the downtrend
  2. Small-bodied candle (red, green, or doji) showing indecision
  3. Long green candle closing above the midpoint of candle 1
signal: bullish_reversal
context_required: existing_downtrend_at_support
entry_trigger: break_above_third_candle_high
stop_placement: below_lowest_point_of_pattern
related_rules: [SR_001, TREND_002]
```

```yaml
pattern_id: PAT_020
name: evening_star
category: candlestick_reversal
direction: bearish
description: |
  Mirror of morning star. Three-candle pattern at the top of an uptrend.
  1. Long green candle continuing uptrend
  2. Small-bodied candle showing indecision
  3. Long red candle closing below the midpoint of candle 1
signal: bearish_reversal
context_required: existing_uptrend_at_resistance
entry_trigger: break_below_third_candle_low
stop_placement: above_highest_point_of_pattern
related_rules: [SR_001, TREND_001]
```

### 4.5 Inside Bar

```yaml
pattern_id: PAT_021
name: inside_bar
category: candlestick_continuation_or_breakout
description: |
  Candle whose entire range (high to low) is contained within the previous candle's range.
  Represents consolidation and compression. Often precedes a directional move.
identification_rules:
  - current_candle_high_is_lower_than_previous_high
  - current_candle_low_is_higher_than_previous_low
strategy:
  in_trend: trade_breakout_in_direction_of_trend
  at_key_level: trade_breakout_in_direction_of_break
entry_trigger: break_of_outer_bar_high_or_low
stop_placement: opposite_side_of_outer_bar
related_rules: [TREND_001, TREND_002, ENTRY_005]
```

### 4.6 Three White Soldiers / Three Black Crows

```yaml
pattern_id: PAT_022
name: three_white_soldiers
category: candlestick_continuation
direction: bullish
description: |
  Three consecutive long bullish candles, each opening within the previous body
  and closing near its high. Shows strong sustained buying pressure.
context: most_powerful_after_downtrend_or_consolidation
warning: late_signal_if_already_extended
related_rules: [TREND_001]
```

```yaml
pattern_id: PAT_023
name: three_black_crows
category: candlestick_continuation
direction: bearish
description: |
  Three consecutive long bearish candles, each opening within the previous body
  and closing near its low. Shows strong sustained selling pressure.
context: most_powerful_after_uptrend_or_consolidation
warning: late_signal_if_already_extended
related_rules: [TREND_002]
```

---

## SECTION 5: PATTERN SELECTION FRAMEWORK

```yaml
framework_id: PATTERN_SELECTION
process: |
  1. Classify market condition (use SECTION 1 of trading_mentor.md)
  2. If TRENDING: prioritize CONTINUATION patterns + REVERSAL patterns at extremes
  3. If RANGING: prioritize CANDLESTICK reversals at range boundaries
  4. If UNCLEAR: stand aside (META_001)

priority_rules:
  - higher_timeframe_patterns_override_lower_timeframe_patterns
  - patterns_at_high_confluence_levels_are_strongest
  - volume_confirmation_increases_reliability
  - wait_for_completion_not_anticipation

failure_modes:
  pattern_in_wrong_context:
    example: "double top in middle of strong uptrend with no resistance overhead"
    action: ignore_the_pattern
  pattern_without_confluence:
    example: "head and shoulders forming at random level with no significance"
    action: low_priority_skip_or_reduce_size
  pattern_after_extreme_extension:
    example: "bull flag forming after 200% rally with no pullback"
    action: high_failure_risk_avoid_or_wait
```

---

## APPENDIX: PATTERN INDEX

```yaml
all_patterns_by_id:
  PAT_001: bull_flag
  PAT_002: bear_flag
  PAT_003: pennant
  PAT_004: ascending_triangle
  PAT_005: descending_triangle
  PAT_006: rectangle
  PAT_007: head_and_shoulders
  PAT_008: inverse_head_and_shoulders
  PAT_009: double_top
  PAT_010: double_bottom
  PAT_011: triple_top
  PAT_012: triple_bottom
  PAT_013: symmetrical_triangle
  PAT_014: rising_wedge
  PAT_015: falling_wedge
  PAT_016: pin_bar
  PAT_017: engulfing
  PAT_018: doji_at_extreme
  PAT_019: morning_star
  PAT_020: evening_star
  PAT_021: inside_bar
  PAT_022: three_white_soldiers
  PAT_023: three_black_crows

bullish_only: [PAT_001, PAT_004, PAT_008, PAT_010, PAT_012, PAT_015, PAT_019, PAT_022]
bearish_only: [PAT_002, PAT_005, PAT_007, PAT_009, PAT_011, PAT_014, PAT_020, PAT_023]
bidirectional: [PAT_003, PAT_006, PAT_013, PAT_016, PAT_017, PAT_018, PAT_021]
```

---

*End of Chart Patterns Reference — Version 1.0*
