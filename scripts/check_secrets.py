"""
Check for hardcoded secrets by comparing a detect-secrets scan against the baseline.

Usage:
    uv run python scripts/check_secrets.py src/
    uv run python scripts/check_secrets.py src/foo.py
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import TypedDict

BASELINE_PATH = Path(".secrets.baseline")


class SecretFinding(TypedDict):
    """A single secret finding from detect-secrets scan."""

    hashed_secret: str
    line_number: str
    type: str


type ScanResults = dict[str, list[SecretFinding]]

def load_baseline() -> dict[str, list[str]]:
    """Load reviewed secret hashes from the baseline file.

    Returns a mapping of filename to list of hashed secrets that have been
    reviewed and accepted as false positives.
    """
    if not BASELINE_PATH.exists():
        return {}

    data = json.loads(BASELINE_PATH.read_text())
    results: dict[str, list[str]] = {}
    for filepath, secrets in data.get("results", {}).items():
        results[filepath] = [s["hashed_secret"] for s in secrets]
    return results


def scan_target(target: str) -> ScanResults:
    """Run detect-secrets scan on the target and return results."""
    cmd = ["uv", "run", "detect-secrets", "scan", target]
    result = subprocess.run(cmd, capture_output=True, text=True)  # noqa: S603 — trusted CLI tool, not user input

    if result.returncode != 0:
        print(f"detect-secrets scan failed: {result.stderr}", file=sys.stderr)
        sys.exit(1)

    data = json.loads(result.stdout)
    results: ScanResults = data.get("results", {})
    return results


def find_new_secrets(
    scan_results: ScanResults,
    baseline: dict[str, list[str]],
) -> list[str]:
    """Compare scan results against baseline; return descriptions of new secrets."""
    new_secrets: list[str] = []
    for filepath, secrets in scan_results.items():
        baseline_hashes = set(baseline.get(filepath, []))
        for secret in secrets:
            if secret["hashed_secret"] not in baseline_hashes:
                line = secret.get("line_number", "?")
                stype = secret.get("type", "unknown")
                new_secrets.append(f"  {filepath}:{line} — {stype}")
    return new_secrets


def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else "src/"
    path = Path(target)

    if not path.exists():
        print(f"Path not found: {target}", file=sys.stderr)
        sys.exit(1)

    baseline = load_baseline()
    scan_results = scan_target(target)
    new_secrets = find_new_secrets(scan_results, baseline)

    if new_secrets:
        print("New secrets detected (not in .secrets.baseline):")
        for secret in new_secrets:
            print(secret)
        print()
        print("If these are false positives, update the baseline:")
        print("  uv run detect-secrets scan src/ > .secrets.baseline")
        sys.exit(1)

    file_count = 1 if path.is_file() else len(list(path.rglob("*.py")))
    print(f"OK — no new secrets found ({file_count} file(s))")


if __name__ == "__main__":
    main()
