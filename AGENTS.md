# AGENTS.md - Sentient Alpha Trading Project

## 🚀 Project Overview
Sentient Alpha is an autonomous 2-tier trading system on Kalshi.
- **Backend (Engine)**: Python 3.12 (Logic, AI, Market SDK) — port 3002
- **Frontend (Cockpit)**: React + Vite (Real-time HUD) — port 3000
- **Architecture**: Direct SSE/REST link (No Node.js bridge)

## 🛠️ Build & Commands

| Action | Command | Directory |
|--------|---------|-----------|
| Dev (all) | `npm run dev` | Root |
| Engine only | `python engine/main.py` | Root |
| Frontend build | `cd frontend && npm run build` | frontend |
| Install Python | `pip install -r engine/requirements.txt` | Root |
| Install Frontend | `cd frontend && npm install` | frontend |

## 🧪 Testing
- **Unit Tests**: `pytest tests/unit/` — run before every engine commit
- **Safety**: Ensure `IS_PAPER_TRADING: true` in `.env` for unmonitored tests

## ✒️ Coding Standards

### Architecture
- **Direct Communication**: Frontend connects directly to port 3002
- **Persistence**: Inter-agent signals MUST go through **Synapse (SQLite)**
- **State**: Use **Zustand** store for frontend, avoid prop-drilling

### Style
- **TypeScript**: ESM, Async/Await, PascalCase for components
- **Python**: PEP 8, Asyncio, snake_case, type hints
- **Logging**: Include `agent_id` in all log events

## 🛡️ Safety
- **Vault Supremacy**: Kill switch and hard floor check always active
- **Ragnarok Protocol**: Emergency liquidation via `engine/core/safety.py`
- **Credentials**: NEVER commit `.env` or RSA keys

## 📂 Project Structure
- `engine/` — Core Python logic and 4 Mega-Agents
  - `engine/core/` — network.py, synapse.py, vault.py, safety.py, server.py, bus.py
  - `engine/agents/` — soul.py, senses.py, brain.py, hand.py
- `frontend/` — React application
- `shared/` — TypeScript type definitions
- `walkthroughs/` — Mission history and task handoffs

## 🤝 Git Protocol
- **Branch**: Only work on `opencode`
- **Pull First**: `git pull --rebase origin opencode` before starting
- **Handoff**: Document major changes in `walkthroughs/`

---
_Sentient Alpha Project Guide_