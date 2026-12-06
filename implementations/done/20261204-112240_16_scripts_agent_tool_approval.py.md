## Goal

Make the approval path use the contract shape and the client.

## Scope
**Release unit**: C Agent emitters

Phase 5 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 16): Modify: the approval record shape is replaced by the contract shape and the client.

## Assumptions

- Vocabulary naming is decided by Plan `auditsql004`; this row applies it, not renames it.

## Design decisions

- The approval record must not build its own shape.

## Alternatives considered

N/A: a local shape is the state the Plan removes.

## Implementation
### Target file
`scripts/agent/tool_approval.py`

### Procedure
Replace the local approval record shape with the contract shape and emit through the client.

### Method
Build the record through the contract module and append through the client; keep the audit assertion coverage in the companion test.

### Details
The approval emission is the current audit write; the shape source is Plan row 7.

### Companion test files
- `tests/agent/test_tool_approval_preflight.py`
  - Procedure: Assert the contract shape for approval records.
  - Validation: `uv run pytest tests/agent/test_tool_approval_preflight.py -q`.

## Compatibility considerations

149 internal importers read the approval path.

## Security considerations

Fail-closed: an unavailable state replaces the local write.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_tool_approval_preflight.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The approval path writes only through the client with the contract shape.

## Out of Scope

The closed vocabulary definition owned by the shared registry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/agent/tool_approval.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/agent/test_tool_approval_preflight.py: 82 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; awaiting end-of-batch full suite |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 8 rows of the Plan |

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
- **Requirement ID**: REQ-005 (one record shape), REQ-006 (closed error vocabulary), REQ-014 (assertions updated without weakening)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/tool_approval.py`, `tests/agent/test_tool_approval_preflight.py`
