## Goal
Remove `server.audit_log_writable` from the GitHub posture-contract tuple (`REQ-003`, `REQ-008`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- This file is also a target of the open Shell procedure batches (shellmcp005, shellmcp006; UNK-01 of the Plan). Order update (2026-12-10, owner instruction `memo3.md`): this Plan runs before those batches. Re-read the file first and locate each edit by symbol or text, not by the line numbers cited here. The shared rows of shellmcp005/006 must be revalidated against this file when those batches run.
- Phase 4. The contract feeds the generated manifest (row 22) and the posture tests; the tuple, the manifest, and the tests must lose the id in the same phase. `posture_contract.py` had 5 commits in 30 days: re-read before editing.

## Design decisions
- Delete one tuple entry; the order of the other GitHub checks is unchanged.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`scripts/shared/security/posture_contract.py`

### Procedure
1. Delete the line `"server.audit_log_writable",` from the `"github"` check tuple (line 62 at plan time).

### Method
- Edit only the GitHub tuple; leave `COMMON_CHECK_IDS` and the other servers' tuples alone.

### Details
- `rg -n audit_log_writable scripts/shared/security/posture_contract.py` prints nothing afterwards. Row 22 regenerates `registry/manifests/health_contracts.yaml` from this file.

### Companion test files
- `tests/shared/test_security_posture_contract.py`
  - Procedure: Delete `"server.audit_log_writable",` from the expected GitHub tuple (line 57 at plan time).
  - Validation: `uv run pytest tests/shared/test_security_posture_contract.py -v`

## Compatibility considerations
The published GitHub check set loses one id; consumers found by the Plan scan are rows 19, 22, 31 and the tests.

## Security considerations
N/A: contract list edit.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format --check scripts/shared/security/posture_contract.py` and `uv run ruff check scripts/shared/security/posture_contract.py`; `uv run mypy --no-namespace-packages scripts/shared/security/posture_contract.py` for a Python file
- `uv run pytest tests/shared/test_security_posture_contract.py -v`
- Phase run: `uv run pytest tests/mcp_servers/github tests/shared/test_security_posture_contract.py tests/tools/test_generate_reference_table.py -v`

## Completion criteria
- The GitHub tuple has no `server.audit_log_writable`; the contract test passes.

## Out of Scope
The generated manifest (row 22, never hand-edited).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the tuple entry and update the companion test | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |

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
- **Requirement ID**: `REQ-003`, `REQ-008`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `scripts/shared/security/posture_contract.py`, `tests/shared/test_security_posture_contract.py`
