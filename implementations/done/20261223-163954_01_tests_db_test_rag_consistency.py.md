## Goal
- Modify: add a characterization test asserting every basic count and affected-identifier field for a database with several distinct anomalies.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tests/db/test_rag_consistency.py`.

## Assumptions
- The dataclasses live in `rag_consistency_queries.py`, next to the collectors that build them.
- `url_level_mismatches` stays a separate argument; `AffectedIdentifiers.affected_url_mismatches` keeps the current first-five rule.
- Overlap judgment: the dbref007 Plan also targets `rag_consistency_queries.py`; sequencing dependency, it changes only the DDL selection.

## Design decisions
- Path A: private functions of one module family, three files, no public interface change. Scan: the two collectors have one caller each (`rg`, checked in Step 2). Field names equal the `RagConsistencyReport` affected-field names, so the copy is by name. Size: 24488 B and 13909 B against 32768 B.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/db/test_rag_consistency.py`
### Procedure
- Add the test to `tests/db/test_rag_consistency.py` and run it on the unchanged code (REQ-001).
### Method
- No single case pins all fields copied from the two collectors.
### Details
- No single case pins all fields copied from the two collectors.
- `REQ-001`: A characterization test pins the counts and affected identifiers of a database with several anomalies before the change.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- AC-2 `rg`
- `uv run pytest tests/db -q`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (REQ-001): The new test passes before and after the change.

## Out of Scope
- Probe SQL, severity rules, `RagConsistencyReport` fields, `_collect_document_checks` (three values), and `session_consistency`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-165538 | 20261223-165538 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-165538 | 20261223-165538 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-165538 | 20261223-165538 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261223-004412_dbref013_rag-consistency-result-types.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-022957_dbref013_rag-consistency-result-types.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-163954
- **Related target files**: `tests/db/test_rag_consistency.py`
