# Trading Mentor CLI

A rule-based interactive trading mentor that enforces your trading rulebook. No API keys. No LLM. Pure rule engine.

Parses `trading_mentor.md`, `chart_patterns.md`, and `trade_journal_template.md` to validate trade ideas against your rules, score closed trades, and surface your biggest leaks over time.

## Setup

```bash
cd mentor/
pip install -r requirements.txt
```

That's it. No API keys needed.

## Usage

```bash
python mentor.py
```

### Commands

| Command | What it does |
|---------|-------------|
| `/trade` | Walk through a new trade idea against the PRE_TRADE checklist (8 items). Gives APPROVED / CONDITIONAL / BLOCKED verdict. |
| `/close` | Log a closed trade: calculates R-multiple, runs POST_TRADE review, computes process + outcome + combined score, enforces PSYCH rules. |
| `/review` | Weekly review of saved trades: win rate, expectancy, R distribution, most violated rules, psychology patterns, one focused recommendation. |
| `/history` | List all saved trade journal entries with results and scores. |
| `/rules` | Browse the full rulebook by category (trend, risk, entry, exit, psychology, etc.) |
| `/pattern` | Look up any of the 23 chart patterns by name or ID (e.g., `PAT_007`, `bull_flag`). |
| `/checklist` | Print the 8-item PRE_TRADE checklist. |
| `/mantras` | Print the mentor's mantras and core truths. |
| `/quit` | Exit. |

### How /trade works

Walks you through every item on the PRE_TRADE checklist from `trading_mentor.md`:

1. Market condition identification (TREND_001-003, META_001)
2. Strategy match validation
3. S/R levels (SR_001-003)
4. Confluence check (SR_003)
5. Entry / Stop / Target with R:R calculation (RR_001-002, STOP_001-002)
6. Position sizing with 1% rule (RISK_001)
7. Psychology check (PSYCH_001-005)

If any absolute rule is violated (RISK_001, RR_003, META_001), the trade is **BLOCKED** — no exceptions.

### How /close works

Logs a closed trade and scores it:

- **Process score (0-100):** Did you follow your rules? Checklist, sizing, R:R, entry, stops, exit plan.
- **Outcome score (-100 to +100):** R-multiple * 20, capped.
- **Combined score:** Process * 0.7 + Outcome * 0.3 (process-weighted, because good process with bad outcome is still a good trade).
- Grades: Excellent (70+), Good (50+), Fair (30+), Needs Work (0+), Poor (<0).

Also enforces PSYCH rules: detects revenge states, warns on emotional entries, reminds you to walk away when tilted.

### How /review works

Aggregates your saved trades and computes:

- Win rate, average R won/lost, total R, expectancy
- Most violated rules (which habits are killing you)
- Psychology patterns (revenge/FOMO entries)
- One specific recommendation for the coming week

## File Structure

```
mentor/
  mentor.py              # The CLI application
  requirements.txt       # Just pyyaml
  README.md
  trades/                # Auto-created; YAML journal files saved here

../
  trading_mentor.md          # Rules parsed at startup (30+ rules)
  chart_patterns.md          # Patterns parsed at startup (23 patterns)
  trade_journal_template.md  # Journal schema reference
  mentor_system_prompt.md    # Persona doc (informational, not used by engine)
```
