#!/usr/bin/env python3
"""
Fix Windows Console UTF-8 Encoding for Rich Library

On Windows, the console may use cp1252 encoding which cannot display
emojis (✅, ❌, ⚠️) used by the Rich library. This script applies the fix.
"""

import argparse
import os
import sys
from pathlib import Path


# ANSI color codes for terminal output
class Colors:
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    RESET = "\033[0m"


def print_success(msg: str):
    print(f"{Colors.GREEN}✓{Colors.RESET} {msg}")


def print_error(msg: str):
    print(f"{Colors.RED}✗{Colors.RESET} {msg}")


def print_warning(msg: str):
    print(f"{Colors.YELLOW}⚠{Colors.RESET} {msg}")


def print_info(msg: str):
    print(f"{Colors.BLUE}ℹ{Colors.RESET} {msg}")


def check_fix_applied(display_py_path: Path) -> bool:
    """Check if the UTF-8 fix is already applied to display.py"""
    if not display_py_path.exists():
        return False

    content = display_py_path.read_text()

    # Check for the fix pattern
    fix_patterns = [
        "sys.stdout.reconfigure(encoding=\"utf-8\"",
        "sys.stderr.reconfigure(encoding=\"utf-8\"",
    ]

    return any(pattern in content for pattern in fix_patterns)


def apply_fix(display_py_path: Path) -> bool:
    """Apply the UTF-8 fix to display.py"""
    if not display_py_path.exists():
        print_error(f"File not found: {display_py_path}")
        return False

    content = display_py_path.read_text()

    # Check if fix is already applied
    if check_fix_applied(display_py_path):
        print_info("Fix already applied. No changes needed.")
        return True

    # Find the location to insert the fix (after imports, before Console initialization)
    # Look for "console = Console" or similar patterns
    import_section_end = content.find("\n\n# Initialize")
    if import_section_end == -1:
        import_section_end = content.find("\n\nconsole = Console")
        if import_section_end == -1:
            import_section_end = content.find("\n\nfrom rich")

    if import_section_end == -1:
        print_warning("Could not find insertion point. Please add fix manually.")
        print_info("\nThe fix should be added after imports, before Console initialization:")
        print("""
if sys.platform == "win32":
    import locale
    if sys.stdout.encoding != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if sys.stderr.encoding != "utf-8":
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
""")
        return False

    # Prepare the fix code
    fix_code = '''
# Windows UTF-8 console fix for Rich emojis
if sys.platform == "win32":
    import locale
    if sys.stdout.encoding != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if sys.stderr.encoding != "utf-8":
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

'''

    # Insert the fix
    new_content = content[:import_section_end + 2] + fix_code + content[import_section_end + 2:]

    # Write back
    display_py_path.write_text(new_content)
    print_success(f"Fix applied to {display_py_path}")
    return True


def verify_fix() -> bool:
    """Verify that the console supports UTF-8"""
    print_info("Verifying console UTF-8 support...")

    try:
        # Test emoji display
        print("✅ Test emoji")
        print("❌ Test emoji")
        print("⚠️ Test emoji")
        print_success("Console supports UTF-8 emojis!")
        return True
    except UnicodeEncodeError:
        print_error("Console does not support UTF-8. Fix may not work in current terminal.")
        print_info("Restart your terminal after applying the fix.")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Fix Windows console UTF-8 encoding for Rich library"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check if fix is applied"
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply the fix automatically"
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify emoji display works"
    )
    parser.add_argument(
        "--file",
        type=str,
        default="engine/core/display.py",
        help="Path to display.py (default: engine/core/display.py)"
    )

    args = parser.parse_args()

    # Determine display.py path
    display_py_path = Path(args.file)

    # Check if on Windows
    if sys.platform != "win32":
        print_info("This fix is only needed on Windows. Current platform: " + sys.platform)
        print("✅ Skipping (not on Windows)")
        return 0

    if args.check:
        if check_fix_applied(display_py_path):
            print_success("UTF-8 fix is applied")
            return 0
        else:
            print_warning("UTF-8 fix is NOT applied")
            return 1

    if args.verify:
        return 0 if verify_fix() else 1

    if args.apply:
        result = apply_fix(display_py_path)
        if result:
            print_info("Please restart your terminal for changes to take effect.")
        return 0 if result else 1

    # Default: check and apply if needed
    print_info(f"Checking {display_py_path}...")
    if check_fix_applied(display_py_path):
        print_success("UTF-8 fix already applied")
        return 0
    else:
        print_info("Applying UTF-8 fix...")
        return 0 if apply_fix(display_py_path) else 1


if __name__ == "__main__":
    sys.exit(main())
