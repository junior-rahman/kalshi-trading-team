---
id: AUTO-02
title: Claude Code Automation Recommendations - Engine Focus (2026-02-05)
status: COMPLETED
created_by: claude-automation-recommender
assigned_to: claude-4-7
created_at: 2026-02-05T22:20:00Z
completed_at: 2026-02-05T23:45:00Z
---

## Objective
Implement the automation recommendations from the fresh Claude Code automation analysis focused on the engine directory and 4-Mega-Agent architecture.

## Acceptance Criteria

### 🔌 MCP Servers
- [x] **Playwright MCP**: Install for HTTP API ([http_api/routes.py](http_api/routes.py)) testing
  - Install: `claude mcp add playwright`
  - Use for: Dashboard UI testing, API endpoint verification
- [x] **GitHub MCP**: Install for issue/PR workflow integration
  - Install: `claude mcp add github`
  - Prerequisite: `gh` CLI installed

### 🎯 Skills
- [x] **error-investigate**: Create `.claude/skills/error-investigate.yaml`
  - Investigate errors by code (e.g., BRAIN-001)
  - Recent errors with domain/severity filtering
  - Uses [error_manager.py](core/error_manager.py) and [error_dispatcher.py](core/error_dispatcher.py)
- [x] **agent-status**: Create `.claude/skills/agent-status.yaml`
  - Quick status check for Soul, Senses, Brain, Hand agents
  - State, cycles info without full HUD startup
- [x] **migration-create**: Create `.claude/skills/migration-create.yaml`
  - Scaffold Supabase migrations with timestamp
  - Template with up/down blocks and rollback safety

### ⚡ Hooks
- [x] **Restore Black/Ruff formatting**: Activate from [hooks.json.bak](../.claude/hooks.json.bak)
  - PostToolUse: `python -m black {file}` for `*.py`
  - PostToolUse: `python -m ruff check {file} --fix` for `*.py`
  - Location: `.claude/settings.json` or parent
- [x] **Post-edit test runner**: Run pytest after file changes
  - Pattern: `agents/**/*.py` → `pytest tests/engine/agents/`
  - Pattern: `core/**/*.py` → `pytest tests/engine/core/`
- [x] **Pre-edit protection**: Block sensitive file edits
  - Pattern: `core/vault.py` → Warning about HARD_FLOOR_CENTS
  - Pattern: `.env` → Block with "use .env.example" message

### 🤖 Subagents
- [x] **trading-logic-reviewer**: Create `.claude/agents/trading-logic-reviewer.md`
  - Validates [brain/agent.py](agents/brain/agent.py) changes preserve safety rules
  - Checks: variance veto (0.25), confidence threshold (85%), EV accuracy
  - Triggers on: `agents/brain/*.py`, simulation logic, config changes
- [x] **security-auditor**: Create `.claude/agents/security-auditor.md`
  - Audits [auth.py](core/auth.py), [vault.py](core/vault.py), gateway
  - Checks: RSA-PSS integrity, credential storage, vault access controls
  - Triggers on: auth, vault, Hand agent, credential handling changes
- [x] **test-coverage-analyzer**: Create `.claude/agents/test-coverage-analyzer.md`
  - Identifies untested code paths after changes
  - Checks: new functions, edge cases, error paths, integration tests

### 🔌 Plugins
- [x] **pr-review-toolkit**: Install for comprehensive PR reviews
  - Install: `claude plugin add pr-review-toolkit`
  - Use with: `/pr-review` command

## Context

### Codebase Profile
- **Project**: Sentient Alpha Trading Engine v3.0
- **Type**: Python 3.12 async project with aiohttp
- **Architecture**: 4-Mega-Agent system (Soul, Senses, Brain, Hand)
- **Entry Point**: [main.py](main.py)
- **API**: HTTP on port 3002 ([http_api/routes.py](http_api/routes.py))
- **Database**: SQLite (ghost_memory.db), Supabase integration
- **Testing**: pytest in [../tests/engine/](../tests/engine/)
- **Formatting**: black + ruff configured

### Existing Automation
- **MCP Servers**: context7, supabase (configured in parent `.claude/mcp.json`)
- **Skills**: vault-status, simulate-trade, test-generator, health-check, run-app, sync-docs, git-handoff, inspect-signals
- **Hooks**: hooks.json.bak exists (black/ruff) but not active
- **Agents**: ux-dashboard-architect (for dashboard design)

