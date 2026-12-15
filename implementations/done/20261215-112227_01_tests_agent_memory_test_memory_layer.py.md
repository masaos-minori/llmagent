## Goal
Rewrite the threshold characterization test to prove the policy value governs (``REQ-003``).

## Scope
**Release unit**: single threshold source

In scope: Rewrite the threshold characterization test to prove the policy value governs. Not in scope: anything outside the single threshold source. Owner decision of 2026-12-15 recorded in the Issue: configuration-driven threshold, shipped value 0.3, per-type thresholds not adopted, calibration before production enablement.

## Assumptions
- Owner decision of 2026-12-15 recorded in the Issue: configuration-driven threshold, shipped value 0.3, per-type thresholds not adopted, calibration before production enablement.
- Production does not run this path yet, so moving the effective value from 0.85 to 0.3 affects no stored data (Plan Assumptions).

## Design decisions
- The configured policy value is the only source; the sign convention is stated at the comparison.

## Alternatives considered
Per-type thresholds were rejected by the owner decision.

## Implementation
### Target file
`tests/agent/memory/test_memory_layer.py`

### Procedure
1. Rewrite `test_canonical_threshold_reads_the_conversation_key` as `test_canonical_threshold_reads_the_policy_value` (new): with policy 0.05 and a neighbor at distance 0.1 no relation is written, with policy 0.3 and distance 0.1 one is written, and with policy 0.3 and distance 0.5 none is written (the old 0.85 would have linked). 2. Run: the first and third cases fail on the current code, which is the expected red state of the release unit.

### Method
Edit the named declarations only; run the memory tests after the edit.

### Details
Lines `test_memory_layer.py:622-639`; other tests pass `dedup_threshold=0.9` with an empty neighbor list and are unaffected.

## Compatibility considerations
N/A: private path; no stored data affected.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory -q`
- `uv run ruff check scripts tests`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py`
- `rg -n "DEDUP_THRESHOLDS|DedupAction" scripts tests docs registry`

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- Plumbing `MemoryConfig.memory_dedup_threshold` into a `DedupPolicy` at the construction site (config-plumbing Plan), the other config keys, SourceType and ExtractionDecision (already removed by the vocabulary Plan), `RetrievalMode`, retention behavior of `DUPLICATE_OF`, the embedding model.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Completed | 20261215-134002 | 20261215-134002 | Step2 clean after removing backticks from names the vocabulary Plan already deleted; Files: tests/agent/memory/test_memory_layer.py; red state of the release unit (2 cases failed before the production edit), green after |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-134002 | 20261215-134002 |  |
| 3 | Update documentation: covered by the documentation documents of this Plan | Completed | 20261215-134002 | 20261215-134002 |  |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261214-192203_memrev003_resolve-dedup-threshold-source.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-105311_memrev003_resolve-dedup-threshold-source.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-112227
- **Related target files**: `tests/agent/memory/test_memory_layer.py`
