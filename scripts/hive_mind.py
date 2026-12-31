import subprocess
import sys
import os
import re

def run_claude(prompt, verbose=False):
    """
    Runs Claude Code with the given prompt in a non-interactive 'CI' mode.
    Outputs the response to stdout.
    """
    # Environment variables to force non-interactive behavior
    env = os.environ.copy()
    env["CI"] = "true"
    env["TERM"] = "xterm-256color"
    # env["FORCE_COLOR"] = "1" # Optional: keep colors
    
    cmd = [
        "claude",
        "--dangerously-skip-permissions",
        prompt
    ]
    
    if verbose:
        print(f"Running: {' '.join(cmd)}")
    
    try:
        # Run process and capture output
        # Shell=True might be needed on Windows to find 'claude' command if it's a batch file
        result = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            shell=True # Necessary on Windows for resolving 'claude' command correctly
        )
        
        # Filter deprecation warnings and other noise
        output = result.stdout
        
        # Remove the [DEP0190] warning block if present (it's multiline)
        # It usually looks like starts with (node:...) [DEP0190] ... (Use `node ...` to show where...)
        
        # A simple heuristic: Keep lines that don't look like node warnings
        clean_lines = []
        for line in output.splitlines():
             if "[DEP0190]" in line: continue
             if "DeprecationWarning:" in line: continue
             if "Use `node --trace-deprecation" in line: continue
             if "escaped, only concatenated" in line: continue
             clean_lines.append(line)
             
        final_output = "\n".join(clean_lines).strip()
        
        if result.returncode != 0:
            print(f"Error (Code {result.returncode}):")
            print(result.stderr)
        
        print(final_output)
        return result.returncode

    except Exception as e:
        print(f"Execution Error: {e}")
        return 1

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python hive_mind.py <prompt> OR python hive_mind.py --file <path>")
        sys.exit(1)
    
    if sys.argv[1] == "--file":
        if len(sys.argv) < 3:
            print("Error: --file requires a path")
            sys.exit(1)
        try:
            with open(sys.argv[2], "r", encoding="utf-8") as f:
                prompt = f.read()
        except Exception as e:
            print(f"Error reading file: {e}")
            sys.exit(1)
    else:
        prompt = sys.argv[1]

    sys.exit(run_claude(prompt))
