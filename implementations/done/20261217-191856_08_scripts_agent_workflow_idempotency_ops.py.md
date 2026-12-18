## Goal
- Delete the emptied module (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the file only; run after documents 01, 02, 03 and 06 and the companion repointing so no importer remains.

## Assumptions
- Execution preconditions: the flowrev005 procedures are executed first (`lease_expires_from()` then uses the shared timestamp helper); locate by content and stop and report if `attempt_ops.py` still hand-writes the timestamp literal. Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 first (the moved functions exist in `attempt_ops.py` while `idempotency_ops.py` still exists), then 02 with its companion tests, 03, 06, then 08 with its companion test (repoint, then delete the module), then 09 and 10 (one regeneration), then 11, 12, 13 (docs); code and tests in one commit, docs and regeneration in the same commit.
- Step 3a re-run at HEAD: the three functions, the importers and the doc mentions are as the Plan lists them (the manifest and generated rows are located by content). Overlap judgments (Step 2): flowrev001 edits the same `state_store.py` import block, two of the same test files and the same generated files (compatible; whichever lands second rebases its import lines; regenerate the generated files last); flowrev003, 004, 006, 008, 010, 012, 017, 018 edit other regions of the shared files; `agent_03_03` is also edited by the flowrev010 Plan and the flowrev015 procedures (other sentences).


## Design decisions
- Delete outright; every function now lives in `attempt_ops.py`.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/idempotency_ops.py`

### Procedure
1. Repoint the companion test (below). 2. Confirm no importer remains. 3. `git rm` the file.

### Method
- `rg -n "idempotency_ops" scripts tests` shows only this file before deleting and nothing afterwards.

### Details
- Generated rows and the three prose mentions are handled by documents 09 to 13.
- Executed at HEAD after documents 01, 02, 03 and 06 plus the companion repointing: `rg -n "idempotency_ops" scripts tests` matched only this module before `git rm` and nothing afterwards.
- Finding on the Plan's target-file row 7: `tests/agent/workflow/test_workflow_stage_persistence.py` has no procedure document of its own because the Plan lists it as a companion test file of this document, so the repointing was executed here. The import was at line 11 at execution (the Plan cited line 12 at the evidence revision) and was merged into the existing `attempt_ops` line.
- `test_begin_stage_if_new_idempotent` was kept; it is cited by `docs/10_adr/adr_01_index.md` line 192 (ADR-001 INV-08), which still resolves. The file's 7 tests pass after the deletion.

### Companion test files
- `tests/agent/workflow/test_workflow_stage_persistence.py`
  - Procedure: replace the `idempotency_ops` import with `begin_stage_if_new` from `agent.workflow.attempt_ops`, merged into the existing `attempt_ops` import line; keep every test including `test_begin_stage_if_new_idempotent`.
  - Validation: `uv run pytest tests/agent/workflow/test_workflow_stage_persistence.py -q` passes.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit (the module is restored by the revert).

## Validation plan
`uv run pytest tests/agent/workflow -q`; `uv run ruff check`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The module is deleted and `rg "idempotency_ops" scripts tests` returns nothing (`REQ-004`).

## Out of Scope
- The generated and prose mentions (other documents).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the companion test, confirm no importer remains and delete the module | Completed | 20261218-131546 | 20261218-131546 | Companion repointed in test_workflow_stage_persistence.py (line 11 at execution, plan cited 12); rg showed only this module; git rm executed. |
| 2 | Run the suites and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-131546 | 20261218-131546 | tests/agent/workflow 245 passed after deletion; no live reference remains in scripts or tests; full sequence run once for the batch. |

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
- **Requirement ID**: `REQ-003`, `REQ-004`
- **Source issue**: issues/20261214-135102_flowrev002_merge-attempt-lease-ops.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202745_flowrev002_merge-attempt-lease-ops.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191856
- **Related target files**: `scripts/agent/workflow/idempotency_ops.py`, `tests/agent/workflow/test_workflow_stage_persistence.py`