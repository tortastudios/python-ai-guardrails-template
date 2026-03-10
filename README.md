# Python AI Guardrails Starter Template

AI coding assistants produce code faster than humans can review it. The only
scalable solution is automated guardrails.

This template enforces engineering discipline on every edit — whether the author
is a human or a machine. Clone it, start building, and let the automation
enforce quality at the speed AI generates code.

Designed for AI-assisted development environments: Claude Code, Cursor, Copilot,
or any workflow where an LLM writes the code and a human steers direction.

## Why this exists

The development model has changed.

The old model:

1. Human writes code
2. Human reviews code
3. Human maintains code

The new model:

1. AI writes code
2. Human steers direction
3. **Automation enforces quality**

Step 3 is the gap. Most teams fill it with manual code review. That worked when
humans wrote at human speed. It does not work when an AI generates hundreds of
lines per minute.

Code generated without constraints is fragile. Functions without type hints
introduce silent bugs during refactoring. Untested code breaks without warning.
Long, complex functions resist comprehension — by humans and by the AI itself on
its next pass.

This is not a model-specific problem. It is a guardrails problem. Language models
optimize for the next token, not for maintainability. They produce reliable code
only when the environment demands it.

This template creates that environment.

## The core idea

Give the AI two things and it writes dramatically better code:

1. **Clear rules** — explicit definitions of what "good" means in this codebase
2. **Automated feedback loops** — immediate consequences when the code falls
   short

The feedback loop is tight. Every time code is written or edited, the quality
gates run automatically. If a gate fails, the AI fixes the problem before moving
on. No human intervention required.

The result is not just code that passes checks. It is code that is typed, tested,
simple, and secure from the first commit.

## What success looks like

Projects built with this template share several properties:

- Every function is typed
- Every change is tested
- Complexity stays low
- Security issues surface immediately
- Dead code is caught and removed
- AI-generated code remains maintainable over time

## Developer workflow

1. Describe the feature to your AI coding assistant
2. Let it generate code
3. The guardrails run automatically on every edit
4. If a check fails, the AI fixes the issue
5. Repeat until all checks pass
6. Review the result and commit

You steer. The AI builds. The automation keeps it honest.

### Workflow in practice

Here is what a typical session looks like:

1. You tell the AI: "Add a retry mechanism to the HTTP client."
2. The AI writes the function. The PostToolUse hook fires `make check`.
3. mypy reports a missing return type annotation. The AI adds it.
4. The hook fires again. radon reports cyclomatic complexity grade C — too many
   nested conditionals. The AI extracts a helper function.
5. The hook fires again. Coverage dropped below 80%. The AI writes tests.
6. The hook fires again. All checks pass. The AI moves on.
7. You review the result. The code is typed, tested, simple, and secure.

The key insight: **the AI never ships code below the quality floor**. Every
edit triggers the gates. Every failure triggers a fix. By the time you review,
the mundane quality issues are already resolved, and you can focus on whether
the code does the right thing.

## Quick start

```bash
# Clone the template
git clone <your-repo-url> my-project
cd my-project

# Install dependencies (requires uv — https://docs.astral.sh/uv/)
uv sync

# Run the quality checks
make check

# Run the application
uv run python -m src.main

# Run the full audit (criticality analysis + dead code + dependency hygiene)
make audit
```

`uv` is a fast Python package manager that replaces pip and virtualenv. If you
don't have it, install it from [docs.astral.sh/uv](https://docs.astral.sh/uv/).

## What the guardrails catch

When a check fails, the output is explicit:

```
src/foo.py:12: error: Function is missing a type annotation  [no-untyped-def]
src/foo.py:34: C — cyclomatic complexity score C (threshold: B)
FAIL: coverage 63% (minimum: 80%)
```

Every tool below catches a different class of problem. Together they cover
types, complexity, tests, style, dead code, dependency hygiene, and security.

### ruff

Enforces consistent formatting and identifies common errors before they reach
production. Auto-fixes most violations. Configured with pycodestyle, pyflakes,
bugbear, bandit, isort, mccabe, naming, and pyupgrade rule sets.

### mypy (strict mode)

Verifies that type hints are correct. Strict mode requires every function to
have full type annotations. This is the single highest-leverage guardrail — type
hints prevent entire categories of bugs and make AI-generated code verifiable at
a glance.

Why strict: without it, mypy silently skips untyped functions. Strict mode
closes that gap.

### radon

Measures code complexity using three metrics:

- **Cyclomatic complexity** — how many paths through a function. Fails if any
  function scores C or worse.
- **Maintainability index** — an overall maintainability score per file. Fails
  if any file drops below grade A.
- **Halstead metrics** — estimates cognitive effort, difficulty, and expected
  bugs. Fails if effort exceeds 50,000, difficulty exceeds 30, or estimated
  bugs exceed 0.4 per function.

