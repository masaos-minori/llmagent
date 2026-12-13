## Goal

Update the attribution-point citation inside the `WriteOutcomeError` docstring of
`scripts/mcp_servers/git/errors.py` from `scripts/mcp_servers/git/repository_state.py` to
`scripts/mcp_servers/git/write_reconciliation.py`, so the docstring names the module where the postcondition
condition is decided after the move (REQ-007: errors.py documents the move without moving vocabulary).

## Scope
**Release unit**: extraction-and-follow

- In scope: the docstring of `WriteOutcomeError` at `scripts/mcp_servers/git/errors.py:76-85` — one citation
  path changes
  (`:83`: "the postcondition condition decided at the attribution point
  (`scripts/mcp_servers/git/repository_state.py`)").
- Out of scope: every symbol, code, and constant in the file — `GIT_DOMAIN_ERROR_CODES`, `Rejection`,
  `OK_REJECTION`, `GitPolicyError`, `WriteOutcomeError`, `TerminationResult` stay exactly as they are
  (Plan Implementation Intent keeps errors.py the only home of the closed condition vocabulary).

## Assumptions

- `errors.py` is 5,344 B and every git module imports it; the file at HEAD `5500478af` names
  `repository_state.py` at `:83` (verified by direct read), and `detect_stale_references.py` skips the line
  citation that resolves to the new module marked `(new)` in document `_01`.

## Design decisions

- Re-point the citation rather than delete it: unlike the spec paragraph in document `_12`, this citation
  names the deciding module inside the package's own error contract, and after the move the accurate name is
  the new module (REQ-007's row text is explicit: "Update ... to the new module").

## Alternatives considered

- `N/A: no second candidate — the row prescribes re-pointing, and the earlier shape this Plan forbids copying
  (`implementations/done/20261211-095110_21_scripts_mcp_servers_git_errors.py.md`) moved vocabulary this file owns.`

## Implementation
### Target file
`scripts/mcp_servers/git/errors.py`

### Procedure
1. In the `WriteOutcomeError` docstring, replace the citation `scripts/mcp_servers/git/repository_state.py`
  with `scripts/mcp_servers/git/write_reconciliation.py` (single path token at `:83`); keep the surrounding
  sentence structure and every other line of the file unchanged.

### Method
- One-line docstring edit; no code path changes.

### Details
- The sentence stays truthful only after document `_01` exists: land this edit in the same Phase 2 commit
  group as the module creation, before any release tag.

## Compatibility considerations

- `N/A: docstring-only change; the error-code pins in `tests/mcp_servers/git/test_git_security_compliance.py`
  (handled by document `_10`) read the vocabulary inventory, which is unchanged.`

## Security considerations

- `N/A: no vocabulary, message contract, or condition code changes (REQ-007).`

## Rollback considerations

- `N/A: revert the commit.`

## Validation plan

- `uv run python tools/check_docstrings.py` clean (Plan Validation plan row for `errors.py`).
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` clean (AC-4).
- `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -q` unchanged pass count: the
  error-code pins pass without any edit to this document's file (AC-6 inventory).

## Completion criteria

- The docstring names `scripts/mcp_servers/git/write_reconciliation.py` as the attribution point and no other
  byte of the file changed; the registered error-code inventory is unchanged.

## Out of Scope

- Any change to `GIT_DOMAIN_ERROR_CODES`, `Rejection`, `OK_REJECTION`, `GitPolicyError`, `WriteOutcomeError`
  fields, or `TerminationResult` (REQ-007), and the earlier shape's vocabulary moves recorded in
  `20261211-095110_21` (explicitly forbidden reference).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change the attribution-point citation in the `WriteOutcomeError` docstring | Completed | 20261213-190030 | 20261213-190030 | REQ-007 REQ-007 citation re-pointed, symbols unchanged |
| 2 | Run the validation: `tools/check_docstrings.py`, `mypy`, and the unchanged error-code pins | Completed | 20261213-190030 | 20261213-190030 | AC-4, AC-6 AC-4 AC-6 pass, check_docstrings OK, mypy clean, error-code pins unchanged |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-007 (attribution-point citation follows the move, vocabulary unmoved)
- **Source issue**: `issues/20261212-113251_gitrecon001_extract-git-write-reconciliation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-073522_gitrecon001_extract-git-write-reconciliation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-134308
- **Related target files**: `scripts/mcp_servers/git/errors.py`
