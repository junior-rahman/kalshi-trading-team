# name: debug-issue
# description: Systematic debugging workflow for issues
# model: claude-sonnet-4-5-20250929

Debug the following issue systematically:

Steps:
1. Gather context - read relevant files and logs
2. Identify potential causes
3. Form hypotheses about the root cause
4. Design experiments to test hypotheses
5. Implement minimal fix
6. Verify the fix works
7. Check for related issues

Issue: $ARGUMENTS
