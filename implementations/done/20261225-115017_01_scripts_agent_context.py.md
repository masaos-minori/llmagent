## Goal
Validating a message without an ephemeral key adds no `source` key (REQ-001 to REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `check_view` in `_append_message_locked` and its existing test module.
- Out of scope: the schema module.

## Assumptions
- `validate_message` reads `source` only inside the ephemeral-key branch.

## Design decisions
- Reuse `is_ephemeral_message` (Plan D-1).

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/agent/context.py`
### Procedure
1. Attach the marker to the validation view only for an ephemeral message.
### Method
`check_view = dict(msg, source=source) if source and is_ephemeral_message(msg) else dict(msg)`.
### Details
`_sanitize_message` is unchanged.

### Companion test files
- `tests/agent/test_context_append_message.py`
  - Procedure: add silent clean-restore, ephemeral row, embedded-source and sourced-append cases.
  - Validation: `uv run pytest tests/agent/test_context_append_message.py -q`

## Compatibility considerations
N/A: no signature or schema change.

## Security considerations
The marker is still attached whenever an ephemeral key is present, so the ephemeral-key check is unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/test_context_append_message.py tests/agent/test_ephemeral_filtering_security.py -q`.

## Completion criteria
- A clean restore logs nothing.

## Out of Scope
Extra keys on an authorised ephemeral message.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-115722 | 20261225-115722 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-115722 | 20261225-115722 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-115722 | 20261225-115722 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-115722 | 20261225-115722 |  |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261224-211812_sess007_restore-source-key-warnings.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-092028_sess007_restore-source-key-warnings.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-115017
- **Related target files**: `scripts/agent/context.py`, `tests/agent/test_context_append_message.py`
