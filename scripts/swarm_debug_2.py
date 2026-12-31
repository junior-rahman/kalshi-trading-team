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

    # Test 3: System Prompt + Stdin
    print("Test 3: System Prompt + Stdin")
    cmd3 = [claude_exe, "--dangerously-skip-permissions", "--system-prompt", "You are a cat."]
    
    # We pass the prompt via input=...
    res3 = subprocess.run(
        cmd3, 
        env=env, 
        input="Meow via Stdin", 
        capture_output=True, 
        text=True, 
        shell=False,
        encoding='utf-8',
        errors='replace'
    )
    print(f"Return: {res3.returncode}")
    print(res3.stdout[:200])
    print(res3.stderr)

if __name__ == "__main__":
    test_swarm()
