#!/bin/bash
# Format Python files after Write/Edit
# Runs black and ruff on the modified file

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')

# Only process Python files
if [[ "$FILE_PATH" != *.py ]]; then
    exit 0
fi

# Check if file exists
if [[ ! -f "$FILE_PATH" ]]; then
    exit 0
fi

# Run formatters
python -m black "$FILE_PATH" 2>/dev/null
python -m ruff check "$FILE_PATH" --fix 2>/dev/null

exit 0
