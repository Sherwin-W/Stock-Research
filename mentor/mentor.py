#!/usr/bin/env python3
"""
Trading Mentor CLI -- a rule-based interactive trading mentor.

Parses trading_mentor.md, chart_patterns.md, and trade_journal_template.md
to enforce rules, validate trade ideas, score trades, and journal results.
No API keys. No LLM. Pure rule engine.

Usage:
    python mentor.py

Commands:
    /trade     -- walk through a new trade idea (PRE_TRADE checklist)
    /close     -- log a closed trade (POST_TRADE review + scoring)
    /review    -- weekly review of saved trades
    /history   -- list saved journal entries
    /rules     -- browse rules by category
    /pattern   -- look up a chart pattern by name or ID
    /checklist -- print the PRE_TRADE checklist
    /mantras   -- print the mentor's mantras
    /help      -- show commands
    /quit      -- exit
"""

import os
import re
import sys
import glob
import datetime
import math

import yaml

# -- Paths ------------------------------------------------------

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(SCRIPT_DIR)
TRADES_DIR = os.path.join(SCRIPT_DIR, "trades")

FILES = {
    "rules": os.path.join(PARENT_DIR, "trading_mentor.md"),
    "patterns": os.path.join(PARENT_DIR, "chart_patterns.md"),
    "journal": os.path.join(PARENT_DIR, "trade_journal_template.md"),
}

# -- Colors -----------------------------------------------------

C = "\033[36m"    # cyan
G = "\033[32m"    # green
Y = "\033[33m"    # yellow
R = "\033[31m"    # red
D = "\033[2m"     # dim
B = "\033[1m"     # bold
X = "\033[0m"     # reset


# ==============================================================
# Parser: extract YAML blocks from markdown files
# ==============================================================

def parse_yaml_blocks(filepath: str) -> list[dict]:
    """Extract all ```yaml ... ``` blocks from a markdown file and parse them."""
    if not os.path.isfile(filepath):
        print(f"{Y}Warning: {filepath} not found{X}")
        return []
    with open(filepath, "r", encoding="utf-8") as f:
        text = f.read()
    blocks = []
    for match in re.finditer(r"```ya?ml\s*\n(.*?)```", text, re.DOTALL):
        raw = match.group(1)
        try:
            data = yaml.safe_load(raw)
            if isinstance(data, dict):
                blocks.append(data)
        except yaml.YAMLError:
            # Some blocks have mixed list/mapping (invalid YAML).
            # Try parsing each top-level key as a separate document.
            for sub in re.split(r'\n(?=\w)', raw):
                try:
                    d = yaml.safe_load(sub)
                    if isinstance(d, dict):
                        blocks.append(d)
                except yaml.YAMLError:
                    continue
    return blocks


def load_rules() -> dict[str, dict]:
    """Load all rules indexed by rule_id."""
    blocks = parse_yaml_blocks(FILES["rules"])
    rules = {}
    for b in blocks:
        rid = b.get("rule_id")
        if rid:
            rules[rid] = b
        cid = b.get("checklist_id")
        if cid:
            rules[cid] = b
    return rules


def load_patterns() -> dict[str, dict]:
    """Load all chart patterns indexed by pattern_id."""
    blocks = parse_yaml_blocks(FILES["patterns"])
    patterns = {}
    for b in blocks:
        pid = b.get("pattern_id")
        if pid:
            patterns[pid] = b
    return patterns


def load_meta() -> dict:
    """Load metadata blocks (core_principles, mantras, categories, etc.)."""
    blocks = parse_yaml_blocks(FILES["rules"])
    meta = {}
    interesting_keys = ("core_principles", "core_truths", "mentor_mantras",
                        "rule_categories", "absolute_rules", "checklists")
    for b in blocks:
        for key in interesting_keys:
            if key in b:
                meta[key] = b[key]
    return meta


# ==============================================================
# Trade Journal: save / load
# ==============================================================

def ensure_trades_dir():
    os.makedirs(TRADES_DIR, exist_ok=True)


def save_trade(data: dict) -> str:
    """Save a trade dict as YAML. Returns the filepath."""
    ensure_trades_dir()
    trade_id = data.get("trade_id", datetime.datetime.now().strftime("trade_%Y%m%d_%H%M%S"))
    safe_id = re.sub(r'[^\w\-.]', '_', str(trade_id))
    filepath = os.path.join(TRADES_DIR, f"{safe_id}.yaml")
    with open(filepath, "w", encoding="utf-8") as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
    return filepath


def load_trades() -> list[dict]:
    """Load all saved trades, newest first."""
    ensure_trades_dir()
    files = sorted(glob.glob(os.path.join(TRADES_DIR, "*.yaml")), reverse=True)
    trades = []
    for fp in files:
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f.read())
            if isinstance(data, dict):
                data["_filepath"] = fp
                trades.append(data)
        except Exception:
            continue
    return trades


