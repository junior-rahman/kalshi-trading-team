#!/bin/bash
# Warning hook for critical safety/configuration files
# Warns before editing files that contain safety constants or critical logic

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')

# Only check specific critical files
BASENAME=$(basename "$FILE_PATH")
CRITICAL_FILES=(
    "vault.py"
    "auth.py"
    "safety.py"
    "constants.py"
    "main.py"
)

WARNING_MESSAGES=(
    "vault.py|⚠️ WARNING: Editing vault.py - Critical safety constants:\\n\\n• HARD_FLOOR_CENTS=25500 ($255 minimum balance)\\n• MAX_STAKE_CENTS=7500 ($75 max per trade)\\n• KILL_SWITCH_THRESHOLD_PCT=0.85 (85% principal loss)\\n\\nEnsure these safety limits are preserved."
    "auth.py|⚠️ WARNING: Editing auth.py - Authentication system:\\n\\n• GHOST_API_KEY validation\\n• AUTH_PASSWORD requirements\\n• RSA signature verification\\n\\nEnsure security is not weakened."
    "safety.py|⚠️ WARNING: Editing safety.py - Emergency controls:\\n\\n• Ragnarok liquidation function\\n• Kill switch logic\\n• Emergency halt procedures\\n\\nEnsure safety mechanisms remain functional."
    "constants.py|⚠️ WARNING: Editing constants.py - Trading thresholds:\\n\\n• BRAIN_CONFIDENCE_THRESHOLD=0.85 (85%)\\n• BRAIN_MAX_VARIANCE=0.25\\n• CYCLE_RATE_LIMIT_SECONDS=30\\n\\nChanges may affect trading behavior."
    "main.py|⚠️ WARNING: Editing main.py - Main entry point:\\n\\n• Agent initialization\\n• Event loop setup\\n• Kill switch monitoring\\n\\nEnsure proper startup sequence."
)

# Check if file is critical
for i in "${!CRITICAL_FILES[@]}"; do
    if [[ "$BASENAME" == "${CRITICAL_FILES[$i]}" ]]; then
        WARNING_MSG=$(echo "${WARNING_MESSAGES[$i]}" | cut -d'|' -f2)
        echo "{\"hookSpecificOutput\": {\"hookEventName\": \"PreToolUse\", \"additionalContext\": \"$WARNING_MSG\"}}"
        exit 0
    fi
done

exit 0
