# 🌌 PROJECT CONSTITUTION: SENTIENT ALPHA

## ⚠️ ENTRY PROTOCOL (GOD MODE)
1. **Sync**: `git pull --rebase origin opencode`
2. **Health**: `pytest tests/` (Must be GREEN)
3. **Context**: Read `GEMINI.md`, `task.md`, and `blueprint.md`.

## 📜 CORE MANIFESTO
**Objective**: Build an autonomous, 2-tier trading system (Soul, Senses, Brain, Hand) on Kalshi.
- **Modular Intelligence**: 4 specialized agents.
- **2-Tier Architecture**: Python Engine (3002) <-> React Frontend (3000).
- **Safety First**: Vault Supremacy (Capital Protection) & Ragnarok Protocol.

## 🧱 The 4 Mega-Agents
- **SOUL**: Executive Leader. Manages Autopilot Pulse and Evolution.
- **SENSES**: Market Observer. Real-time context (DuckDuckGo).
- **BRAIN**: Cognitive Analyst. Multi-persona debate & Monte Carlo.
- **HAND**: Tactical Executioner. Sniper entry & strict risk limits.

## 🐝 The Swarm (Automated Workforce)
The Swarm handles execution, orchestrated by Antigravity.

### Agents
| Agent | Role | Command |
| :--- | :--- | :--- |
| **Architect** | `ai-env/personas/architect.md` | Structure & Planning |
| **Tester** | `ai-env/personas/tester.md` | TDD & Verification |
| **Implementer** | `ai-env/personas/implementer.md` | Coding & Fixing |


## 🔄 STANDARD WORKFLOW
### 1. Execution
- **Tasks**: Use `task_boundary` to define objectives.
- **Plan**: For complex changes, use `implementation_plan.md`.
- **Code**: Focus on `engine/` (Python) or `frontend/` (React).
- **Test**: Frequent `pytest` runs.

### 2. Verification
- **Backend**: `pytest tests/` (Must have 0 failures).
- **Frontend**: `tsc --noEmit` (Must have 0 errors).

### 3. Exit (Atomic Handoff)
- **Docs**: Update `task.md` & `walkthrough.md`.
- **Commit**: `./scripts/handoff.sh "Message"`.

## 🔗 INTELLIGENCE INDEX
- **Blueprint**: [blueprint.md](./blueprint.md)
- **Agents**: [AGENTS.md](./AGENTS.md)
- **Safety**: `engine/core/safety.py`

---
_Constitutional Authority: Antigravity_