AI models tend to generate long, complex functions. Radon forces decomposition
into smaller, composable units.

### pytest + coverage

Runs the test suite and measures how much code is tested. Fails if coverage
drops below 80%. The 80% threshold is a floor, not a target.

Tests serve a second purpose in AI workflows: they anchor the model's output.
When tests exist, the AI can verify its own work. Without them, correctness is
unverifiable.

### vulture

Finds dead code — functions, variables, and imports that nothing references.
AI assistants generate dead code frequently. Vulture keeps the codebase lean.

### deptry

Checks dependency hygiene. Catches packages imported but not declared in
`pyproject.toml`, and packages declared but never imported.

### bandit

Static security analysis. Identifies common vulnerabilities: hardcoded
passwords, use of `eval()`, insecure hash functions, weak cryptography. Runs
at medium+ severity so only real issues surface.

### pip-audit

Scans installed dependencies against the OSV and PyPI Advisory databases for
known CVEs. Runs on every check because new vulnerabilities are disclosed
constantly. If a dependency has a known vulnerability, the build fails.

### detect-secrets

Prevents hardcoded credentials from landing in the repo. A `.secrets.baseline`
file tracks reviewed false positives so the check does not produce noise.

## Guardrails in action: a real example

This is not hypothetical. Here is a real violation caught and fixed during the
development of this template.

**Before** — `check_type_complexity.py` flags three violations in
`scripts/check_secrets.py`:

```
scripts/check_secrets.py:46 — scan_target return type
  dict[str, list[dict[str, str]]]
  nesting_depth=3 (max 2), length=32

scripts/check_secrets.py:56 — scan_results variable
  dict[str, list[dict[str, str]]]
  nesting_depth=3 (max 2), length=32

scripts/check_secrets.py:60 — find_new_secrets parameter
  dict[str, list[dict[str, str]]]
  nesting_depth=3 (max 2), length=32
```

The annotation `dict[str, list[dict[str, str]]]` is technically correct but
architecturally wrong. The data has an implied shape — each inner dict
represents a secret finding with specific keys — but that shape lives nowhere
in the code.

**After** — the committed fix in `scripts/check_secrets.py`:

```python
class SecretFinding(TypedDict):
    """A single secret finding from detect-secrets scan."""

    hashed_secret: str
    line_number: str
    type: str

type ScanResults = dict[str, list[SecretFinding]]
```

What improved:

- The shape has a **name** — `SecretFinding` — that communicates what the data
  represents
- The keys are **documented** — a reader knows exactly what fields exist
- The type is **reusable** — `ScanResults` replaces three identical annotations
- mypy errors now reference **field names** instead of anonymous `dict[str, str]`

This is the feedback loop in practice. The complexity checker fires, the AI
reads the CLAUDE.md rules for choosing between dataclass/TypedDict/TypeAlias,
picks TypedDict (because the data comes from a JSON API), and the fix lands
in the same session.

## Why type annotation complexity matters

mypy enforces that type annotations exist and are correct. It does not enforce
that they are comprehensible. An annotation like this passes every check:

```python
results: dict[str, list[dict[str, str]]] = data.get("results", {})
```

This is technically correct but architecturally wrong:

- **No name** — the shape has implicit meaning that lives nowhere in code
- **No validation** — no place to check required keys or value constraints
- **No documentation** — no docstring, no place to describe the contract
- **Propagation** — once in one function, the type spreads to all callers
- **Opaque errors** — mypy says `dict[str, str]` instead of `Result.name`

The correct version extracts the shape into a named type:

```python
@dataclass
class Result:
    name: str
    value: str

@dataclass
class ResultSet:
    results: list[Result]
```

What concretely improves:

- The shape has a **name** that communicates intent
- There is a **place for validation** — `__post_init__`, validators, or
  factory methods
- The type is **importable** — other modules reference `Result`, not an
  anonymous dict shape
- The type is **testable** — unit tests can construct and verify instances
- mypy errors **refer to field names** (`Result.name`) instead of anonymous
  `dict[str, str]`

### When to use each approach

**@dataclass** — use when you own the data shape. Dataclasses provide
construction, validation, immutability (via `frozen=True`), and are the
default choice for domain objects. They do not accept raw dicts as input.

**TypedDict** — use when data arrives as a raw dict from an external source
(JSON APIs, deserialized config files, third-party libraries). TypedDict
provides structural typing compatible with dict while naming the expected keys.
It does not provide validation or construction logic.

**TypeAlias** — use when the type is genuinely primitive, used in exactly one
place, and shallow enough to be obvious. Example:
`type TagMap = dict[str, list[str]]`. If the same alias appears in multiple
files, it has graduated to a dataclass.

These are not interchangeable. A dataclass cannot substitute for TypedDict when
the caller passes a raw dict. A TypeAlias does not provide a place for
validation. Choosing the wrong one creates a different kind of tech debt.