# ==============================================================
# Prompting helpers
# ==============================================================

def ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    val = input(f"  {D}{prompt}{suffix}:{X} ").strip()
    return val if val else default


def ask_float(prompt: str, default: float = None) -> float | None:
    while True:
        d = str(default) if default is not None else ""
        val = ask(prompt, d)
        if not val:
            return default
        try:
            return float(val)
        except ValueError:
            print(f"  {R}Enter a number.{X}")


def ask_yes_no(prompt: str) -> bool:
    while True:
        val = ask(prompt, "y/n")
        if val.lower() in ("y", "yes"):
            return True
        if val.lower() in ("n", "no"):
            return False
        print(f"  {R}Enter y or n.{X}")


def ask_choice(prompt: str, options: list[str]) -> str:
    opts_str = " / ".join(options)
    while True:
        val = ask(f"{prompt} ({opts_str})")
        if val.lower() in [o.lower() for o in options]:
            return val.lower()
        print(f"  {R}Choose one of: {opts_str}{X}")


# ==============================================================
# /trade -- Pre-trade evaluation
# ==============================================================

def cmd_trade(rules: dict, patterns: dict):
    print(f"\n{B}{C}=== NEW TRADE IDEA ==={X}")
    print(f"{D}I'll walk you through the PRE_TRADE checklist.{X}\n")

    trade = {"trade_id": datetime.datetime.now().strftime("trade_%Y%m%d_%H%M%S")}

    # -- Asset --
    symbol = ask("Symbol (e.g., EURUSD, BTCUSD, MNQ)").upper()
    asset_class = ask_choice("Asset class", ["forex", "crypto", "stocks", "indices", "futures", "commodities"])
    trade["asset"] = {"symbol": symbol, "asset_class": asset_class}

    # -- Market condition --
    print(f"\n  {Y}CHECKLIST #1: Market condition identification{X}")
    print(f"  {D}Rule TREND_003: Use 20/50/200 EMA stack to classify.{X}")
    condition = ask_choice("Market condition", ["trending_up", "trending_down", "ranging", "unclear"])

    if condition == "unclear":
        print(f"\n  {R}{'-'*50}{X}")
        print(f"  {R}BLOCKED -- Rule META_001: When in doubt, stay out.{X}")
        print(f"  {D}Unclear market = unclear edge. Patience is a position.{X}")
        print(f"  {R}{'-'*50}{X}\n")
        return

    trade["market_condition"] = condition

    trend_strength = ask_choice("Trend strength", ["strong", "moderate", "weak", "n/a"])
    ema_aligned = ask_yes_no("Are EMAs stacked and aligned? (TREND_003)")
    trade["trend_strength"] = trend_strength
    trade["ema_aligned"] = ema_aligned

    checklist = {"market_condition_identified": True}

    # -- Strategy match --
    print(f"\n  {Y}CHECKLIST #2: Strategy match{X}")
    if condition in ("trending_up", "trending_down") and not ema_aligned:
        print(f"  {Y}Warning -- TREND_003: EMAs not aligned. Trend trade without EMA confirmation is weaker.{X}")

    setup_type = ask("Setup type (e.g., pullback_long, range_reversal, breakout_retest, flag)")
    pattern_id = ask("Pattern ID if applicable (e.g., PAT_001, or blank)")

    # Validate setup vs condition
    strategy_match = True
    if condition == "trending_up" and "short" in setup_type.lower():
        print(f"  {R}Warning -- Trading counter-trend. Shorting in an uptrend violates trend alignment.{X}")
        strategy_match = False
    elif condition == "trending_down" and "long" in setup_type.lower():
        print(f"  {R}Warning -- Trading counter-trend. Going long in a downtrend violates trend alignment.{X}")
        strategy_match = False

    if pattern_id and pattern_id in patterns:
        pat = patterns[pattern_id]
        print(f"  {D}Pattern: {pat.get('name', pattern_id)} -- {pat.get('category', 'unknown')}{X}")
        ctx = pat.get("context_required", "")
        if ctx:
            print(f"  {D}Required context: {ctx}{X}")

    trade["setup"] = setup_type
    trade["pattern_id"] = pattern_id or None
    checklist["strategy_matches_condition"] = strategy_match

    # -- S/R levels --
    print(f"\n  {Y}CHECKLIST #3: Support/Resistance levels{X}")
    print(f"  {D}Rule SR_001: Level needs 2+ touches. SR_002: Use zones, not exact lines.{X}")
    sr_identified = ask_yes_no("Have you identified validated S/R levels?")
    checklist["sr_levels_identified"] = sr_identified
    if not sr_identified:
        print(f"  {Y}Warning -- SR_001: You need at least 2-touch validated levels before trading.{X}")

    # -- Confluence --
    print(f"\n  {Y}CHECKLIST #4: Confluence{X}")
    print(f"  {D}Rule SR_003: Round numbers, prior day/week H/L, MA intersections, Fib levels, volume nodes.{X}")
    confluence = ask("List confluence factors (comma-separated, or 'none')")
    confluence_list = [c.strip() for c in confluence.split(",") if c.strip() and c.strip().lower() != "none"]
    high_confluence = len(confluence_list) >= 2
    checklist["entry_at_high_confluence"] = high_confluence
    trade["confluence_factors"] = confluence_list
    if not high_confluence:
        print(f"  {Y}Warning -- SR_003: Fewer than 2 confluence factors. Setup is weaker.{X}")

    # -- Entry/Stop/Target --
    print(f"\n  {Y}CHECKLIST #5-6: Entry, Stop, Target{X}")
    entry = ask_float("Entry price")
    stop = ask_float("Stop loss price")
    target = ask_float("Target price")

    if entry is None or stop is None or target is None:
        print(f"  {R}Need entry, stop, and target to evaluate.{X}")
        return

    trade["entry_price"] = entry
    trade["stop_loss"] = stop
    trade["target_price"] = target

    # Structural stop check
    structural_stop = ask_yes_no("Is your stop placed at structure (swing H/L, S/R zone)? (STOP_001)")
    checklist["stop_at_structure"] = structural_stop
    if not structural_stop:
        print(f"  {R}Rule STOP_001: Stops must be based on STRUCTURE, not arbitrary amounts.{X}")

    # Stop buffer check
    print(f"  {D}Rule STOP_002: Place stop slightly BEYOND structure (5-10 pips / 0.3-0.5% buffer).{X}")

    # R:R calculation
    risk_pts = abs(entry - stop)
    reward_pts = abs(target - entry)
    if risk_pts <= 0:
        print(f"  {R}Invalid: entry and stop are the same price.{X}")
        return

    rr_ratio = reward_pts / risk_pts
    trade["risk_reward_ratio"] = round(rr_ratio, 2)

    rr_pass = rr_ratio >= 1.5
    checklist["rr_minimum_met"] = rr_pass

    color = G if rr_ratio >= 2 else (Y if rr_ratio >= 1.5 else R)
    print(f"\n  Risk: {risk_pts:.2f} pts | Reward: {reward_pts:.2f} pts")
    print(f"  {color}R:R = 1:{rr_ratio:.2f}{X}")

    if rr_ratio < 1.5:
        print(f"  {R}BLOCKED -- RR_001: Minimum R:R is 1:1.5. This is 1:{rr_ratio:.2f}.{X}")
    elif rr_ratio < 2.0:
        print(f"  {Y}Acceptable (RR_001 met), but 1:2+ is preferred.{X}")
    else:
        print(f"  {G}Solid R:R (RR_001).{X}")

    # -- Position sizing --
    print(f"\n  {Y}CHECKLIST #7: Position sizing{X}")
    print(f"  {D}Rule RISK_001: Risk no more than 1% of account equity per trade.{X}")
    account_equity = ask_float("Account equity ($)")
    risk_pct = ask_float("Risk % of account", 1.0)

    sizing_pass = True
    if risk_pct > 1.0:
        print(f"  {R}BLOCKED -- RISK_001: Risk must be <= 1%. You entered {risk_pct}%.{X}")
        print(f"  {D}Beginners should risk 0.5% until consistently profitable for 3 months.{X}")
        sizing_pass = False
    elif risk_pct > 0.5:
        print(f"  {G}Risk {risk_pct}% -- within RISK_001 limits.{X}")
    else:
        print(f"  {G}Risk {risk_pct}% -- conservative. Good discipline.{X}")

    checklist["position_sizing_correct"] = sizing_pass

    if account_equity and risk_pct and risk_pts > 0:
        risk_dollars = account_equity * (risk_pct / 100)
        # For futures, use point value; for others, use price-based
        if asset_class == "futures":
            point_value = ask_float("Point value per contract ($)", 2.0)
            position_size = risk_dollars / (risk_pts * point_value)
        else:
            position_size = risk_dollars / risk_pts
        trade["position_size"] = round(position_size, 4)
        trade["risk_dollars"] = round(risk_dollars, 2)
        print(f"  Position size: {position_size:.4f} | Risk: ${risk_dollars:.2f}")

    # -- Psychology --
    print(f"\n  {Y}CHECKLIST #8: Emotional state{X}")
    print(f"  {D}Rule PSYCH_001-003: Process over outcome. No revenge. No FOMO.{X}")
    emotional_state = ask_choice("Current emotional state", ["calm", "confident", "excited", "fearful", "frustrated", "revengeful"])
    emotionally_neutral = emotional_state in ("calm", "confident")
    checklist["emotionally_neutral"] = emotionally_neutral
    trade["emotional_state"] = emotional_state

    if emotional_state == "revengeful":
        print(f"\n  {R}{'-'*50}{X}")
        print(f"  {R}BLOCKED -- PSYCH_002: No revenge trading.{X}")
        print(f"  {D}Walk away for at least 15 minutes. The market will be there tomorrow.{X}")
        print(f"  {R}{'-'*50}{X}\n")
        return

    if emotional_state in ("excited", "fearful", "frustrated"):
        print(f"  {Y}Warning -- PSYCH_001: You're not emotionally neutral.{X}")
        print(f"  {D}\"Boredom is the price of consistency. Excitement is the entry fee for losses.\"{X}")

    # -- Verdict --
    trade["checklist"] = checklist
    all_passed = all(checklist.values())
    failures = [k for k, v in checklist.items() if not v]

    print(f"\n{'='*50}")
    if all_passed:
        print(f"  {G}{B}APPROVED -- All 8 checklist items passed.{X}")
        print(f"  {D}\"Plan the trade, trade the plan.\"{X}")
        trade["verdict"] = "APPROVED"
    elif sizing_pass and rr_pass and emotionally_neutral:
        print(f"  {Y}{B}CONDITIONAL -- Minor issues to address:{X}")
        for f in failures:
            print(f"    - {f.replace('_', ' ').title()}")
        trade["verdict"] = "CONDITIONAL"
    else:
        print(f"  {R}{B}BLOCKED -- Critical rule violations:{X}")
        for f in failures:
            print(f"    - {f.replace('_', ' ').title()}")
        if not rr_pass:
            print(f"    {R}R:R below 1:1.5 -- absolute rule RR_001{X}")
        if not sizing_pass:
            print(f"    {R}Risk > 1% -- absolute rule RISK_001{X}")
        trade["verdict"] = "BLOCKED"
    print(f"{'='*50}\n")

    # Save pre-trade entry
    if ask_yes_no("Save this pre-trade entry?"):
        filepath = save_trade(trade)
        print(f"  {G}Saved: {os.path.basename(filepath)}{X}\n")


