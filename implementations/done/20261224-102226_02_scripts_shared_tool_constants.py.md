## Goal
Keep `RETRYABLE_TOOLS` equal to the declarations (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The `RETRYABLE_TOOLS` frozenset literal.

## Assumptions
- `test_retryable_reference_equals_declared_retryable` compares set equality, so this edit must land with the declaration change in the same commit.

- The Plan `adrrev001` is Frozen at evidence revision 89741823f; unchanged files were not re-verified (check_evidence_freshness exit 0).

## Design decisions
- Remove only the `edit_file` member of `RETRYABLE_TOOLS`; the `WRITE_TOOLS` membership at the top of the file stays.

## Alternatives considered
- A degraded-path-only exclusion in `dispatch.py`: rejected in the Plan (second authority; healthy-path replay remains).

## Implementation
### Target file
`scripts/shared/tool_constants.py`

### Procedure
- Delete the `"edit_file",` line inside the `RETRYABLE_TOOLS` literal (the second occurrence in the file, under the `file_write server` comment).

### Method
- Anchor the edit on the surrounding `# file_write server (file_write)` comment and the `write_file` and `create_directory` members.

### Details
- The first `"edit_file"` (WRITE_TOOLS) is a different set and must remain.

## Compatibility considerations
- Wire schema and healthy single-call behavior are unchanged; only replay of an interrupted or degraded `edit_file` call changes.

## Security considerations
N/A: no input handling, authentication, or secret change.

## Rollback considerations
- Revert the commit; the declaration returns to its previous value.

## Validation plan
- `uv run pytest tests/shared/test_tool_constants.py -q`

## Completion criteria
- `"edit_file" not in RETRYABLE_TOOLS` and `"edit_file" in WRITE_TOOLS`.

## Out of Scope
- Comments describing the set; other members.

- Dedup key, TTL, healthy-path acquisition semantics, other tools' classification, and any ADR-004 text change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Source issue**: issues/20261224-095249_adrrev001_dedup-edit-fail-closed.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-095814_adrrev001_dedup-edit-fail-closed.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-102226
- **Related target files**: `scripts/shared/tool_constants.py`
