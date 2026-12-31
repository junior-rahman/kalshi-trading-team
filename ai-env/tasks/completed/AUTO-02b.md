---
id: AUTO-02b
title: "AUTO-02 Sub-task: Create Trading Logic Reviewer Subagent"
parent: AUTO-02
status: COMPLETED
created_by: claude-automation-recommender
assigned_to: claude-4-7
created_at: 2026-02-05T22:30:00Z
completed_at: 2026-02-05T23:45:00Z
---

## Objective
Create the trading-logic-reviewer subagent to validate Brain agent changes preserve trading safety rules.

## Acceptance Criteria
- [x] Create `.claude/agents/trading-logic-reviewer.md`
- [x] Define agent description and purpose
- [x] Document critical constraints (variance 0.25, confidence 85%, EV > 0)
- [x] Document trigger patterns (`agents/brain/*.py`, simulation logic)
- [x] Note: Already completed as part of AUTO-01
- [x] Update AUTO-02b status to COMPLETED

## Critical Constraints to Enforce
1. **Variance veto**: variance > 0.25 must veto trade
2. **Confidence threshold**: minimum 85% required
3. **EV positivity**: Expected value must be > 0
4. **AI failure fallback**: Return confidence 0.0 when services fail

## Context
The [brain/agent.py](agents/brain/agent.py) contains trading decision logic with Monte Carlo simulation. This agent ensures safety rules aren't accidentally bypassed during code changes.

## Implementation Template
```markdown
name: Trading Logic Reviewer
description: Validates Brain agent changes preserve trading safety rules

## Critical Constraints
- Variance veto: variance > 0.25 must veto
- Confidence threshold: minimum 85%
- EV calculations: must remain accurate
- Monte Carlo integrity: simulation logic preserved
- Fallback behavior: AI service failures handled

## Patterns
- files: agents/brain/*.py
- files: core/simulation.py
- files: config.py (trading config)

## Validation Checklist
- [ ] Variance checks preserved
- [ ] Confidence thresholds intact
- [ ] Veto conditions maintained
- [ ] Simulation logic unchanged
- [ ] Fallbacks still work
```

## Related
- Parent: [AUTO-02](./AUTO-02.md)
- Brain agent: [agents/brain/agent.py](agents/brain/agent.py)
- Simulation: [agents/brain/simulation.py](agents/brain/simulation.py)
- Config: [config.py](config.py)
