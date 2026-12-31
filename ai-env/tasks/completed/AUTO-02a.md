---
id: AUTO-02a
title: "AUTO-02 Sub-task: Restore Black/Ruff Formatting Hooks"
parent: AUTO-02
status: COMPLETED
created_by: claude-automation-recommender
assigned_to: claude-4-7
created_at: 2026-02-05T22:30:00Z
completed_at: 2026-02-05T23:45:00Z
---

## Objective
Restore and activate the black/ruff formatting hooks from the backup file.

## Acceptance Criteria
- [x] Copy hooks from [hooks.json.bak](../.claude/hooks.json.bak) to active config
- [x] Activate PostToolUse hook: `python -m black {file}` for `*.py`
- [x] Activate PostToolUse hook: `python -m ruff check {file} --fix` for `*.py`
- [x] Added agent and core test runner hooks
- [x] Added vault.py warning and .env protection hooks
- [x] Target: `.claude/settings.local.json`

## Context
Backup exists at `../.claude/hooks.json.bak` with black/ruff configuration. Need to activate in `.claude/settings.json` (engine directory) or parent `../.claude/settings.json`.

## Implementation
Target file: `.claude/settings.json`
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
      }
    ]
  }
}
```

## Related
- Parent: [AUTO-02](./AUTO-02.md)
- Backup: [../.claude/hooks.json.bak](../.claude/hooks.json.bak)
