## Goal
Modify `filter_pii`: call `mask_secrets` first, apply the hex and path exemption to the generic pattern, and return the redacted kinds with the result.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: this file and its companion tests.
- Out of scope: see Out of Scope.

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/agent/memory/snippet_filter.py`
### Procedure
1. Modify `filter_pii`: call `mask_secrets` first, apply the hex and path exemption to the generic pattern, and return the redacted kinds with the result.
### Method
The filter uses only its own patterns.
### Details
- `REQ-002`: `filter_pii` MUST apply `mask_secrets`, so every stored, embedded-from-event and injected memory text passes the shared rules, and MUST report whether and what it redacted.
- `REQ-003`: the generic long-token pattern MUST NOT redact a hex-only run or a path of three or more word-like segments, and MUST keep redacting other runs it matches today.

### Companion test files
- `tests/agent/memory/test_snippet_filter.py`
  - Procedure: Modify: update the expected marker of the two keyed-token cases and add hash and path preservation cases.
  - Validation: `uv run pytest tests/agent/memory/test_snippet_filter.py -q`
- `tests/agent/memory/test_memory_injection_security.py`
  - Procedure: Modify: use a non-hex sample for the generic pattern and move the access-key sample out of the known-limit cases.
  - Validation: `uv run pytest tests/agent/memory/test_memory_injection_security.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_snippet_filter.py tests/agent/memory/test_memory_injection_security.py -q`.

## Completion criteria
- `REQ-002`, `REQ-003` / `AC-2`, `AC-3` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124853 | 20261225-124853 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-124853 | 20261225-124853 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-124853 | 20261225-124853 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-124853 | 20261225-124853 |  |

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261224-211821_ltm009_memory-secret-redaction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-095020_ltm009_memory-secret-redaction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123258
- **Related target files**: `scripts/agent/memory/snippet_filter.py`, `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_memory_injection_security.py`
