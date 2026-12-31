#!/bin/bash
# Warning hook for vault.py edits
# Warns about critical safety constants

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')

# Only process vault.py
if [[ "$(basename "$FILE_PATH")" != "vault.py" ]]; then
    exit 0
fi

# Output warning as additionalContext
echo "{\"hookSpecificOutput\": {\"hookEventName\": \"PreToolUse\", \"additionalContext\": \"⚠️ WARNING: Editing vault.py - Critical safety constants: HARD_FLOOR_CENTS=25500 ($255), MAX_STAKE_CENTS=7500 ($75). Ensure these are preserved.\"}}"

exit 0
