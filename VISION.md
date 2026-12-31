# 🦅 Antigravity Swarm Vision

## 1. The Core Philosophy
The **Antigravity Swarm** is a hybrid intelligence system where:
-   **Antigravity (Strategy)**: Provides the "God Mode" oversight, rules, and workflows.
-   **Claude Code (Tactics)**: Provides the intelligent, autonomous execution capability.

## 2. The Strategic Layer (Antigravity)
This layer defines **WHAT** needs to happen and **WHY**.

### 📜 Constitution & Rules
-   **Global Law**: `GEMINI.md` (Root). The supreme project constitution. Applies to ALL agents.
    -   *Key Tenets*: Vault Supremacy, 2-Tier Integrity, Atomic Handoff.
-   **Workspace Rules**: `.agent/rules/*.md`. Context-specific constraints.
    -   *Example*: `swarm_constitution.md` (Defining the Swarm's specific operational mode).
-   **No Memory**: We do not use "memory files". We use **Rules** to enforce persistent behaviors.

### 🌊 Workflows
-   **Definitions**: `.agent/workflows/*.md`.
-   **Standard Operating Procedure**: `swarm.md` defines how to invoke the swarm.

## 3. The Tactical Layer (Claude Code)
This layer handles the **HOW**. It is a native implementation of Anthropic's best practices.

### 🤖 Native Agents (`.claude/agents/*.md`)
We use standard, native configuration files (Markdown with frontmatter).
-   **Architect** (`architect.md`): Plans file structures and interfaces.
-   **Tester** (`tester.md`): Writes failing tests (TDD).
-   **Implementer** (`implementer.md`): Writes code to pass tests.

### 🛠️ Skills (`.claude/skills/`)
Specialized capabilities exposed as tools.
-   **Location**: `.claude/skills/<skill-name>/SKILL.md`
-   **Usage**: Agents auto-discover these tools (e.g., `explain-code`).

### ⚓ Governance Hooks (`.claude/hooks/`)
Automated compliance checks.
-   **Config**: `.claude/settings.json`
-   **Action**: `auto_format.py` runs on `PostToolUse` to ensure code quality.

## 4. The Bridge (`scripts/swarm.py`)
The Orchestrator that binds Strategy to Tactics.
1.  **Read Strategy**: Loads `GEMINI.md` + `.agent/rules/*`.
2.  **Inject Context**: Appends these rules to the System Prompt.
3.  **Execute Tactics**: Spawns a native `claude` process with the specific Agent.

---
**Status**: ACTIVE & COMPLIANT
**Version**: 2.0 (Native Integration)
