## Goal
Read the policy threshold only and state the sign convention (``REQ-001`, `REQ-002``).

## Scope
**Release unit**: single threshold source

In scope: Read the policy threshold only and state the sign convention. Not in scope: anything outside the single threshold source. Owner decision of 2026-12-15 recorded in the Issue: configuration-driven threshold, shipped value 0.3, per-type thresholds not adopted, calibration before production enablement.

## Assumptions
- Owner decision of 2026-12-15 recorded in the Issue: configuration-driven threshold, shipped value 0.3, per-type thresholds not adopted, calibration before production enablement.
- Production does not run this path yet, so moving the effective value from 0.85 to 0.3 affects no stored data (Plan Assumptions).

## Design decisions
- The configured policy value is the only source; the sign convention is stated at the comparison.

## Alternatives considered
Per-type thresholds were rejected by the owner decision.

## Implementation
### Target file
`scripts/agent/memory/ingestion.py`

### Procedure
1. Remove `DEDUP_THRESHOLDS` from the `agent.memory.enums` import. 2. Make `_canonical_dedup_threshold` return `self._dedup_policy.threshold` and rewrite its docstring. 3. Add a comment at `-hit.score < threshold`: vec0 scores are negative L2 distances, so `-hit.score` is the distance and a neighbor links when the distance is below the threshold.

### Method
Edit the named declarations only; run the memory tests after the edit.

### Details
Lines `ingestion.py:23-24,173-199`.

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
| 1 | Apply the change in this file | Completed | 20261215-134002 | 20261215-134002 | Step2 clean after removing backticks from names the vocabulary Plan already deleted; Files: scripts/agent/memory/ingestion.py |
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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261214-192203_memrev003_resolve-dedup-threshold-source.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-105311_memrev003_resolve-dedup-threshold-source.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-112227
- **Related target files**: `scripts/agent/memory/ingestion.py`
