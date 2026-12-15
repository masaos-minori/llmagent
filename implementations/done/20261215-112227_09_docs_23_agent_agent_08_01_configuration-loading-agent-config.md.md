## Goal
State the governing dedup threshold in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` at line 203 (the `memory_dedup_threshold` row and its `unverified` note) (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: line 203 (the `memory_dedup_threshold` row and its `unverified` note). English only.

## Assumptions
- Owner decision of 2026-12-15 recorded in the Issue: configuration-driven threshold, shipped value 0.3, per-type thresholds not adopted, calibration before production enablement.
- Documentation-only row; verify each claim with `rg` against `scripts/` in the same pass and edit through `skills/python-documentation/SKILL.md`.

## Design decisions
- Replace the `unverified` note with: compared as an L2 distance by `_canonical_dedup_threshold`; shipped 0.3, provisional until calibrated.
- Smallest possible diff.

## Alternatives considered
N/A: a wording change.

## Implementation
### Target file
`docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

### Procedure
1. Edit line 203 (the `memory_dedup_threshold` row and its `unverified` note). 2. Run the doc gates.

### Method
Name the code that applies the value (`_canonical_dedup_threshold` in `scripts/agent/memory/ingestion.py`) and the unit (L2 distance, shipped 0.3, provisional until calibrated).

### Details
Replace the `unverified` note with: compared as an L2 distance by `_canonical_dedup_threshold`; shipped 0.3, provisional until calibrated.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (doc gates of `rules/tool-gates.md`)
- `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- The passage names the governing value, its unit, and the calibration condition; the doc gates pass.

## Out of Scope
- Plumbing `MemoryConfig.memory_dedup_threshold` into a `DedupPolicy` at the construction site (config-plumbing Plan), the other config keys, SourceType and ExtractionDecision (already removed by the vocabulary Plan), `RetrievalMode`, retention behavior of `DUPLICATE_OF`, the embedding model.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the passage | Completed | 20261215-134002 | 20261215-134002 | Step2 clean after removing backticks from names the vocabulary Plan already deleted; Files: docs/23_agent/agent_08_01_configuration-loading-agent-config.md |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261215-134002 | 20261215-134002 | ruff, mypy, lint-imports, bandit, check_docstrings, docs consistency, reference --check clean; memory and config tests 461 passed; full suite 19734 passed; diff-cover 100% |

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
- **Requirement ID**: `REQ-005`, `REQ-006` (document the threshold)
- **Source issue**: issues/20261214-192203_memrev003_resolve-dedup-threshold-source.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-105311_memrev003_resolve-dedup-threshold-source.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-112227
- **Related target files**: `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`
