"""
Check type annotation complexity against defined thresholds.

Annotations that exceed nesting depth or character length limits
must be replaced with a dataclass, TypedDict, or TypeAlias.

Usage:
    uv run python scripts/check_type_complexity.py src/
    uv run python scripts/check_type_complexity.py src/foo.py
"""

from __future__ import annotations

import ast
import sys
from dataclasses import dataclass
from pathlib import Path

MAX_NESTING_DEPTH: int = 2
MAX_TYPE_LENGTH: int = 40


@dataclass
class Violation:
    """A single type annotation complexity violation."""

    file_path: str
    line: int
    context: str
    annotation_text: str
    depth: int
    length: int
    suggestion: str


def compute_depth(node: ast.expr) -> int:
    """Return the nesting depth of a type annotation AST node."""
    if isinstance(node, ast.Subscript):
        return 1 + compute_depth(node.slice)
    if isinstance(node, ast.Tuple):
        if not node.elts:
            return 0
        return max(compute_depth(e) for e in node.elts)
    return 0


def suggest_fix(annotation_text: str, depth: int) -> str:
    """Return a concrete suggestion based on annotation shape."""
    has_dict = "dict" in annotation_text.lower()
    has_list = "list" in annotation_text.lower()
    dict_count = annotation_text.lower().count("dict")

    if has_dict and has_list:
        return (
            "Extract into a @dataclass with named fields"
        )
    if dict_count >= 2:
        return (
            "Use a TypedDict or @dataclass instead of"
            " nested dicts"
        )
    if depth <= MAX_NESTING_DEPTH:
        return "Define a TypeAlias to name this shape"
    return "Simplify with a @dataclass or TypeAlias"


def check_annotation(
    node: ast.expr,
    file_path: str,
    line: int,
    context: str,
) -> Violation | None:
    """Check one annotation node and return a Violation if it fails."""
    text = ast.unparse(node)
    depth = compute_depth(node)
    length = len(text)

    if depth > MAX_NESTING_DEPTH or length > MAX_TYPE_LENGTH:
        return Violation(
            file_path=file_path,
            line=line,
            context=context,
            annotation_text=text,
            depth=depth,
            length=length,
            suggestion=suggest_fix(text, depth),
        )
    return None


def check_file(filepath: str) -> list[Violation]:
    """Parse a Python file and return all annotation violations."""
    source = Path(filepath).read_text()
    try:
        tree = ast.parse(source, filename=filepath)
    except SyntaxError:
        return []

    violations: list[Violation] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.AnnAssign) and node.annotation:
            target = ast.unparse(node.target)
            v = check_annotation(
                node.annotation,
                filepath,
                node.lineno,
                f"variable '{target}'",
            )
            if v:
                violations.append(v)

        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            _check_function(node, filepath, violations)

    return violations


def _check_function(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    filepath: str,
    violations: list[Violation],
) -> None:
    """Check argument and return annotations on a function."""
    for arg in node.args.args + node.args.kwonlyargs:
        if arg.annotation:
            v = check_annotation(
                arg.annotation,
                filepath,
                arg.lineno,
                f"argument '{arg.arg}' in {node.name}()",
            )
            if v:
                violations.append(v)

    if node.returns:
        v = check_annotation(
            node.returns,
            filepath,
            node.lineno,
            f"return type of {node.name}()",
        )
        if v:
            violations.append(v)


def format_violation(v: Violation) -> str:
    """Format a violation for human-readable output."""
    lines = [
        f"  {v.file_path}:{v.line}  {v.context}",
        f"    annotation: {v.annotation_text}",
        f"    depth={v.depth}  length={v.length}",
        f"    -> {v.suggestion}",
    ]
    return "\n".join(lines)


def main() -> None:
    """Entry point: check files and exit non-zero on violations."""
    target = sys.argv[1] if len(sys.argv) > 1 else "src/"
    path = Path(target)

    if path.is_dir():
        files = sorted(path.rglob("*.py"))
    elif path.is_file():
        files = [path]
    else:
        print(f"Path not found: {target}", file=sys.stderr)
        sys.exit(1)

    all_violations: list[Violation] = []
    for f in files:
        all_violations.extend(check_file(str(f)))

    if all_violations:
        print("Type annotation complexity violations:")
        for v in all_violations:
            print(format_violation(v))
        print(f"\n{len(all_violations)} violation(s) found")
        sys.exit(1)
    else:
        count = len(files)
        print(f"OK — type annotations within thresholds ({count} file(s))")


if __name__ == "__main__":
    main()
