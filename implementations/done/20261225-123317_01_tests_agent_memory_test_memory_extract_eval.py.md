## Goal
Create the labelled cases and the precision and recall test, with the baseline values in the module docstring.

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
`tests/agent/memory/test_memory_extract_eval.py` (new)
### Procedure
1. Create the labelled cases and the precision and recall test, with the baseline values in the module docstring.
### Method
No evaluation set exists, and the Issue requires it before any change to the extractor.
### Details
- `REQ-001`: an evaluation set MUST hold labelled Japanese and English cases including negation, question, proposal, quoted-output and positive cases, and a test MUST compute precision and recall over it.
- `REQ-005`: precision on the set MUST be at least 0.80 and recall MUST NOT fall below the baseline; both values before and after are recorded in the test module.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_memory_extract_eval.py -q`.

## Completion criteria
- `REQ-001`, `REQ-005` / `AC-1`, `AC-5` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-125114 | 20261225-125114 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-125114 | 20261225-125114 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-125114 | 20261225-125114 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-125114 | 20261225-125114 |  |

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
- **Requirement ID**: REQ-001, REQ-005
- **Source issue**: issues/20261224-211817_ltm005_memory-extraction-false-positives.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-095226_ltm005_memory-extraction-false-positives.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123317
- **Related target files**: `tests/agent/memory/test_memory_extract_eval.py`