`scripts/check_type_complexity.py` enforces a nesting depth limit of 2 and a
character length limit of 40. Annotations exceeding either threshold must be
replaced with one of the named types above.

## Architectural awareness

Most templates stop at linting. This one goes further.

**pyan3 + networkx** build a call graph of the entire codebase and identify
critical functions — the ones with high fan-in (many callers), high fan-out
(many dependencies), or high betweenness centrality (bottleneck positions in
the graph).

The results are written to `CRITICALITY.md`. The AI reads this file before
editing and applies higher scrutiny to critical functions: mandatory type
annotations, mandatory docstrings, mandatory tests.

This gives the AI something most linting tools do not: an understanding of
which code is load-bearing and which code is peripheral. A change to a utility
function used once is low risk. A change to a function called by fifteen others
demands caution.

Run `make criticality` to regenerate the report after structural changes.

## How it steers Claude Code

Two mechanisms create the feedback loop:

1. **`CLAUDE.md`** — rules Claude reads at the start of every session. Defines
   code style, quality expectations, and how to handle critical functions.

2. **PostToolUse hook** (`.claude/settings.json`) — every time Claude edits or
   creates a `.py` file, `make check` runs automatically. If it fails, Claude
   fixes the issue before proceeding.

The cycle: **write → check → fix → check → move on**. Code that does not pass
the gates does not ship.

## CI/CD enforcement

The guardrails work locally during development. CI/CD ensures they also run on
every push and pull request, so nothing bypasses the gates.

### Pre-commit hook

Install the hook once and it runs `make check` before every commit:

```bash
uv run pre-commit install
```

The configuration lives in `.pre-commit-config.yaml`. It delegates to the
Makefile so there is exactly one definition of what "check" means.

**Skip for a single commit** (use sparingly):

```bash
git commit --no-verify
```

**Remove the hook entirely:**

```bash
pre-commit uninstall
```

### GitHub Actions

The workflow at `.github/workflows/quality.yml` runs `make check` on every push
to `main` and every pull request targeting `main`. It installs `uv`, sets up
Python 3.12, syncs dependencies, and runs the full quality gate.

No secrets or special configuration are required — it works out of the box.

**Skip for a single commit:**

Add `[skip ci]` to the commit message.

**Disable entirely:**

Delete `.github/workflows/quality.yml`.

### Other CI platforms

The quality gates are CI-agnostic. Any platform that can install `uv` and run
`make check` will work:

```yaml
# GitLab CI example
quality:
  script:
    - curl -LsSf https://astral.sh/uv/install.sh | sh
    - uv sync
    - make check
```

The pattern is always the same: install `uv`, sync dependencies, run
`make check`.

## Project structure

```
.
├── CLAUDE.md                    # Rules for Claude Code
├── CRITICALITY.md               # Auto-generated critical function report
├── Makefile                     # Quality gate commands
├── README.md                    # This file
├── pyproject.toml               # Project config, tool settings, dependencies
├── .python-version              # Python 3.12
├── .secrets.baseline            # Reviewed secrets baseline (committed)
├── .pre-commit-config.yaml      # Pre-commit hook configuration
├── .claude/
│   └── settings.json            # Claude Code hook configuration
├── .github/
│   └── workflows/
│       └── quality.yml          # GitHub Actions CI workflow
├── src/
│   ├── __init__.py
│   ├── py.typed                 # PEP 561 typed package marker
│   └── main.py                  # Entry point
├── tests/
│   ├── __init__.py
│   └── test_main.py             # Tests
└── scripts/
    ├── analyze_criticality.py   # Call graph → CRITICALITY.md
    ├── check_halstead.py        # Halstead metric checker
    ├── check_secrets.py         # Detect-secrets baseline comparison
    └── check_type_complexity.py # Type annotation complexity checker
```

Application code lives in `src/`. Tests live in `tests/`. Scripts in `scripts/`
support the quality gates and are not part of the application.

## Commands

| Command                      | What it does                                                      |
| ---------------------------- | ----------------------------------------------------------------- |
| `make check`                 | Run all quality gates (ruff + mypy + radon + coverage + security) |
| `make security`              | Run security gates only (bandit + pip-audit + detect-secrets)     |
| `make check FILE=src/foo.py` | Run gates on a single file                                        |
| `make check src/foo.py`      | Same as above — positional shorthand                              |
| `make types`                 | Check type annotation complexity                                  |
| `make fix`                   | Auto-fix ruff violations and format code                          |
| `make fix FILE=src/foo.py`   | Auto-fix a single file                                            |
| `make audit`                 | Full project audit (criticality + dead code + deps)               |
| `make criticality`           | Rebuild `CRITICALITY.md` from the call graph                      |
| `make dead-code`             | Find unused code with vulture                                     |
| `make deps`                  | Check for missing/unused dependencies with deptry                 |
| `make help`                  | Show all available commands                                       |
