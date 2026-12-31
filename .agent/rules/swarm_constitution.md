# Swarm Constitution & Protocol

## 1. The Vision (Antigravity x Claude)
We are building a **self-correcting, autonomous coding swarm**.
-   **Strategic Layer**: Antigravity Workflows (`.agent/workflows`)
-   **Tactical Layer**: Native Claude Subagents (`.claude.json`)
-   **Governance**: Operational Hooks (`.claude/hooks`)

## 2. Claude Code Best Practices (Strict Adherence)
### Configuration
-   **Directory**: Always use `.claude/` for configuration, skills, and hooks.
-   **Context**: Maintain a concise `CLAUDE.md` in the project root.
-   **Native Agents**: Define subagents in `.claude.json` (not custom markdown files).

### Automation Protocols
-   **Headless**: Run with `--no-session-persistence` and `CI=true`.
-   **Input**: Pipe tasks via `stdin` for robustness.
-   **Autonomy**: Use `--dangerously-skip-permissions` only when necessary and safe.

## 3. The Swarm Architecture
### Orchestrator: `scripts/swarm.py`
-   **Role**: Spawns native Claude agents with overlaid Rules and Skills.
-   **Command**: `python scripts/swarm.py --agent <name> --task "<task>"`

### Agents (`.claude.json`)
-   **Architect**: Designs the plan.
-   **Tester**: Writes failing tests (TDD).
-   **Implementer**: Writes the code.

## 4. Operational Rules (from GEMINI.md)
1.  **Vault Supremacy**: Capital preservation is #1.
2.  **2-Tier Integrity**: Strict separation of Frontend/Backend.
3.  **Atomic Handoff**: Clean commits, no broken builds.

## 5. Skills (`.claude/skills`)
-   Custom scripts exposed as tools to the agents.
-   Managed via `.claude/skills/README.md`.

## 6. Workflow
1.  **Plan**: `antigravity` calls `swarm.py --agent architect`
2.  **Test**: `antigravity` calls `swarm.py --agent tester`
3.  **Code**: `antigravity` calls `swarm.py --agent implementer`
4.  **Verify**: Hook runs `auto_format.py` + `pytest`.
