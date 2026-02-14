# GEMINI.md — Rules for Antigravity (Orchestrator)

## 📌 Project Context
Sentient Alpha is a 4-agent autonomous trading bot on Kalshi. Python engine (port 3002) + React frontend (port 3000). Agents: Soul, Senses, Brain, Hand. Inter-agent messaging via Synapse (SQLite). Capital protection via Vault.

## 🧱 The 4 Mega-Agents
- **SOUL**: Executive Leader. Manages Autopilot Pulse and Evolution.
- **SENSES**: Market Observer. Real-time context retrieval via DuckDuckGo.
- **BRAIN**: Cognitive Analyst. Multi-persona debate and Monte Carlo simulation.
- **HAND**: Tactical Executioner. Ragnarok protocol and capital protection.

## 🏗️ Architecture
- **Engine**: `engine/` — Python 3.12, asyncio, aiohttp
- **Frontend**: `frontend/` — React, Vite, Zustand
- **API**: `engine/api/` — HTTP routes, SSE, middleware
- **Core**: `engine/core/` — network.py, synapse.py, vault.py, safety.py, bus.py
- **Agents**: `engine/agents/` — soul.py, senses.py, brain.py, hand.py

## 🏃 Commands
| Action | Command | Directory |
|--------|---------|-----------|
| Dev (all) | `npm run dev` | Root |
| Engine only | `python engine/main.py` | Root |
| Tests | `pytest tests/unit/` | Root |

## 🖥️ Live Monitoring
- **Dashboard**: [localhost:3000](http://localhost:3000) — Real-time state and agent activity

## ⚙️ Operational Protocols
- **Handoff**: Document significant changes in `walkthroughs/`
- **Git**: Operate on the `opencode` branch
- **Always pull**: `git pull --rebase origin opencode` before starting work

## 🤖 Delegation Protocol
When a plan has 3+ phases or the user says "delegate":
1. Follow the `/delegate` workflow at `.agent/workflows/delegate.md`
2. Create scoped task tickets with no file overlap
3. Spawn Claude Code sub-agents via `claude -p --dangerously-skip-permissions`
4. Monitor all agents via `command_status`
5. Verify results after completion, re-run if needed
6. Report to user via `notify_user`

## 🛡️ Safety
- **Vault Supremacy**: Never bypass Vault checks
- **Demo Mode Default**: `IS_PRODUCTION` unset = demo API, no login required
- **Never commit**: `.env`, RSA keys, `*.db` files

---
_Auto-loaded via GEMINI.md. Updated 2026-02-14._
