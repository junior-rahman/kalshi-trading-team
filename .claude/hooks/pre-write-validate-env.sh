#!/bin/bash
# Pre-write hook to validate .env files before writing
# Ensures required variables are present and correctly formatted

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')
CONTENT=$(echo "$INPUT" | jq -r '.tool_input.content // empty' 2>/dev/null)

# Only process .env files
if [[ "$(basename "$FILE_PATH")" != ".env" ]] && [[ ! "$FILE_PATH" =~ \.env$ ]]; then
    exit 0
fi

# If no content provided, skip validation (can't validate what we can't see)
if [[ -z "$CONTENT" ]]; then
    exit 0
fi

ERRORS=()

# Required variables
REQUIRED_VARS=(
    "GHOST_API_KEY"
    "AUTH_PASSWORD"
    "IS_PRODUCTION"
)

# Optional but recommended variables
RECOMMENDED_VARS=(
    "KALSHI_DEMO_KEY_ID"
    "KALSHI_DEMO_PRIVATE_KEY"
    "SUPABASE_URL"
    "SUPABASE_KEY"
)

# Check required variables are present
for var in "${REQUIRED_VARS[@]}"; do
    if ! echo "$CONTENT" | grep -q "^${var}="; then
        ERRORS+=("Missing required variable: $var")
    fi
done

# Check recommended variables
for var in "${RECOMMENDED_VARS[@]}"; do
    if ! echo "$CONTENT" | grep -q "^${var}="; then
        ERRORS+=("Missing recommended variable: $var")
    fi
done

# Validate IS_PRODUCTION is "true" or "false"
if echo "$CONTENT" | grep -q "^IS_PRODUCTION="; then
    IS_PROD=$(echo "$CONTENT" | grep "^IS_PRODUCTION=" | cut -d'=' -f2)
    if [[ "$IS_PROD" != "true" ]] && [[ "$IS_PROD" != "false" ]]; then
        ERRORS+=("IS_PRODUCTION must be 'true' or 'false', found: $IS_PROD")
    fi
fi

# Validate private key format (if present)
if echo "$CONTENT" | grep -q "PRIVATE_KEY="; then
    if ! echo "$CONTENT" | grep -A5 "PRIVATE_KEY=" | grep -q "BEGIN.*PRIVATE KEY"; then
        ERRORS+=("PRIVATE_KEY should be in PEM format (-----BEGIN ... PRIVATE KEY-----)")
    fi
fi

# Validate URL formats
for url_var in "SUPABASE_URL" "FRONTEND_ORIGIN"; do
    if echo "$CONTENT" | grep -q "^${url_var}="; then
        URL_VALUE=$(echo "$CONTENT" | grep "^${url_var}=" | cut -d'=' -f2)
        if [[ -n "$URL_VALUE" ]] && [[ ! "$URL_VALUE" =~ ^https?:// ]]; then
            ERRORS+=("$url_var should be a valid URL (http:// or https://)")
        fi
    fi
done

# Check for empty critical values
for var in "${REQUIRED_VARS[@]}"; do
    if echo "$CONTENT" | grep -q "^${var}=$"; then
        ERRORS+=("$var is empty (should have a value)")
    fi
done

# Output warnings if any errors found
if [[ ${#ERRORS[@]} -gt 0 ]]; then
    ERROR_LIST=$(printf "\\n• %s" "${ERRORS[@]}")
    echo "{\"hookSpecificOutput\": {\"hookEventName\": \"PreToolUse\", \"additionalContext\": \"⚠️ .env File Validation Issues:$ERROR_LIST\\n\\nFix these issues before using the configuration.\"}}"
fi

exit 0
