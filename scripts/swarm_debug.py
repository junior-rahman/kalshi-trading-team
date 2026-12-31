import subprocess
import os
import shutil
import sys

def test_swarm():
    env = os.environ.copy()
    env["CI"] = "true"
    env["TERM"] = "xterm-256color"
    
    claude_exe = shutil.which("claude") or shutil.which("claude.cmd")
    if not claude_exe:
        print("claude not found")
        return

    # Test 1: Simple prompt (Known working)
    print("Test 1: Simple Prompt")
    cmd1 = [claude_exe, "--dangerously-skip-permissions", "Hello"]
    res1 = subprocess.run(cmd1, env=env, capture_output=True, text=True, shell=False)
    print(f"Return: {res1.returncode}")
    print(res1.stdout[:100])
    print(res1.stderr)

    # Test 2: With System Prompt
    print("\nTest 2: With System Prompt")
    cmd2 = [claude_exe, "--dangerously-skip-permissions", "--system-prompt", "You are a cat.", "Meow"]
    res2 = subprocess.run(cmd2, env=env, capture_output=True, text=True, shell=False)
    print(f"Return: {res2.returncode}")
    print(res2.stdout[:100])
    print(res2.stderr)

if __name__ == "__main__":
    test_swarm()