# ==============================================================
# /close -- Post-trade review + scoring
# ==============================================================

def cmd_close(rules: dict):
    print(f"\n{B}{C}=== CLOSE TRADE ==={X}")
    print(f"{D}POST_TRADE review -- let's see how you did.{X}\n")

    trade = {"trade_id": datetime.datetime.now().strftime("trade_%Y%m%d_%H%M%S")}

    symbol = ask("Symbol").upper()
    side = ask_choice("Side", ["long", "short"])
    entry = ask_float("Entry price")
    stop = ask_float("Stop loss price (as set)")
    target = ask_float("Target price (as set)")
    exit_price = ask_float("Exit price")

    trade["symbol"] = symbol
    trade["side"] = side
    trade["entry_price"] = entry
    trade["stop_loss"] = stop
    trade["target_price"] = target
    trade["exit_price"] = exit_price

    exit_reason = ask_choice("Exit reason", ["target_hit", "stop_hit", "manual_exit", "thesis_invalidated", "trailing_stop"])
    trade["exit_reason"] = exit_reason

    # Calculate P&L
    if side == "long":
        pnl_pts = exit_price - entry
    else:
        pnl_pts = entry - exit_price
    trade["pnl_points"] = round(pnl_pts, 4)

    risk_pts = abs(entry - stop) if stop else None
    if risk_pts and risk_pts > 0:
        r_multiple = pnl_pts / risk_pts
        trade["r_multiple"] = round(r_multiple, 2)
    else:
        r_multiple = 0
        trade["r_multiple"] = 0

    result = "win" if pnl_pts > 0 else ("loss" if pnl_pts < 0 else "breakeven")
    trade["result"] = result

    color = G if result == "win" else (R if result == "loss" else Y)
    print(f"\n  {color}Result: {result.upper()} | P&L: {pnl_pts:+.2f} pts | {r_multiple:+.2f}R{X}")

    # -- Rule compliance --
    print(f"\n  {Y}Rule Compliance Check:{X}")
    compliance = {}

    compliance["followed_pre_trade_checklist"] = ask_yes_no("Did you complete the PRE_TRADE checklist?")
    compliance["followed_entry_rules"] = ask_yes_no("Did you follow your entry rules? (ENTRY_001-005)")
    compliance["followed_stop_rules"] = ask_yes_no("Did you honor your stop? (EXIT_004, RR_003)")
    compliance["followed_exit_rules"] = ask_yes_no("Did you follow your exit plan? (EXIT_001-003)")
    compliance["followed_position_sizing"] = ask_yes_no("Was position sizing within 1%? (RISK_001)")

    trade["compliance"] = compliance
    violations = [k for k, v in compliance.items() if not v]

    if not compliance["followed_stop_rules"]:
        print(f"  {R}CRITICAL -- EXIT_004 / RR_003: Honoring stops is non-negotiable.{X}")
        print(f"  {D}\"Widening a stop = denying you were wrong = blowing up your account.\"{X}")

    # -- Scoring --
    # Process score (0-100)
    process_score = 0
    breakdown = []

    if compliance["followed_pre_trade_checklist"]:
        process_score += 20
        breakdown.append(("Pre-trade checklist", 20))
    else:
        breakdown.append(("Pre-trade checklist", 0))

    if compliance["followed_position_sizing"]:
        process_score += 15
        breakdown.append(("Position sizing", 15))
    else:
        breakdown.append(("Position sizing", 0))

    rr_at_entry = abs(target - entry) / risk_pts if risk_pts and risk_pts > 0 else 0
    if rr_at_entry >= 1.5:
        process_score += 15
        breakdown.append((f"R:R at entry ({rr_at_entry:.1f}:1)", 15))
    else:
        breakdown.append((f"R:R at entry ({rr_at_entry:.1f}:1)", 0))

    if compliance["followed_entry_rules"]:
        process_score += 20
        breakdown.append(("Entry rules followed", 20))
    else:
        breakdown.append(("Entry rules followed", 0))

    if compliance["followed_stop_rules"]:
        process_score += 20
        breakdown.append(("Stop honored", 20))
    else:
        breakdown.append(("Stop honored", 0))

    if compliance["followed_exit_rules"]:
        process_score += 10
        breakdown.append(("Exit plan followed", 10))
    else:
        breakdown.append(("Exit plan followed", 0))

    trade["process_score"] = process_score

    # Outcome score (-100 to +100)
    outcome_score = max(-100, min(100, round(r_multiple * 20)))
    trade["outcome_score"] = outcome_score

    # Combined: process * 0.7 + outcome * 0.3
    combined = process_score * 0.7 + outcome_score * 0.3
    trade["combined_score"] = round(combined, 1)

    if combined >= 70:
        grade = "Excellent"
    elif combined >= 50:
        grade = "Good"
    elif combined >= 30:
        grade = "Fair"
    elif combined >= 0:
        grade = "Needs Work"
    else:
        grade = "Poor"
    trade["grade"] = grade

    # Display scores
    grade_color = G if combined >= 50 else (Y if combined >= 30 else R)
    print(f"\n  {'-'*40}")
    print(f"  {B}TRADE SCORE{X}")
    print(f"  {'-'*40}")
    for label, pts in breakdown:
        c = G if pts > 0 else D
        print(f"    {c}{label}: +{pts}{X}")
    print(f"  {'-'*40}")
    print(f"    Process Score:  {process_score}/100")
    print(f"    Outcome Score:  {outcome_score:+d} ({r_multiple:+.2f}R)")
    print(f"    {grade_color}{B}Combined:       {combined:.1f} -- {grade}{X}")
    print(f"  {'-'*40}")

    # Key message based on outcome vs process
    if result == "win" and process_score < 50:
        print(f"\n  {Y}PSYCH_001: This was a winning trade with poor process.{X}")
        print(f"  {D}\"A winning trade that broke rules is a DANGEROUS trade (just lucky).\"{X}")
    elif result == "loss" and process_score >= 80:
        print(f"\n  {G}PSYCH_001: Good loss -- you followed your rules.{X}")
        print(f"  {D}\"A losing trade that followed all rules is a GOOD trade.\"{X}")
    elif result == "loss" and process_score < 50:
        print(f"\n  {R}Process and outcome both poor. Review what went wrong.{X}")

    # -- Psychology --
    print(f"\n  {Y}Psychology:{X}")
    pre_emotion = ask_choice("Emotional state BEFORE trade", ["calm", "confident", "excited", "fearful", "revengeful", "fomo"])
    during_emotion = ask_choice("Emotional state DURING trade", ["calm", "anxious", "excited", "fearful", "impatient"])
    post_emotion = ask_choice("Emotional state NOW", ["calm", "satisfied", "frustrated", "angry", "relieved"])
    trade["psychology"] = {"pre": pre_emotion, "during": during_emotion, "post": post_emotion}

    if post_emotion in ("frustrated", "angry"):
        print(f"\n  {R}PSYCH_002: You're not in a clear state. Wait at least 15 minutes before trading again.{X}")
        print(f"  {D}Rule MGMT_002: No emotional revenge trades.{X}")

    # -- Lesson --
    print(f"\n  {Y}Reflection:{X}")
    what_right = ask("What went right?")
    what_wrong = ask("What went wrong?")
    lesson = ask("One specific lesson from this trade?")
    trade["lessons"] = {"what_right": what_right, "what_wrong": what_wrong, "lesson": lesson}

    # Tags
    tags_str = ask("Tags (comma-separated, e.g., pullback_long, good_loss, chased)")
    trade["tags"] = [t.strip() for t in tags_str.split(",") if t.strip()]

    # Save
    filepath = save_trade(trade)
    print(f"\n  {G}Saved: {os.path.basename(filepath)}{X}\n")


