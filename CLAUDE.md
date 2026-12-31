# Commands
- **Test Backend**: `pytest tests/`
- **Test Frontend**: `npm test` (in frontend/)
- **Lint**: `black engine/`
- **Build**: `npm run build` (in frontend/)

# Code Style
- **Python**: PEP 8, Typed (MyPy), Docstrings (Google Style).
- **TypeScript**: Strict mode, Functional Components, JSDoc.
- **Imports**: Absolute imports preferred.

# Workflow
- **TDD**: Write tests first (Red-Green-Refactor).
- **Atomic**: One task per commit.
- **Safety**: Verify `engine/core/safety.py` constraints.
