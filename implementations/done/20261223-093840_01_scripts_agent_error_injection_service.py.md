## Goal
- The dead `ErrorInjectionService` module is deleted (REQ-001 the module and its unit test no longer exist).

## Scope
**Release unit**: removal
- In-Scope: deletion of `scripts/agent/error_injection_service.py` and, as its companion, its unit test file.
- Out-of-Scope: every file that names the module (documents 03-08 of this plan set) and the diagnostic writing in the turn runner.

## Assumptions
- Verified at plan time and fresh at generation: zero importers under `scripts/`, `tools/`, and `deploy/`; only the companion test imports the class.
- Deleting a zero-importer module is dead-code removal, not an ADR-019 merge, so no per-candidate merge approval is needed (Plan Assumptions).

## Design decisions
- Delete outright rather than mark deprecated: the false docstring claim has already misled an earlier plan (Plan Reason for Change).

## Alternatives considered
- Recorded in the Plan: keeping the module flagged in ADR-019 (rejected: the docstring keeps asserting a live caller).

## Implementation
### Target file
`scripts/agent/error_injection_service.py`

### Procedure
1. Re-run the importer search first: no `rg` match for the module name or `ErrorInjectionService` under `scripts/`, `tools/`, `deploy/`, and `config/` other than the two files of this row (Plan Risks mitigation); stop if a string-based loader references it.
2. Delete the file.

### Method
- File deletion; single-target destructive operation, no confirmation needed beyond this document.

### Details
- Do not delete the companion test before this row (its import would fail the suite between commits); delete both in the same commit.
- The deployed copy under the /opt/llm tree is checked at the deploy hand-off (Plan step 3); nothing imports it there either.

### Companion test files
- `tests/agent/test_error_injection_service.py`
  - Procedure: delete the file; it imports only the deleted class and covers no production path.
  - Validation: `uv run pytest tests/integration/test_robustness_chaos.py` still passes; the taxonomy baseline row for this file is removed by document 04.

## Compatibility considerations
- No production consumer; the chaos section of `tests/integration/test_robustness_chaos.py` injects transport errors itself and does not use the class (renamed by document 03).

## Security considerations
- N/A: deletion of an unreferenced module.

## Rollback considerations
- Revert the commit; baselines and generated files revert with it (release unit: baselines and references name the deleted files, so land deletion and reference updates together).

## Validation plan
- `uv run pytest tests/integration/test_robustness_chaos.py`
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`

## Completion criteria
- The two files are absent and mypy and lint-imports pass (Plan AC-1).

## Out of Scope
- Other ADR-019 candidates and dead-code flags; the turn runner diagnostics.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-run the importer search, then delete the module and its companion test | Completed | 20261223-121321 | 20261223-121322 | Deployed stale copy remains at /opt/llm/scripts/agent/error_injection_service.py; deploy.sh rsync uses --delete so it clears on next deploy. Nothing imports it there. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-121321 | 20261223-121321 |  |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261223-002437_replref003_dead-error-injection-service.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015524_replref003_dead-error-injection-service.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093840
- **Related target files**: `scripts/agent/error_injection_service.py`, `tests/agent/test_error_injection_service.py`
