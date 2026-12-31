import subprocess
import os
import shutil

def run_formatters():
    print("🧹 [Hook] Running Auto-Formatters...")
    
    # Python: Black
    if shutil.which("black"):
        try:
            # Format engine directory quietly
            subprocess.run(["black", "engine", "--quiet"], check=False)
        except:
            pass
            
    # JS/TS: Prettier
    if shutil.which("npx"):
        try:
             # Fast format on staged/modified files would be better, but for now just src
             # Or maybe we rely on the agent? No, hook is safer.
             # Just trying to format the frontend src
             if os.path.exists("frontend/src"):
                subprocess.run(["npx", "--yes", "prettier", "--write", "frontend/src"], shell=True, check=False)
        except:
            pass

if __name__ == "__main__":
    run_formatters()
