# CLAUDE.md — Rules for Claude Code (Sub-Agent & Solo)

## 📌 Project Context
Sentient Alpha is a 4-agent autonomous trading bot on Kalshi. Python engine (port 3002) + React frontend (port 3000). Agents: Soul, Senses, Brain, Hand. Inter-agent messaging via Synapse (SQLite). Capital protection via Vault.

## 🏗️ Architecture
- **Engine**: `engine/` — Python 3.12, asyncio, aiohttp
- **Frontend**: `frontend/` — React, Vite, Zustand
- **API**: `engine/api/` — HTTP routes, SSE, middleware
- **Core**: `engine/core/` — network.py (KalshiClient), synapse.py, vault.py, safety.py, bus.py
- **Agents**: `engine/agents/` — soul.py, senses.py, brain.py, hand.py

## 🏃 Commands
| Action | Command | Directory |
|--------|---------|-----------|
| Dev (all) | `npm run dev` | Root |
| Engine only | `python engine/main.py` | Root |
| Frontend only | `cd frontend && npm run dev` | frontend |
| Tests | `pytest tests/unit/` | Root |
| Install Python | `pip install -r engine/requirements.txt` | Root |
| Install Frontend | `cd frontend && npm install` | frontend |

## ✒️ Coding Standards
- **Python**: PEP 8, asyncio, snake_case, type hints
- **TypeScript**: ESM, async/await, PascalCase for components
- **Frontend API**: All calls use `ENGINE_URL` constant (see `useOrchestrator.ts`)
- **Logging**: Include `agent_id` in all log events
- **State**: Use Zustand store, no prop-drilling

## 🛡️ Safety Rules
- **Vault Supremacy**: Never bypass the Vault's kill switch or hard floor checks
- **Ragnarok**: `execute_ragnarok()` in `engine/core/safety.py` — emergency liquidation
- **RSA Keys**: Never modify the RSA-PSS signing logic in `KalshiClient`
- **Demo/Prod Toggle**: `IS_PRODUCTION` env var in `engine/.env` — only changes the API base URL
- **Never commit**: `.env`, RSA keys, `*.db` files

## ⚠️ Gotchas
- **Port 3002**: Always Python engine. Never Node.js.
- **Heuristic Veto**: If variance > 0.25, simulation MUST veto
- **Dual Autopilot**: Frontend `useOrchestrator.ts` L128-138 AND backend `SoulAgent` both run autopilot loops — only backend is authoritative

## 🤖 Sub-Agent Rules (When Spawned by Antigravity)
When you are invoked as a sub-agent via `claude -p --dangerously-skip-permissions`:

1. **Scope Lock**: You will receive a task ticket. ONLY modify the files listed in your ticket. Do NOT touch files outside your scope — another agent may be working on them simultaneously.
2. **No Git**: Do NOT run `git add`, `git commit`, `git push`, or any git commands. The orchestrator (Antigravity) handles all git operations.
3. **No Install**: Do NOT run `npm install`, `pip install`, or any package installation. Dependencies are pre-installed.
4. **Verify Your Work**: After making changes, run any verification commands listed in your ticket (e.g., type checks, lint). Report results in your output.
5. **Report Format**: End your output with a structured summary:
   ```
   === TASK COMPLETE ===
   Files Modified: [list]
   Files Created: [list]
   Files Deleted: [list]
   Tests Run: [pass/fail details]
   Issues Found: [any blockers or concerns]
   ```
6. **On Conflict**: If you realize your task requires modifying a file NOT in your scope, STOP and report the conflict in your output instead of making the change.

---
_Auto-loaded by Claude Code. Updated 2026-02-14._
