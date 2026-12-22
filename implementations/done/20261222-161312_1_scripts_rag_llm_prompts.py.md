## Goal
Remove the dead `_REFINER_MAX_TOKENS` constant and its `__all__` entry from `scripts/rag/llm_prompts.py` (REQ-001: the constant has no consumer; the live value is the config key `refiner_max_tokens`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the one declaration and the one `__all__` entry. Not in scope: `_REFINER_TEMPERATURE` (live), the other prompt constants, `scripts/rag/augment.py`.

## Assumptions
- Verified in Plan Step 2: `rg` finds only the declaration and the `__all__` entry; the live value is read from config in `scripts/rag/augment.py`.
- Overlap judgment: no other Frozen Plan targets this file.

## Design decisions
- Delete both occurrences; do not replace the constant with another default (the config key is the single source).
- Keep the neighboring `_REFINER_TEMPERATURE` untouched: `tests/rag/test_augment_refiner.py` imports it.

## Alternatives considered
N/A: a deletion of consumer-less names; no alternative shape applies.

## Implementation
### Target file
`scripts/rag/llm_prompts.py`

### Procedure
1. Delete the declaration line of `_REFINER_MAX_TOKENS` in `scripts/rag/llm_prompts.py`.
2. Delete the `"_REFINER_MAX_TOKENS"` entry from that module's `__all__`.

### Method
Plain line deletion; the comment above `_REFINER_TEMPERATURE` (low temperature for fact-preserving extraction) stays with the temperature constant.

### Details
No other edit in the file; the guard test lives in the next-but-one procedure of this Plan.

## Compatibility considerations
N/A: the name is private (leading underscore) and has no importer in `scripts`, `tests`, `tools`, `docs`, `config`, or `deploy`.

## Security considerations
N/A: no input, trust boundary, or credential is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag -q` passes (all tests passing at HEAD before this change).
- `uv run ruff format --check` and `uv run ruff check` on the changed file; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `_REFINER_MAX_TOKENS` no longer occurs in `scripts/rag/llm_prompts.py` nor anywhere outside archived work items.
- Tests, lint, types, and gates pass.

## Out of Scope
- `scripts/rag/stage.py` and the guard test (separate procedures of this Plan).
- Deployment.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the constant and its `__all__` entry | Completed | 20261222-161421 | 20261222-162435 | Files: scripts/rag/llm_prompts.py |
| 2 | Run the validation sequence (`rules/toolchain.md`); tests are covered by the guard-test procedure of this Plan | Completed | 20261222-162435 | 20261222-162435 | N/A: no test change in this procedure; guard test is in the third procedure of this Plan |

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
- **Requirement ID**: `REQ-001` (remove the dead constant)
- **Source issue**: `issues/20261221-041238_ragrev004_dead-prompt-stage-exports.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-152905_ragrev004_dead-prompt-stage-exports.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-161312
- **Related target files**: `scripts/rag/llm_prompts.py`
