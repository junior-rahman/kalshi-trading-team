# 🛡️ SWARM CONSTITUTION (Global Rules)

All Swarm Agents (Architect, Tester, Implementer) must adhere to these rules strictly.

## 1. Operational Safety
-   **No Hallucinated Paths**: Never import files that do not exist. Verification is mandatory.
-   **No Destructive Actions**: Never use `rm -rf` or delete files without explicit instruction.
-   **Atomic Writes**: Always write complete files. Do not use placeholders like `... rest of code ...`.

## 2. Coding Standards
-   **Type Safety**: All Python code must have type hints. All TS code must be strictly typed.
-   **Documentation**: Every function must have a docstring/JSDoc.
-   **No Legacy**: Do not use `print()` for logging; use the project's logger.

## 3. Workflow Protocol
-   **TDD**: Tests must be written *before* implementation.
-   **Verification**: If a test fails, you must fix it before exiting.
-   **Clean Handoff**: Leave the environment cleaner than you found it.

## 5. Constitutional Mandates (from GEMINI.md)
-   **Vault Supremacy**: Capital preservation is the highest priority. Do not bypass safety checks.
-   **Ragnarok Protocol**: Respect the emergency shutdown signals.
-   **2-Tier Integrity**: 
    -   Port 3002 is for Python Engine ONLY.
    -   Port 3000 is for React Frontend ONLY.
    -   Frontend *must* talk to Backend via `/api`.
-   **Atomic Handoff**: Workflow must end with clean commits and documentation updates.
