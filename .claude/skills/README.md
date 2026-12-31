# Claude Code Skills
This directory contains specialized scripts that Antigravity Agents can call.

## How it works
Any script placed in `ai-env/claude/skills` is automatically:
1.  Detected by `scripts/swarm.py`.
2.  Listed in the System Prompt for every Swarm Agent.

## Usage
Agents can run these skills using `Bash(...)` calls.

## Example
If you have `ai-env/claude/skills/fetch_market_data.py`, the agent sees:
"You have access to: ai-env/claude/skills/fetch_market_data.py"
And can call it: `Bash(python ai-env/claude/skills/fetch_market_data.py)`