# ==============================================================
# /review -- Weekly review
# ==============================================================

def cmd_review():
    trades = load_trades()
    if not trades:
        print(f"\n  {D}No trades to review. Use /trade and /close to log trades first.{X}\n")
        return

    # Filter to last 7 days
    now = datetime.datetime.now()
    week_ago = now - datetime.timedelta(days=7)
    recent = []
    for t in trades:
        tid = t.get("trade_id", "")
        try:
            # Parse date from trade_id like trade_20260428_143000
            match = re.search(r'(\d{8})', tid)
            if match:
                d = datetime.datetime.strptime(match.group(1), "%Y%m%d")
                if d >= week_ago:
                    recent.append(t)
            else:
                recent.append(t)  # can't parse date, include it
        except ValueError:
            recent.append(t)

    if not recent:
        recent = trades[:10]  # fallback to last 10

    print(f"\n{B}{C}=== WEEKLY REVIEW ==={X}")
    print(f"{D}Reviewing {len(recent)} trades{X}\n")

    # Aggregate stats
    wins = [t for t in recent if t.get("result") == "win"]
    losses = [t for t in recent if t.get("result") == "loss"]
    total = len(recent)
    win_rate = len(wins) / total * 100 if total > 0 else 0

    r_multiples = [t.get("r_multiple", 0) for t in recent if "r_multiple" in t]
    avg_r_won = sum(r for r in r_multiples if r > 0) / max(1, len([r for r in r_multiples if r > 0])) if r_multiples else 0
    avg_r_lost = sum(r for r in r_multiples if r < 0) / max(1, len([r for r in r_multiples if r < 0])) if r_multiples else 0
    total_r = sum(r_multiples)

    process_scores = [t.get("process_score", 0) for t in recent if "process_score" in t]
    avg_process = sum(process_scores) / len(process_scores) if process_scores else 0

    combined_scores = [t.get("combined_score", 0) for t in recent if "combined_score" in t]
    avg_combined = sum(combined_scores) / len(combined_scores) if combined_scores else 0

    # Display
    print(f"  {'-'*40}")
    wr_color = G if win_rate >= 50 else (Y if win_rate >= 35 else R)
    print(f"  Total trades:     {total}")
    print(f"  {wr_color}Win rate:           {win_rate:.1f}% ({len(wins)}W / {len(losses)}L){X}")
    print(f"  Avg R won:        {avg_r_won:+.2f}R")
    print(f"  Avg R lost:       {avg_r_lost:+.2f}R")
    r_color = G if total_r > 0 else R
    print(f"  {r_color}Total R:            {total_r:+.2f}R{X}")
    print(f"  Avg process score: {avg_process:.0f}/100")
    print(f"  Avg combined score: {avg_combined:.1f}")
    print(f"  {'-'*40}")

    # Edge check (RR_001 reference)
    if avg_r_won > 0 and avg_r_lost < 0:
        expectancy = (win_rate / 100 * avg_r_won) + ((1 - win_rate / 100) * avg_r_lost)
        e_color = G if expectancy > 0 else R
        print(f"  {e_color}Expectancy:         {expectancy:+.3f}R per trade{X}")
        if expectancy <= 0:
            print(f"  {R}Negative expectancy -- your edge is not working. Review setups.{X}")

    # Find most violated rules
    all_violations = []
    for t in recent:
        comp = t.get("compliance", {})
        for k, v in comp.items():
            if not v:
                all_violations.append(k)

    if all_violations:
        from collections import Counter
        counts = Counter(all_violations)
        worst = counts.most_common(3)
        print(f"\n  {Y}Most violated rules:{X}")
        for rule, count in worst:
            print(f"    - {rule.replace('_', ' ').title()}: {count} times")

    # Psychology patterns
    revenge_count = sum(1 for t in recent if t.get("psychology", {}).get("pre") in ("revengeful", "fomo"))
    if revenge_count > 0:
        print(f"\n  {R}PSYCH_002/003: {revenge_count} trades entered in emotional state (revenge/FOMO).{X}")

    # Tags analysis
    all_tags = []
    for t in recent:
        all_tags.extend(t.get("tags", []))
    if all_tags:
        from collections import Counter
        tag_counts = Counter(all_tags)
        print(f"\n  {D}Most common tags: {', '.join(f'{t}({c})' for t,c in tag_counts.most_common(5))}{X}")

    # One recommendation
    print(f"\n  {B}{Y}ONE RECOMMENDATION:{X}")
    if all_violations:
        worst_rule = all_violations[0] if all_violations else ""
        if "stop" in worst_rule:
            print(f"  Focus this week: Honor every stop. EXIT_004 is absolute.")
            print(f"  {D}\"Stops only move in the direction of profit. NEVER wider.\"{X}")
        elif "checklist" in worst_rule:
            print(f"  Focus this week: Complete the PRE_TRADE checklist on every trade.")
            print(f"  {D}No checklist = no trade. Make it a physical ritual.{X}")
        elif "sizing" in worst_rule:
            print(f"  Focus this week: Keep risk at 1% or below. RISK_001 is absolute.")
            print(f"  {D}\"Risk management is not a part of trading. Risk management IS trading.\"{X}")
        else:
            print(f"  Focus this week: Address '{worst_rule.replace('_', ' ')}' -- it was your most common issue.")
    elif avg_process < 60:
        print(f"  Your process score is {avg_process:.0f}/100. Focus on following rules, not outcomes.")
        print(f"  {D}\"Process over profit.\"{X}")
    elif total_r > 0:
        print(f"  {G}You're net positive this week. Keep doing what's working. Don't change what isn't broken.{X}")
    else:
        print(f"  Review your losing trades. Are you cutting winners early or letting losers run?")

    print()


