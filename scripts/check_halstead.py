"""
Check Halstead effort and difficulty metrics against defined thresholds.

Usage:
    uv run python scripts/check_halstead.py src/
    uv run python scripts/check_halstead.py src/foo.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from radon.metrics import h_visit

# Thresholds

MAX_EFFORT: float = 50_000.0      # cognitive load to read/understand
MAX_DIFFICULTY: float = 30.0      # how hard it is to write/understand
MAX_BUGS: float = 0.4             # Halstead estimated defect density

def check_file(filepath: str) -> list[str]:
    """Return list of violation strings for a file, empty if all pass."""
    code = Path(filepath).read_text()
    failures: list[str] = []

    try:
        results = h_visit(code)
    except Exception as e:
        return [f"{filepath}: could not parse — {e}"]

    for func_name, h in results.functions:
        name = f"{filepath}::{func_name}" if func_name else filepath

        if h.effort > MAX_EFFORT:
            failures.append(
                f"  {name} — effort {h.effort:.0f} exceeds max {MAX_EFFORT:.0f}"
            )
        if h.difficulty > MAX_DIFFICULTY:
            failures.append(
                f"  {name} — difficulty {h.difficulty:.1f}"
                f" exceeds max {MAX_DIFFICULTY:.1f}"
            )
        if h.bugs > MAX_BUGS:
            failures.append(
                f"  {name} — estimated bugs {h.bugs:.2f} exceeds max {MAX_BUGS:.2f}"
            )

    return failures

def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else "src/"
    path = Path(target)

    if path.is_dir():
        files = list(path.rglob("*.py"))
    elif path.is_file():
        files = [path]
    else:
        print(f"Path not found: {target}", file=sys.stderr)
        sys.exit(1)

    all_failures: list[str] = []
    for f in files:
        all_failures.extend(check_file(str(f)))

    if all_failures:
        print(" Halstead violations:")
        for failure in all_failures:
            print(failure)
        sys.exit(1)
    else:
        print(f"OK — Halstead metrics within thresholds ({len(files)} file(s))")

if __name__ == "__main__":
    main()
