## Goal
Remove the test that pins the removed `last_stage_results` property and adapt any `run_refiner` result usage (REQ-002, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: `tests/rag/test_augment_integration.py`. Not in scope: any production file.

## Assumptions
- Design chosen in the Plan (Step 2): a per-request result object, not a lock. The `last_*` fields stay as a documented latest-run snapshot because about 130 test references read them; the service stops reading them.
- Procedures of this Plan are implemented in `seq` order within one batch; between the refiner procedure and the pipeline procedure the package does not import cleanly (the pipeline still expects the old refiner return), so run the validators and tests only after the last code procedure of the batch.
- This Plan depends on the min-score Plan, which has landed: the fetch result is already built from `ctx.min_score_applied` in `scripts/rag/stage_lifecycle.py`.
- Verified in Plan Step 2: `test_last_stage_results_returns_empty_when_no_diagnostics` (line 80) reads the removed property; the neighboring `run_refiner` test only checks the `ValueError` without an injected LLM and needs no change.

## Design decisions
- Delete the property test; keep every other test.

## Alternatives considered
N/A: tests only.

## Implementation
### Target file
`tests/rag/test_augment_integration.py`

### Procedure
1. Delete `test_last_stage_results_returns_empty_when_no_diagnostics` from `tests/rag/test_augment_integration.py`.
2. Confirm by `rg` that no other test of the file reads `last_stage_results`, `reset_request_state`, or the old `run_refiner` return shape.

### Method
If the deletion leaves an unused import, remove it.

### Details
Run `uv run ruff check --fix` on the file only for the import cleanup.

## Compatibility considerations
N/A: tests only.

## Security considerations
N/A: no input, trust boundary, or credential is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Run once per batch after the last code procedure: `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q`; `uv run ruff format --check` and `uv run ruff check` on the changed files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7.

## Completion criteria
- The property test is gone and the file passes.

## Out of Scope
- Production files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the property test | Completed | 20261222-174300 | 20261222-174300 | ragrev002 implemented; batch validation passed |
| 2 | Run the targeted tests and the validation sequence once the whole batch is implemented | Completed | 20261222-174300 | 20261222-174300 | ragrev002 implemented; batch validation passed |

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
- **Requirement ID**: `REQ-002`, `REQ-006` (remove the pinned property test)
- **Source issue**: `issues/20261221-041236_ragrev002_pipeline-last-state-shared.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153302_ragrev002_pipeline-last-state-shared.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171905
- **Related target files**: `tests/rag/test_augment_integration.py`