# ==============================================================
# /history -- List trades
# ==============================================================

def cmd_history():
    trades = load_trades()
    if not trades:
        print(f"\n  {D}No trades found in {TRADES_DIR}{X}\n")
        return

    print(f"\n{B}{C}=== TRADE HISTORY ({len(trades)} trades) ==={X}\n")
    for t in trades[:20]:
        tid = t.get("trade_id", "?")
        sym = t.get("symbol", t.get("asset", {}).get("symbol", "?"))
        result = t.get("result", t.get("verdict", "?"))
        r_mult = t.get("r_multiple", "")
        score = t.get("combined_score", "")
        grade = t.get("grade", "")

        r_str = f" {r_mult:+.2f}R" if isinstance(r_mult, (int, float)) else ""
        s_str = f" [{score:.0f} {grade}]" if isinstance(score, (int, float)) else ""

        color = G if result == "win" else (R if result == "loss" else (Y if result == "BLOCKED" else D))
        print(f"  {color}{tid}  {sym:>8}  {result:>10}{r_str}{s_str}{X}")
    print()


# ==============================================================
# /rules -- Browse rules by category
# ==============================================================

def cmd_rules(rules: dict, meta: dict):
    categories = meta.get("rule_categories", {})
    if not categories:
        print(f"\n  {D}No rule categories found.{X}\n")
        return

    print(f"\n{B}{C}=== RULE CATEGORIES ==={X}\n")
    cat_list = list(categories.keys())
    for i, cat in enumerate(cat_list, 1):
        rule_ids = categories[cat]
        print(f"  {i}. {cat.replace('_', ' ').title()} ({len(rule_ids)} rules)")

    choice = ask("Enter category number (or 'all')")
    if choice == "all":
        for rid, rule in sorted(rules.items()):
            if "rule_id" in rule:
                print(f"\n  {Y}{rid}{X}: {rule.get('name', '?')}")
                if "condition" in rule:
                    print(f"  {D}{str(rule['condition']).strip()[:120]}{X}")
                if "action" in rule:
                    print(f"  {G}Action: {str(rule['action']).strip()[:120]}{X}")
    else:
        try:
            idx = int(choice) - 1
            cat = cat_list[idx]
            rule_ids = categories[cat]
            print(f"\n  {B}{cat.replace('_', ' ').title()}{X}")
            for rid in rule_ids:
                if rid in rules:
                    rule = rules[rid]
                    print(f"\n  {Y}{rid}{X}: {rule.get('name', '?')}")
                    for field in ("condition", "action", "reason"):
                        if field in rule:
                            print(f"  {D}{field}: {str(rule[field]).strip()[:200]}{X}")
        except (ValueError, IndexError):
            print(f"  {R}Invalid choice.{X}")
    print()


