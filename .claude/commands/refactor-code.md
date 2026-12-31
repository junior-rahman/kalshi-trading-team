# name: refactor-code
# description: Safe refactoring with tests verification
# model: claude-sonnet-4-5-20250929

Refactor the specified code safely:

Process:
1. Read and understand the current implementation
2. Identify existing tests
3. Run tests to establish baseline
4. Make incremental refactoring changes
5. Run tests after each change
6. Ensure no behavioral changes (unless specified)
7. Document any API changes

Refactoring priorities:
- Improve readability
- Reduce complexity
- Eliminate duplication
- Improve testability

Target: $ARGUMENTS
