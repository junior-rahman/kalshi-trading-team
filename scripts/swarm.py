import argparse
import os
import subprocess
import sys
import shutil
import glob

# Configuration
# Configuration
SKILLS_DIR = os.path.join(".claude", "skills")
HOOKS_PRE_DIR = os.path.join(".claude", "hooks", "pre-run")
HOOKS_POST_DIR = os.path.join(".claude", "hooks", "post-run")

def run_claude_agent(agent_name, task, system_prompt_supplement, verbose=False):
    # Same logic as before, but ensure persona_content includes skills
    env = os.environ.copy()
    env["CI"] = "true"
    env["TERM"] = "xterm-256color"
    
    claude_exe = shutil.which("claude") or shutil.which("claude.cmd")
    if not claude_exe:
        print("❌ Error: 'claude' executable not found.")
        return False
    
    # Use native --agent flag
    cmd = [
        claude_exe,
        "--dangerously-skip-permissions",
        "--no-session-persistence",
        "--agent", agent_name,
        "--append-system-prompt", system_prompt_supplement
        # task is passed via stdin
    ]
    
    if verbose:
        print(f"🐝 Swarm Agent spawning: {claude_exe} --agent {agent_name} ...")
    
    try:
        # Run process safely without shell=True
        result = subprocess.run(
            cmd,
            env=env,
            input=task, # Pass task via stdin
            capture_output=True,
            text=True,
            shell=False, # CRITICAL: Prevents string interpolation issues
            encoding='utf-8',
            errors='replace',
            timeout=300 # 5 Minute Timeout
        )
        
        # Output handling
        if result.returncode == 0:
            print(f"✅ Agent completed task.")
            print(result.stdout)
            return True
        else:
            print(f"❌ Agent failed (Code {result.returncode})")
            print(result.stderr)
            return False

    except subprocess.TimeoutExpired:
        print("⏰ Error: Agent timed out after 5 minutes.")
        return False
    except Exception as e:
        print(f"Execution Error: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Antigravity Swarm Orchestrator")
    parser.add_argument("--agent", required=True, help="Agent name (defined in claude.json)")
    parser.add_argument("--task", required=True, help="Task description")
    parser.add_argument("--verbose", action="store_true", help="Show debug output")
    args = parser.parse_args()
    
    # 1. Load Rules
    rules_content = ""
    
    # 1a. Global Constitution (GEMINI.md)
    gemini_path = "GEMINI.md"
    if os.path.exists(gemini_path):
        with open(gemini_path, "r", encoding="utf-8") as f:
            rules_content += "\n\n" + f.read()
    else:
        print("⚠️ Warning: GEMINI.md (Global Constitution) not found in root.")

    # 1b. Workspace Rules (.agent/rules/*.md)
    rules_dir = os.path.join(".agent", "rules")
    if os.path.exists(rules_dir):
        rule_files = glob.glob(os.path.join(rules_dir, "*.md"))
        for rf in rule_files:
            try:
                with open(rf, "r", encoding="utf-8") as f:
                    rules_content += "\n\n" + f.read()
            except Exception as e:
                print(f"⚠️ Warning: Could not read rule file {rf}: {e}")
    else:
        print("⚠️ Warning: .agent/rules/ directory not found.")

    # 2. Construct System Prompt Supplement
    # We only append Rules. Skills are now NATIVE (.claude/skills)
    system_prompt_supplement = rules_content
    
    # 3. Run Agent
    print(f"🤖 Initializing Native Agent: {args.agent.upper()}")
    success = run_claude_agent(args.agent, args.task, system_prompt_supplement, args.verbose)
    
    if not success: sys.exit(1)

if __name__ == "__main__":
    main()