# ==============================================================
# /pattern -- Look up chart patterns
# ==============================================================

def cmd_pattern(patterns: dict):
    query = ask("Pattern name or ID (e.g., PAT_001, bull_flag, 'list')").strip()

    if query.lower() == "list":
        print(f"\n{B}{C}=== ALL PATTERNS ==={X}\n")
        for pid in sorted(patterns.keys()):
            p = patterns[pid]
            direction = p.get("direction", "?")
            d_color = G if "bull" in direction else (R if "bear" in direction else D)
            print(f"  {Y}{pid}{X}: {p.get('name', '?'):30s} {d_color}{direction}{X}")
        print()
        return

    # Search by ID or name
    found = None
    if query.upper() in patterns:
        found = patterns[query.upper()]
    else:
        for pid, p in patterns.items():
            if query.lower() in p.get("name", "").lower():
                found = p
                break

    if not found:
        print(f"  {R}Pattern not found. Try /pattern and enter 'list'.{X}\n")
        return

    pid = found.get("pattern_id", "?")
    print(f"\n  {B}{Y}{pid}: {found.get('name', '?')}{X}")
    print(f"  Category: {found.get('category', '?')}")
    print(f"  Direction: {found.get('direction', '?')}")
    if "context_required" in found:
        print(f"  Context: {found['context_required']}")
    if "description" in found:
        print(f"\n  {D}{found['description'].strip()}{X}")
    if "identification_rules" in found:
        print(f"\n  {C}Identification:{X}")
        for r in found["identification_rules"]:
            print(f"    - {r}")
    if "entry_trigger" in found:
        print(f"  {G}Entry: {found['entry_trigger']}{X}")
    if "stop_placement" in found:
        print(f"  {R}Stop: {found['stop_placement']}{X}")
    if "target" in found:
        print(f"  Target: {found['target']}")
    if "common_mistakes" in found:
        print(f"\n  {Y}Common mistakes:{X}")
        for m in found["common_mistakes"]:
            print(f"    - {m}")
    if "related_rules" in found:
        print(f"  {D}Related rules: {', '.join(found['related_rules'])}{X}")
    print()