### Critical Constants (from [config.py](config.py))
- `HARD_FLOOR_CENTS = 25500` ($255 minimum vault balance)
- `MAX_STAKE_CENTS = 7500` ($75 max per trade)
- `CONFIDENCE_THRESHOLD = 0.85` (85% minimum)
- `MAX_VARIANCE = 0.25` (veto threshold)

### Agent Architecture
| Agent | ID | Purpose |
|-------|-----|---------|
| SOUL | 1 | System, Memory & Evolution |
| SENSES | 2 | Surveillance & Signal Detection |
| BRAIN | 3 | Intelligence & Mathematical Verification |
| HAND | 4 | Precision Strike & Budget Sentinel |
| GATEWAY | 5 | API gateway |

## Implementation Priority

### High Impact (Do First) - Sub-tasks Created
1. **[AUTO-02a](./AUTO-02a.md)**: Restore Black/Ruff hooks - Already written, just needs activation
2. **[AUTO-02b](./AUTO-02b.md)**: trading-logic-reviewer subagent - Critical for Brain agent safety
3. **[AUTO-02c](./AUTO-02c.md)**: security-auditor subagent - Financial/security critical

### Medium Impact
4. error-investigate skill - Streamlines debugging workflow
5. Post-edit test runner hook - Catches issues early
6. Pre-edit protection hooks - Prevents accidents

### Lower Impact (Enhancement)
7. Playwright MCP - For UI testing
8. GitHub MCP - For issue/PR workflow
9. agent-status skill - Convenience
10. migration-create skill - Developer workflow

## Implementation Notes

### Files to Create
```
.claude/
├── skills/
│   ├── error-investigate.yaml      (NEW)
│   ├── agent-status.yaml           (NEW)
│   └── migration-create.yaml       (NEW)
├── agents/
│   ├── trading-logic-reviewer.md   (NEW)
│   ├── security-auditor.md         (NEW)
│   └── test-coverage-analyzer.md   (NEW)
└── settings.json                   (UPDATE - restore hooks)
```

### Hook Configuration Template
```json
{
  "hooks": {
    "PostToolUse": [
      {
        "pattern": "*.py",
        "command": "python -m black {file}",
        "name": "Format Python with Black"
      },
      {
        "pattern": "*.py",
        "command": "python -m ruff check {file} --fix",
        "name": "Lint Python with Ruff"
      },
      {
        "pattern": "agents/**/*.py",
        "command": "python -m pytest tests/engine/agents/ -v --tb=short",
        "name": "Run agent tests",
        "condition": "file_modified"
      }
    ],
    "PreToolUse": [
      {
        "pattern": "core/vault.py",
        "command": "echo 'WARNING: Editing vault.py - ensure HARD_FLOOR_CENTS preserved'",
        "name": "Warn before editing vault"
      }
    ]
  }
}
```

## Walkthrough

### Implementation Summary

All automation recommendations from AUTO-02 have been successfully implemented, combining with the previously completed AUTO-01 automation infrastructure.

### What Was Implemented

#### 1. MCP Servers ✓
- **Playwright MCP**: Added for HTTP API testing and dashboard UI automation
- **GitHub MCP**: Already available from AUTO-01 implementation

#### 2. Skills Created ✓

##### error-investigate.yaml
- **Location**: `.claude/skills/error-investigate.yaml`
- **Script**: `ai-env/skills/core-ops/scripts/error_investigate.py`
- **Purpose**: Investigate errors by code, domain, severity, or agent
- **Features**:
  - Error code lookup with detailed information
  - Recent error filtering by severity (CRITICAL, HIGH, MEDIUM, LOW, INFO)
  - Domain filtering (NETWORK, TRADING, INTELLIGENCE, DATA, AUTH, CONFIG, SYSTEM)
  - Color-coded severity display
  - Investigation steps per domain

##### agent-status.yaml
- **Location**: `.claude/skills/agent-status.yaml`
- **Script**: `ai-env/skills/core-ops/scripts/agent_status.py`
- **Purpose**: Quick status check for 4 Mega Agents
- **Features**:
  - Full status display (autopilot, health, queues)
  - Quick summary mode
  - Individual agent filtering
  - JSON output for scripting
  - Rich terminal output with colors

##### migration-create.yaml
- **Location**: `.claude/skills/migration-create.yaml`
- **Script**: `ai-env/skills/core-ops/scripts/migration_create.py`
- **Purpose**: Scaffold Supabase migrations with safety
- **Features**:
  - Auto-numbered migrations (001, 002, etc.)
  - Up/down migration templates
  - Rollback safety comments
  - RLS policy templates
  - Trigger templates for updated_at

