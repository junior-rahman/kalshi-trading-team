#!/bin/bash
# Post-edit hook to run relevant tests after Python file changes
# Runs tests asynchronously and reports results

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')

# Only process Python files
if [[ ! "$FILE_PATH" =~ \.py$ ]]; then
    exit 0
fi

# Check if file exists
if [[ ! -f "$FILE_PATH" ]]; then
    exit 0
fi

# Determine which tests to run based on file path
TEST_FILE=""

if [[ "$FILE_PATH" =~ /agents/brain/ ]]; then
    TEST_FILE="tests/engine/agents/test_brain_unit.py"
elif [[ "$FILE_PATH" =~ /agents/hand/ ]]; then
    TEST_FILE="tests/engine/agents/test_hand_unit.py"
elif [[ "$FILE_PATH" =~ /agents/senses/ ]]; then
    TEST_FILE="tests/engine/agents/test_senses_unit.py"
elif [[ "$FILE_PATH" =~ /agents/soul/ ]]; then
    TEST_FILE="tests/engine/agents/test_soul_unit.py"
elif [[ "$FILE_PATH" =~ /core/auth\.py$ ]]; then
    TEST_FILE="tests/engine/core/test_auth_unit.py"
elif [[ "$FILE_PATH" =~ /core/vault\.py$ ]]; then
    TEST_FILE="tests/engine/core/test_vault_unit.py"
elif [[ "$FILE_PATH" =~ /core/network\.py$ ]]; then
    TEST_FILE="tests/engine/core/test_network_latency.py"
elif [[ "$FILE_PATH" =~ /core/safety\.py$ ]]; then
    TEST_FILE="tests/engine/safety/test_safety_unit.py"
elif [[ "$FILE_PATH" =~ /core/constants\.py$ ]]; then
    TEST_FILE="tests/engine/safety/test_safety_unit.py"
fi

# If no specific test found, run smoke tests
if [[ -z "$TEST_FILE" ]]; then
    TEST_FILE="tests/engine/safety/test_safety_unit.py"
fi

# Check if test file exists
if [[ ! -f "$TEST_FILE" ]]; then
    # Fallback to safety tests if specific test doesn't exist
    TEST_FILE="tests/engine/safety/test_safety_unit.py"
    if [[ ! -f "$TEST_FILE" ]]; then
        exit 0  # No tests available
    fi
fi

# Run tests asynchronously in background
(
    cd "$(git rev-parse --show-toplevel 2>/dev/null)" || cd ..
    OUTPUT=$(pytest "$TEST_FILE" -v --tb=short 2>&1)
    EXIT_CODE=$?

    # Extract test results
    PASSED=$(echo "$OUTPUT" | grep -oP '\d+ passed' || echo "")
    FAILED=$(echo "$OUTPUT" | grep -oP '\d+ failed' || echo "")

    # Prepare message
    if [[ $EXIT_CODE -eq 0 ]]; then
        MSG="✅ Tests passed: $TEST_FILE"
        if [[ -n "$PASSED" ]]; then
            MSG="$MSG ($PASSED)"
        fi
    else
        MSG="❌ Tests failed: $TEST_FILE"
        if [[ -n "$FAILED" ]]; then
            MSG="$MSG ($FAILED)"
        fi
    fi

    # Output as system message
    echo "{\"systemMessage\": \"$MSG\"}"

) &

exit 0