# ==============================================================
# Main
# ==============================================================

def main():
    # Load knowledge base
    print(f"\n{D}Loading knowledge base...{X}")
    rules = load_rules()
    patterns = load_patterns()
    meta = load_meta()
    print(f"{D}  {len(rules)} rules, {len(patterns)} patterns loaded.{X}")

    if not rules:
        print(f"{R}Error: No rules loaded. Check that trading_mentor.md exists at {FILES['rules']}{X}")
        sys.exit(1)

    print(f"\n{B}{C}======================================={X}")
    print(f"{B}{C}    TRADING MENTOR -- Rule Engine{X}")
    print(f"{B}{C}======================================={X}")
    print(f"{D}\"Risk management is not a part of trading.")
    print(f" Risk management IS trading.\"{X}")
    print(f"\n{D}Commands: /trade /close /review /history /rules /pattern /checklist /mantras /help /quit{X}\n")

    while True:
        try:
            cmd = input(f"{C}mentor>{X} ").strip()
        except (EOFError, KeyboardInterrupt):
            print(f"\n{D}Trade well.{X}")
            break

        if not cmd:
            continue

        cmd_lower = cmd.lower()

        if cmd_lower == "/quit":
            print(f"\n{D}\"There is always another trade.\" -- Trade well.{X}\n")
            break
        elif cmd_lower == "/help":
            print(f"""
  {B}Commands:{X}
    /trade      Walk through a new trade idea (PRE_TRADE checklist)
    /close      Log a closed trade (POST_TRADE review + scoring)
    /review     Weekly review of saved trades
    /history    List saved trade journal entries
    /rules      Browse rules by category
    /pattern    Look up a chart pattern by name or ID
    /checklist  Print the PRE_TRADE checklist
    /mantras    Print the mentor's mantras
    /quit       Exit
""")
        elif cmd_lower == "/trade":
            cmd_trade(rules, patterns)
        elif cmd_lower == "/close":
            cmd_close(rules)
        elif cmd_lower == "/review":
            cmd_review()
        elif cmd_lower == "/history":
            cmd_history()
        elif cmd_lower == "/rules":
            cmd_rules(rules, meta)
        elif cmd_lower == "/pattern":
            cmd_pattern(patterns)
        elif cmd_lower == "/checklist":
            checklist = rules.get("PRE_TRADE", {})
            items = checklist.get("items", {})
            print(f"\n  {B}{Y}PRE_TRADE CHECKLIST{X}")
            print(f"  {D}All 8 must be YES before entering any trade.{X}\n")
            for num, question in sorted(items.items(), key=lambda x: str(x[0])):
                print(f"    {num}. {question}")
            print()
        elif cmd_lower == "/mantras":
            mantras = meta.get("mentor_mantras", [])
            truths = meta.get("core_truths", [])
            if mantras:
                print(f"\n  {B}{Y}MENTOR'S MANTRAS:{X}")
                for m in mantras:
                    print(f"    {D}* {m}{X}")
            if truths:
                print(f"\n  {B}{Y}CORE TRUTHS:{X}")
                for t in truths:
                    print(f"    {D}* {t}{X}")
            print()
        else:
            print(f"  {D}Unknown command. Type /help for available commands.{X}")


if __name__ == "__main__":
    main()
