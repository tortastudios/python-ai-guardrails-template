FILE ?= src/

# ── positional .py arguments ────────────────────────────────────────────────
# Allow `make check foo.py` instead of requiring `FILE=foo.py make check`
_PY_ARGS := $(filter %.py,$(MAKECMDGOALS))
ifneq ($(_PY_ARGS),)
  FILE := $(_PY_ARGS)
endif

# Swallow .py args so Make does not try to build them as targets
%.py:
	@:

.PHONY: check ruff mypy radon coverage security bandit pip-audit secrets types fix audit criticality dead-code deps help

help:
	@echo ""
	@echo "  make check         run all quality gates (ruff + mypy + radon + coverage + security)"
	@echo "  make security      run security gates (bandit + pip-audit + detect-secrets)"
	@echo "  make fix           auto-fix ruff violations and format"
	@echo "  make audit         full project audit (criticality + dead code + deps)"
	@echo "  make criticality   compute fan-in/fan-out/betweenness report"
	@echo "  make types         check type annotation complexity"
	@echo "  make dead-code     find unused functions and variables"
	@echo "  make deps          check for missing/unused/transitive imports"
	@echo ""
	@echo "  FILE=src/foo.py make check   run gates on a single file"
	@echo "  make check src/foo.py        same — positional shorthand"
	@echo ""

check: ruff mypy radon types coverage security
	@echo ""
	@echo "  All quality gates passed for $(FILE)"

ruff:
	@echo " ruff"
	@if echo "$(FILE)" | grep -qE '\.py$$|/$$'; then \
		uv run ruff check $(FILE); \
	else \
		echo "Skipped (not a Python file)"; \
	fi
	@echo ""

mypy:
	@echo " mypy"
	@if echo "$(FILE)" | grep -qE '\.py$$|/$$'; then \
		uv run mypy $(FILE); \
	else \
		echo "Skipped (not a Python file)"; \
	fi
	@echo ""

radon:
	@echo " radon — cyclomatic complexity (max grade B)"
	@if echo "$(FILE)" | grep -qE '\.py$$|/$$'; then \
		CC_OUT=$$(uv run radon cc $(FILE) -s -n C); \
		if [ -n "$$CC_OUT" ]; then \
			echo "$$CC_OUT"; \
			echo ""; \
			echo "  Functions graded C or worse found (max allowed: B)"; \
			exit 1; \
		else \
			echo "OK — all functions grade B or better"; \
		fi; \
	else \
		echo "Skipped (not a Python file)"; \
	fi
	@echo ""
	@echo "▶ radon — maintainability index (min grade A)"
	@if echo "$(FILE)" | grep -qE '\.py$$|/$$'; then \
		MI_OUT=$$(uv run radon mi $(FILE) -s | grep -E '[ \t][BC][ \t]*$$'); \
		if [ -n "$$MI_OUT" ]; then \
			echo "$$MI_OUT"; \
			echo ""; \
			echo "  Files with MI grade B or C found (minimum: A)"; \
			exit 1; \
		else \
			echo "OK — all files grade A"; \
		fi; \
	else \
		echo "Skipped (not a Python file)"; \
	fi
	@echo ""
	@echo " radon — halstead effort (max 50,000 per function)"
	@if echo "$(FILE)" | grep -qE '\.py$$|/$$'; then \
		uv run python scripts/check_halstead.py $(FILE); \
	else \
		echo "Skipped (not a Python file)"; \
	fi
	@echo ""

types:
	@echo "▶ type annotation complexity"
	@if echo "$(FILE)" | grep -qE '\.py$$|/$$'; then \
		uv run python scripts/check_type_complexity.py $(FILE); \
	else \
		echo "Skipped (not a Python file)"; \
	fi
	@echo ""

coverage:
	@echo "▶ pytest + coverage (minimum 80%)"
	@if [ "$(FILE)" = "src/" ] || [ -d "$(FILE)" ]; then \
		uv run pytest; \
	else \
		echo "Skipped full suite (single-file check)"; \
	fi
	@echo ""

# ── security gates ───────────────────────────────────────────────────────────

security: bandit pip-audit secrets
	@echo "  Security checks passed"
	@echo ""

bandit:
	@echo " bandit — static security analysis (medium+ severity)"
	@if echo "$(FILE)" | grep -qE '\.py$$|/$$'; then \
		uv run bandit -c pyproject.toml -ll -r $(FILE); \
	else \
		echo "Skipped (not a Python file)"; \
	fi
	@echo ""

pip-audit:
	@echo " pip-audit — dependency vulnerability scan"
	@uv run pip-audit
	@echo ""

secrets:
	@echo " detect-secrets — credential leak check"
	@if echo "$(FILE)" | grep -qE '\.py$$|/$$'; then \
		uv run python scripts/check_secrets.py $(FILE); \
	else \
		echo "Skipped (not a Python file)"; \
	fi
	@echo ""

# ── auto-fix ──────────────────────────────────────────────────────────────────

fix:
	@echo " ruff format"
	uv run ruff format $(FILE)
	@echo " ruff fix"
	uv run ruff check --fix $(FILE)

# ── architectural audit ───────────────────────────────────────────────────────

audit: criticality dead-code deps
	@echo ""
	@echo "  Audit complete"

criticality:
	@echo " call graph — fan-in / fan-out / betweenness"
	uv run python scripts/analyze_criticality.py src/ --write
	@echo ""

dead-code:
	@echo " vulture — dead code"
	uv run vulture src/
	@echo ""

deps:
	@echo " deptry — dependency hygiene"
	uv run deptry src/
	@echo ""
