## Goal
Modify `_build_snippets_from_hits`: take `hit.event.content`.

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
`scripts/agent/memory/injection.py`
### Procedure
1. Modify `_build_snippets_from_hits`: take `hit.event.content`.
### Method
It takes the first line.
### Details
- `REQ-001`: the injected text MUST come from `content`, not from `summary`, bounded by `max_snippet_length`, with the existing redaction, label and neutralization.

### Companion test files
- `tests/agent/memory/test_injection.py`
  - Procedure: Modify: add a heading-first event case whose content differs from its summary.
  - Validation: `uv run pytest tests/agent/memory/test_injection.py -q`
- `tests/agent/memory/test_memory_injection_security.py`
  - Procedure: Modify `TestContentTruncationImpact`: replace the inline summary-precedence cases with cases that call the snippet builder.
  - Validation: `uv run pytest tests/agent/memory/test_memory_injection_security.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_injection.py tests/agent/memory/test_memory_injection_security.py -q`.

## Completion criteria
- `REQ-001` / `AC-2` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-125704 | 20261225-125704 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-125704 | 20261225-125704 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-125704 | 20261225-125704 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-125704 | 20261225-125704 |  |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261224-211816_ltm004_memory-injection-content-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-095733_ltm004_memory-injection-content-quality.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123420
- **Related target files**: `scripts/agent/memory/injection.py`, `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_injection_security.py`
