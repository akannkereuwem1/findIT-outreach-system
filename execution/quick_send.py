"""
DEPRECATED - quick_send.py has been merged into main.py.

Use instead:
    python execution/main.py send --force --batch

The --force flag bypasses rate limits.
The --batch flag skips the confirmation prompt.

This file is kept only for backward compatibility and will print a redirect message.
"""

import sys
import subprocess
from pathlib import Path


def main():
    print("[DEPRECATED] quick_send.py is deprecated.")
    print("Use: python execution/main.py send --force --batch")
    print()
    print("Redirecting automatically...")
    print()

    # Forward to main.py send --force --batch
    main_script = Path(__file__).parent / "main.py"
    result = subprocess.run(
        [sys.executable, str(main_script), "send", "--force", "--batch"],
        cwd=Path(__file__).parent.parent,
    )
    sys.exit(result.returncode)


if __name__ == "__main__":
    main()

