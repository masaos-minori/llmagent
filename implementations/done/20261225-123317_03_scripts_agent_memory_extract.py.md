## Goal
Modify `_classify_event_type` to test each sentence with the predicate, and `_try_extract_from_message` to use the authored text.

## Scope
**Release unit**: baseline

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/agent/memory/extract.py`
### Procedure
1. Modify `_classify_event_type` to test each sentence with the predicate, and `_try_extract_from_message` to use the authored text.
### Method
Any keyword anywhere creates an event.
### Details
- `REQ-002`: a keyword occurrence MUST NOT support an event when it is in a question, or is negated next to the keyword.
- `REQ-003`: a keyword in a proposal or intention sentence MUST NOT support an event, except for `review_finding`.
- `REQ-004`: fenced blocks and quoted lines MUST be removed before classification and from the stored content.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_memory_extract_eval.py tests/agent/memory/test_memory_extract.py -q`.

## Completion criteria
- `REQ-002`, `REQ-003`, `REQ-004` / `AC-2`, `AC-3`, `AC-4` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-125124 | 20261225-125124 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-125124 | 20261225-125124 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-125124 | 20261225-125124 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-125124 | 20261225-125124 |  |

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
- **Requirement ID**: REQ-002, REQ-003, REQ-004
- **Source issue**: issues/20261224-211817_ltm005_memory-extraction-false-positives.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-095226_ltm005_memory-extraction-false-positives.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123317
- **Related target files**: `scripts/agent/memory/extract.py`
