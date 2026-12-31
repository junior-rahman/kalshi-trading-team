# Antigravity Memory: Claude Code Automation

## Overview
I have learned how to fully automate **Claude Code** (the CLI tool) using a "Headless" approach.

## The Mechanism (`scripts/hive_mind.py` / `scripts/swarm.py`)
-   **Problem**: Claude Code is interactive and blocks automation.
-   **Solution**: Run it as a subprocess with `CI=true` and `TERM=xterm-256color`.
-   **Input**: Pass the prompt/task via `stdin` (Standard Input).
-   **Output**: Capture `stdout` and strip ANSI codes if necessary.

## The Swarm
I can now spawn multiple specialized agents:
1.  **Architect**: For planning.
2.  **Tester**: For TDD.
3.  **Implementer**: For coding.

## Key Files
-   `scripts/swarm.py`: The orchestrator.
-   `ai-env/personas/`: The system prompts.
-   `.agent/workflows/swarm.md`: The persistent workflow definition.
