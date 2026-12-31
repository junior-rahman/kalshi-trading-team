#!/bin/bash
# Run tests asynchronously after Python file changes
# Reports results via systemMessage on completion

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')

# Determine test target based on file path
if [[ "$FILE_PATH" == *"/agents/"* ]]; then
    # Extract agent name (soul, senses, brain, hand)
    AGENT=$(echo "$FILE_PATH" | grep -oP 'agents/\K[^/]+' || echo "")
    if [[ -n "$AGENT" ]]; then
        TEST_TARGET="tests/engine/agents/test_${AGENT}_unit.py"
    else
        TEST_TARGET="tests/engine/agents/"
    fi
elif [[ "$FILE_PATH" == *"/core/"* ]]; then
    # Extract core module name
    MODULE=$(basename "$FILE_PATH" .py)
    if [[ -f "tests/engine/core/test_${MODULE}_unit.py" ]]; then
        TEST_TARGET="tests/engine/core/test_${MODULE}_unit.py"
    else
        TEST_TARGET="tests/engine/core/"
    fi
else
    # Default: run quick smoke tests only
    TEST_TARGET="tests/engine/test_smoke.py"
fi

# Run tests and capture result
RESULT=$(cd tests/engine && python -m pytest "$TEST_TARGET" -v --tb=short 2>&1)
EXIT_CODE=$?

# Return result via systemMessage
if [[ $EXIT_CODE -eq 0 ]]; then
    echo "{\"systemMessage\": \"✓ Tests passed: $TEST_TARGET\"}"
else
    echo "{\"systemMessage\": \"✗ Tests failed ($TEST_TARGET):\n$(echo "$RESULT" | tail -20)\"}"
fi

exit 0
