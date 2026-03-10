# Type Annotation Complexity

## Why it matters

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

## When to use each approach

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
reads the rules for choosing between dataclass/TypedDict/TypeAlias, picks
TypedDict (because the data comes from a JSON API), and the fix lands in the
same session.
