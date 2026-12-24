## Goal
Make the schema-qualified access check cover every store alias of INV-19 (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- `_QUALIFIED_RE` (line 225); one alternation.

## Assumptions
- The pattern is used once, at line 529; the file is 26750 B and the module size gate is 32768 B.

- Cross-plan: the store-count Plan edits the docstring of `tools/check_db_separation.py` and other lines of the ADR-018 file and the ADR index (all compatible, different lines).
- The agent-reported items in the Plan's Out-of-Scope (UNK-01) are not verified here and are not implemented.

## Design decisions
- Extend the existing alternation with `mcp_dedup` and `audit`; keep one regex and one finding type.

## Alternatives considered
- A table-driven alias list derived from the Recovery Policy Matrix: rejected in the Plan Design (a larger change for two aliases).

## Implementation
### Target file
`tools/check_db_separation.py`

### Procedure
- Change the alternation `(?:rag|session|workflow|eventbus|mdq)` to `(?:rag|session|workflow|eventbus|mdq|mcp_dedup|audit)`.

### Method
- Use Edit on the single regex line.

### Details
- After the edit run `uv run python tools/check_db_separation.py` on the real repository; a new finding means a real or false-positive match and MUST be examined before the change is kept (the Plan's negative test covers docstrings and similarly named identifiers).

### Companion test files
- `tests/tools/test_check_db_separation.py`
  - Procedure: Add `test_detects_qualified_dedup_and_audit_table_access` (new), parametrized over `FROM mcp_dedup.entries` and `JOIN audit.events`, modeled on `test_detects_qualified_mdq_table_access`; add `test_qualified_check_ignores_similar_names` (new) asserting that `A = "FROM auditing.x"` and a name such as `audit_log` produce no `schema-qualified table access` finding.
  - Validation: `uv run pytest tests/tools/test_check_db_separation.py -q`; revert the alternation locally and confirm the two new positive cases fail.

## Compatibility considerations
- The checker gains two aliases in one finding type; the message and exit behavior are unchanged. The documents change one sentence and one summary line.

## Security considerations
N/A: a static checker and documentation; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_db_separation.py -q`
- `uv run python tools/check_db_separation.py`, `uv run ruff check tools/check_db_separation.py`, `uv run mypy tools/check_db_separation.py`

## Completion criteria
- `FROM mcp_dedup.x` and `JOIN audit.x` in a SQL string constant are findings; the real repository still passes the checker.

## Out of Scope
- Other checks of the module.

- The refuted ADR-004 INV-07/INV-10 and ADR-013 citation findings, and the unverified agent-reported items.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-24 | 2026-12-24 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Source issue**: issues/20261224-095257_adrrev009_adr-matrix-consistency.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-101116_adrrev009_adr-matrix-consistency.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-103417
- **Related target files**: `tools/check_db_separation.py`, `tests/tools/test_check_db_separation.py`
