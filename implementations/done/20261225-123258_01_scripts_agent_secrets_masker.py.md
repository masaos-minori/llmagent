## Goal
Modify `SECRET_PATTERNS`: add the prefixed-token, private-key and access/secret-key assignment patterns after the existing ones.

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
`scripts/agent/secrets_masker.py`
### Procedure
1. Modify `SECRET_PATTERNS`: add the prefixed-token, private-key and access/secret-key assignment patterns after the existing ones.
### Method
The shared set misses these shapes.
### Details
- `REQ-001`: `mask_secrets` MUST mask GitHub, Anthropic/OpenAI-style, AWS access key id, Slack and Google API key prefixes, PEM private key blocks, and access-key / secret-key assignments.

### Companion test files
- `tests/agent/test_secrets_masker.py`
  - Procedure: Modify: add table-driven synthetic samples and no-op cases, and update the pattern inventory count.
  - Validation: `uv run pytest tests/agent/test_secrets_masker.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/test_secrets_masker.py tests/agent/test_diagnostic_store_security.py -q`.

## Completion criteria
- `REQ-001` / `AC-1` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124848 | 20261225-124848 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-124848 | 20261225-124848 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-124848 | 20261225-124848 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-124848 | 20261225-124848 |  |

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
- **Source issue**: issues/20261224-211821_ltm009_memory-secret-redaction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-095020_ltm009_memory-secret-redaction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123258
- **Related target files**: `scripts/agent/secrets_masker.py`, `tests/agent/test_secrets_masker.py`