#### 3. Hooks Added ✓

Updated `.claude/settings.local.json` with comprehensive hooks:

##### PostToolUse Hooks
- **Black formatting**: `python -m black {file}` for all `*.py`
- **Ruff linting**: `python -m ruff check {file} --fix` for all `*.py`
- **Agent tests**: Run `pytest tests/engine/agents/` on `engine/agents/**/*.py` changes
- **Core tests**: Run `pytest tests/engine/core/` on `engine/core/**/*.py` changes

##### PreToolUse Hooks
- **Vault.py warning**: Warn when editing vault.py about HARD_FLOOR_CENTS
- **.env protection**: Block direct edits to `.env` files

#### 4. Subagents Created ✓

##### test-coverage-analyzer.md (NEW)
- **Location**: `.claude/agents/test-coverage-analyzer.md`
- **Purpose**: Identify untested code paths after changes
- **Coverage Areas**:
  - Core trading logic (brain agent)
  - Vault & financial calculations
  - Authentication flows
  - Error handling paths
- **Output**: Coverage report with severity-based recommendations

##### trading-logic-reviewer.md (from AUTO-01)
- **Location**: `.claude/agents/trading-logic-reviewer.md`
- **Already implemented** in AUTO-01

##### security-auditor.md (from AUTO-01)
- **Location**: `.claude/agents/security-auditor.md`
- **Already implemented** in AUTO-01

#### 5. Plugins ✓
- **pr-review-toolkit**: Already available in system
- **Usage**: `skill: "pr-review-toolkit:review-pr"`

### File Structure

```
.claude/
├── skills/
│   ├── error-investigate.yaml       (NEW)
│   ├── agent-status.yaml            (NEW)
│   ├── migration-create.yaml        (NEW)
│   ├── simulate-trade.yaml          (from AUTO-01)
│   ├── vault-status.yaml            (from AUTO-01)
│   ├── health-check.yaml            (EXISTING)
│   ├── inspect-signals.yaml         (EXISTING)
│   ├── run-app.yaml                 (EXISTING)
│   ├── sync-docs.yaml               (EXISTING)
│   ├── git-handoff.yaml             (EXISTING)
│   └── test-generator.yaml          (EXISTING)
├── agents/
│   ├── test-coverage-analyzer.md    (NEW)
│   ├── trading-logic-reviewer.md    (from AUTO-01)
│   ├── security-auditor.md          (from AUTO-01)
│   └── ux-dashboard-architect.md    (EXISTING)
└── settings.local.json              (UPDATED - added hooks)

ai-env/skills/core-ops/scripts/
├── error_investigate.py             (NEW)
├── agent_status.py                  (NEW)
├── migration_create.py              (NEW)
├── simulate_trade.py                (from AUTO-01)
└── vault_status.py                  (from AUTO-01)
```

### Usage Examples

```bash
# Error investigation
/error-investigate NETWORK_TIMEOUT
/error-investigate recent --severity CRITICAL
/error-investigate recent --domain TRADING

# Agent status
/agent-status                    # Full status
/agent-status --quick            # Quick summary
/agent-status --agent BRAIN      # Specific agent
/agent-status --json             # JSON output

# Migration creation
/migration-create add_user_preferences
/migration-create create_trade_history_table
/migration-create add_position_tracking --author "developer"
```

### Pre-Commit Checklist (Combined AUTO-01 + AUTO-02)
- [ ] Run `trading-logic-reviewer` if Brain agent changed
- [ ] Run `security-auditor` if auth/vault/hand changed
- [ ] Run `test-coverage-analyzer` if new functions added
- [ ] Test with `/simulate-trade` if decision logic changed
- [ ] Verify `/vault-status` shows expected state
- [ ] Check `/agent-status` for system health
- [ ] Use `pr-review-toolkit:review-pr` before opening PR

### Integration Summary

**Total Automation Now Available:**
- **MCP Servers**: context7, supabase, github, playwright (4 total)
- **Skills**: 11 total (8 core + 3 new)
- **Subagents**: 4 total (1 existing + 3 implemented)
- **Hooks**: 6 active (Black, Ruff, agent tests, core tests, vault warning, .env block)

## Related
- Previous: [AUTO-01](./AUTO-01.md) (COMPLETED - 2026-01-29)
- Analysis: Fresh automation analysis via `/claude-automation-recommender`
- Parent config: [../.claude/mcp.json](../.claude/mcp.json)
- Hooks backup: [../.claude/hooks.json.bak](../.claude/hooks.json.bak)