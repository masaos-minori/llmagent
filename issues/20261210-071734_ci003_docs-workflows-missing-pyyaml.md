# Install PyYAML before the docs checkers in every docs workflow so they stop failing on import

## Priority
High

## Summary
Nine GitHub Actions workflows run `tools/` docs checkers with bare `python` and no dependency install, so
every one of them dies with `ModuleNotFoundError: No module named 'yaml'` on the first checker step. Install
the dependency the checkers actually need before the first checker runs in each workflow.

## Background
- Confirmed by command on this cycle's push: `RAG Docs Consistency` (run 48401696597) and `Governance Docs
  Consistency` (run 48401696442) both fail in their first checker step with
  `ModuleNotFoundError: No module named 'yaml'` (Operationally observed, `gh run view --log-failed`).
- Same failure in the other seven: `Agent`, `DB`, `Deployment`, `EventBus`, `MCP`, `Overview`, `Shared` Docs
  Consistency, and `RAG Docs Quality`. The last 20 runs of `MCP Docs Consistency` are all `failure`
  (Operationally observed, `gh run list`).
- The dependency is real and shared: `tools/_docs_markdown.py:21` is `import yaml`, and
  `check_docs_consistency.py`, `check_docs_quality.py`, `check_docs_structure.py`,
  `check_needs_confirmation_inventory.py`, `check_issue_inventory_conformance.py`,
  `check_dependency_graph_cycles.py`, and `check_docs_content_policy.py` all import that module or `yaml`
  directly (Explicit in code).
- The workflows do not install it: all eight docs-consistency files and `rag-docs-quality.yml` contain no
  `pip install` or `uv sync` step, and every checker runs as bare `python tools/...` with
  `actions/setup-python@v5` only (Explicit in code).
- `governance-docs-consistency.yml` does install `pyyaml`, but at line 87-90, after the six checker steps at
  lines 56-85. Its first step, `Run Needs Confirmation inventory checks`, imports `tools._docs_markdown` and
  is the one that dies (Explicit in code, confirmed by the run log).
- Confirmed pre-existing and long-standing: `import yaml` entered `tools/_docs_markdown.py` at `ea0c947b8`
  (2026-12-01), and every triggered run since then in these workflows is `failure`. Nothing in the
  `ragrem010` or `auditsql006` cycles caused it (git history, `gh run list`).
- Local runs are green because `rules/tool-gates.md` and `tools/run_validation_gates.py` invoke the same
  checkers through `uv run python`, which resolves `PyYAML` from the project venv
  (`pyproject.toml:17`) (Explicit in code).

## Problem
Nine documented CI gates report a tool crash instead of a verdict. They pass no information about the
repository, and their red state is indistinguishable from a genuine docs inconsistency. Because
`governance-docs-consistency.yml` is the workflow that verifies the documented auto-checks actually exist,
a failure there silently removes the guarantee that the docs gates run at all.

## Reason for Change
Every push that touches `docs/**/*.md`, `routing.md`, `rules/tool-gates.md`, or a checker file turns these
nine checks red, including this cycle's pushes of 2026-12-09. The workflows are required to show a result,
and a permanent import crash is not a result.

## Implementation Intent
Make each workflow install what its checkers need before the first checker runs, keeping the existing
per-workflow style (bare `python tools/...`, no uv) rather than rewriting them onto `uv run`.

- In `governance-docs-consistency.yml`, move the existing `Install Python dependencies` step to the top of
  the step list, before `Run Needs Confirmation inventory checks`, and audit the remaining per-step
  installs (`orjson`) so no step depends on a package installed later.
- In the eight docs-consistency workflows and `rag-docs-quality.yml`, add one dependency-install step after
  `Set up Python` and before the checker step, installing the packages the checker chain imports.
- Keep each workflow self-contained: install only what that workflow's own checkers import, so a future
  checker change in one domain does not silently depend on another workflow's install list.

## Target Files or Areas
- `.github/workflows/governance-docs-consistency.yml`
- `.github/workflows/agent-docs-consistency.yml`
- `.github/workflows/db-docs-consistency.yml`
- `.github/workflows/deployment-docs-consistency.yml`
- `.github/workflows/eventbus-docs-consistency.yml`
- `.github/workflows/mcp-docs-consistency.yml`
- `.github/workflows/overview-docs-consistency.yml`
- `.github/workflows/shared-docs-consistency.yml`
- `.github/workflows/rag-docs-quality.yml`
- `docs/00_governance/governance_04_documentation-checks.md`

## Required Changes
- Add the missing install step to the eight docs-consistency workflows and `rag-docs-quality.yml`.
- Reorder `governance-docs-consistency.yml` so its dependency install precedes every checker step.
- Verify each workflow's checker chain against its import list so the install names exactly the third-party
  packages needed (`PyYAML`; `orjson` where a step already installs it).
- Confirm no checker step still runs before its package is installed.

## Constraints
- `actions/setup-python@v5` is pinned to Python 3.13 in these workflows; `uv.lock` selects `pyyaml-ft` below
  3.14 and `PyYAML` at 3.14+, so pin the installed package explicitly rather than relying on a resolver.
- Keep the workflow invocation style unchanged (bare `python tools/...` plus `set -euo pipefail`); do not
  convert these workflows to `uv run` in this issue.
- Do not change any checker's behavior, its exit codes, or its step ordering semantics beyond moving or
  adding install steps.
- Do not weaken a step: no step gains `continue-on-error`, and no checker is dropped from a workflow.
- `docs/00_governance/governance_04_documentation-checks.md` documents which checks run in CI; its statements
  must remain true after the change.

## Acceptance Criteria
- On a push that touches `docs/**/*.md` and `rules/tool-gates.md`, all nine workflows complete with
  conclusion `success`, and none of their logs contains `ModuleNotFoundError`.
- `governance-docs-consistency.yml`'s dependency install step is the first step that any checker step can
  depend on, verifiable from the step order in the file.
- Each of the nine workflow files contains an explicit install step naming the third-party packages its
  checker chain imports.
- No checker step is removed, renamed, or made non-blocking.

## Testing Expectations
- The workflows themselves are the test: the fix is confirmed by a triggering push and
  `gh run list --workflow <name>` reporting `success` for all nine.
- Local pre-flight for each workflow's first checker:
  `python -m pip install --quiet pyyaml && python tools/check_needs_confirmation_inventory.py` in a clean
  3.13 environment without the project venv, to prove the bare-`python` path works after the install.
- `uv run python tools/check_auto_check_inventory.py` and the existing
  `docs/00_governance/governance_04_documentation-checks.md` auto-check statements must stay consistent.
- Full suite through `uv run python tools/run_validation_gates.py --full` after the change.
- No new pytest module is required: no repository file under `scripts/` or `tools/` changes behavior.

## Documentation Impact
- `docs/00_governance/governance_04_documentation-checks.md`: state that each docs checker workflow installs
  its third-party dependencies before its first checker step, so the CI invocation path is explicit.
- `rules/tool-gates.md`: no change. Its gate commands already run through `uv run python` and are unaffected.
- `tools/TOOL_DESCRIPTIONS.md`: no change; no tool's documented contract changes.

## Out of Scope
- Converting the docs workflows to `uv run` or `astral-sh/setup-uv`.
- `Deploy Scripts Lint`, whose `Shell Syntax and Shellcheck` step fails for a separate, undiagnosed reason.
- The `CI` workflow's `Coverage report` and `Test taxonomy report` failures, which have their own causes.
- The bandit Security scan failure (`issues/20261210-065955_ci001_bandit-sql-gate-failure.md`) and the
  reference-table `--check --type rag` crash (`issues/20261210-070304_ci002_reference-table-check-type-rag-keyerror.md`).
- Re-running or force-closing the historical failed runs.

## Dependencies
- N/A: none. Independent of ci001 and ci002; the three issues can be implemented in any order. Re-verify the
  line numbers quoted here if the workflow files are edited before implementation.

## Unresolved Questions
- Whether `orjson` is needed by any step that currently runs before its own install in
  `governance-docs-consistency.yml`. Needs confirmation by import audit; the recommendation is one install
  step at the top that names both `pyyaml` and `orjson` and removal of the now-redundant inline installs.
- Whether the eight single-checker workflows should install only `pyyaml` or the full checker chain. The
  recommendation is only what that workflow imports, verified by import audit.

## AI Implementation Instruction
Limit the diff to the nine workflow files and `docs/00_governance/governance_04_documentation-checks.md`. Do
not change checker code, step names, or `run:` command bodies. Do not add `continue-on-error`, `--exit-zero`,
or `if: always()`. Keep `set -euo pipefail` in every step you touch. After editing, list the step order of
each changed workflow and confirm the install step precedes every `python tools/` step. Report the run
conclusions of all nine workflows for the confirming push, and stop if any of them fails for a reason other
than a missing dependency.

## Traceability
- **Workflow phase**: issue-creator (found while triaging the failed CI runs of the ragrem010 push)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-071734
- **Related target files**: `.github/workflows/governance-docs-consistency.yml`, `.github/workflows/rag-docs-quality.yml`, `tools/_docs_markdown.py`, `docs/00_governance/governance_04_documentation-checks.md`
