#!/bin/bash
# Pre-commit hook to detect secrets, API keys, and credentials
# Warns before committing sensitive information

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')
CONTENT=$(echo "$INPUT" | jq -r '.tool_input.content // empty' 2>/dev/null)

# Skip if no file path or content
if [[ -z "$FILE_PATH" ]]; then
    exit 0
fi

# Skip non-source files
if [[ ! "$FILE_PATH" =~ \.(py|js|ts|tsx|jsx|yaml|yml|json|env|md|sh|bash)$ ]]; then
    exit 0
fi

# Skip .env.example files (they're templates)
if [[ "$(basename "$FILE_PATH")" == ".env.example" ]]; then
    exit 0
fi

# Patterns to detect secrets
SECRETS_PATTERNS=(
    "API_KEY\s*=\s*['\"][^'\"]{20,}"           # API keys with 20+ chars
    "SECRET_KEY\s*=\s*['\"][^'\"]{20,}"        # Secret keys
    "PRIVATE_KEY\s*=\s*['\"][^'\"]{20,}"       # Private keys (non-PEM)
    "PASSWORD\s*=\s*['\"][^'\"]{8,}"           # Passwords with 8+ chars
    "TOKEN\s*=\s*['\"][^'\"]{20,}"             # Tokens
    "AUTH_TOKEN\s*=\s*['\"][^'\"]{20,}"        # Auth tokens
    "access_token\s*=\s*['\"][^'\"]{20,}"      # OAuth tokens
    "refresh_token\s*=\s*['\"][^'\"]{20,}"     # OAuth refresh tokens
    "-----BEGIN [A-Z]+ PRIVATE KEY-----"       # PEM format keys
    "sk-[a-zA-Z0-9]{32,}"                     # OpenAI API keys
    "ghp_[a-zA-Z0-9]{36}"                     # GitHub tokens
    "gho_[a-zA-Z0-9]{36}"                     # GitHub OAuth tokens
    "ghu_[a-zA-Z0-9]{36}"                     # GitHub user tokens
    "ghs_[a-zA-Z0-9]{36}"                     # GitHub server tokens
    "ghr_[a-zA-Z0-9]{36}"                     # GitHub refresh tokens
    "xox[baprs]-[0-9]{12}-[0-9]{12}-[0-9]{12}-[a-zA-Z0-9]{32}"  # Slack tokens
    "AKIA[0-9A-Z]{16}"                        # AWS access keys
    "AIza[0-9A-Za-z\\-_]{35}"                # Google API keys
)

# Function to check content for secrets
check_for_secrets() {
    local content="$1"
    local file="$2"
    local found_secrets=()

    for pattern in "${SECRETS_PATTERNS[@]}"; do
        if echo "$content" | grep -qE "$pattern"; then
            found_secrets+=("$(echo "$content" | grep -oE "$pattern" | head -1)")
        fi
    done

    if [[ ${#found_secrets[@]} -gt 0 ]]; then
        echo "{\"hookSpecificOutput\": {\"hookEventName\": \"PreToolUse\", \"additionalContext\": \"⚠️ WARNING: Potential secrets detected in $file\\n\\nFound pattern matches that look like sensitive data:\\n${found_secrets[0]}\\n\\nPlease:\\n1. Remove the secret from the file\\n2. Use environment variables instead\\n3. Add file to .gitignore if it's a config file\\n\\nIf this is a false positive (e.g., documentation), you may proceed.\"}}"
        return 1
    fi

    return 0
}

# If we have content (from Write tool), check it directly
if [[ -n "$CONTENT" ]]; then
    check_for_secrets "$CONTENT" "$FILE_PATH"
    exit $?
fi

# Otherwise, read the file and check
if [[ -f "$FILE_PATH" ]]; then
    FILE_CONTENT=$(cat "$FILE_PATH")
    check_for_secrets "$FILE_CONTENT" "$FILE_PATH"
    exit $?
fi

exit 0
