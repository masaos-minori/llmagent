## Goal
- Add the six validator-level `rrf_k` cases to `TestRagConfigValidator` in the commit-1 commit, proving the registered bound directly in the validator class that owns it, independent of the resolver (REQ-002, REQ-007).

## Scope
**Release unit**: rag `rrf_k` validation

## Assumptions
- Verified at HEAD 146f02001: `class TestRagConfigValidator:` at `:7`; the flat-dict case style - e.g. `test_use_rrf_false_warning` asserting `"use_rrf=false" in result.warnings[0]` - is the errors-and-warnings assertion pattern the new cases follow. Matches the Plan's recorded evidence.
- The cases call `RagConfigValidator().validate({...})` directly on flat dicts, so they pass only after seq 01 registers `"rrf_k": 1` in `_INT_MINIMUMS` - the cases and the bound land in the same commit (Plan Release units).
- No gate on this row: none of the five gated Frozen Plans edits this file.
- Adversarial verification 2026-12-16 at HEAD f00ed6e33: all five gated Plans have landed; the file is unchanged since 146f02001 - `class TestRagConfigValidator:` `:7` and `test_use_rrf_false_warning` `:16` re-confirmed byte-identical. Baselines at HEAD: `uv run pytest tests/shared/test_config_validator.py -q` collects 81; `rg -c "def test_rrf"` is 0 (the six names are absent).

## Design decisions
- One case per rejected shape (`-1`, `0`, `"60"`, `True`) plus one accepted-boundary case (`1`) and one absent-key case, in the names the Plan's Tests section fixes: `test_rrf_k_below_minimum_rejected` (new), `test_rrf_k_zero_rejected` (new), `test_rrf_k_non_int_rejected` (new), `test_rrf_k_bool_rejected` (new), `test_rrf_k_boundary_accepted` (new), `test_rrf_k_absent_is_not_checked` (new) (Plan Tests section).
- Each rejected case asserts exactly one error naming `rrf_k` (count `len(result.errors) == 1` plus the message substring), the shape the `_INT_MINIMUMS` branches produce (AC-2).

## Alternatives considered
- A parametrized single case - rejected: the Plan's Tests section names the six functions individually, and individual names keep each rejected shape separately reportable in CI.
- Proving the rule only through the resolver (seq 07) - rejected: the bound lives in `RagConfigValidator`, so its own suite is where the rule is proven independent of the resolver (Plan target-file row).

## Implementation
### Target file
`tests/shared/test_config_validator.py`

### Procedure
1. Plan Phase 1: record `uv run pytest tests/shared/test_config_validator.py -q` (the file's collected count before the addition) in the commit-1 message (REQ-001).
2. Plan Phase 2 (commit 1): append the six named test methods inside `TestRagConfigValidator`, after the existing `use_rrf` warning cases, each building the minimal flat dict the class's style uses (REQ-002; AC-2).
3. Rejected-shape assertions: `result.errors` has length 1 and the single message contains `rrf_k` - `must be >= 1, got -1` / `must be >= 1, got 0` for the below-minimum pair, `must be an integer` for the `"60"` and `True` pair (REQ-002; AC-2).
4. Accepted-shape assertions: `{"rrf_k": 1}` and (as a second assertion in the boundary case or the default-shape case) `{"rrf_k": 60}` report no error naming `rrf_k`; `{}` reports none - the absent-key case (REQ-002; AC-2).

### Method
- New symbols (validator-level case functions, all new): `test_rrf_k_below_minimum_rejected` (new), `test_rrf_k_zero_rejected` (new), `test_rrf_k_non_int_rejected` (new), `test_rrf_k_bool_rejected` (new), `test_rrf_k_boundary_accepted` (new), `test_rrf_k_absent_is_not_checked` (new).
- Run `uv run pytest tests/shared/test_config_validator.py -q` immediately after the addition; a failure on the rejected-shape cases means seq 01 did not land in the same commit.

### Details
- Use the class's existing construction of `RagConfigValidator` and its `result.errors` / `result.warnings` accessors; do not patch anything (REQ-002).
- Keep the warning-free expectation for `{"use_rrf": true, "rrf_k": 1}` style shapes: the new cases must not trip the `use_rrf=false` warning unless they set `use_rrf` (AC-2 asserts exactly one error, zero ambiguity).

## Compatibility considerations
- The class gains six methods; the file stays within the test-module size norms and ruff/mypy stay clean (AC-7).
- Forward overlap recorded, not gating: `plans/20261215-110742_piprev009_sqlite-default-conflict.md` plans to add six flat-dict cases for the sqlite keys to this same class later in the execution order; both additions append to the class and the second landing re-locates by content.

## Security considerations
- N/A beyond the bound itself: the cases only exercise validation (REQ-002).

## Rollback considerations
- The six methods revert with the seq 01 commit as one unit; if only the bound is reverted, these cases fail and record the decision as debt (seq 01 Rollback).

## Validation plan
- `uv run pytest tests/shared/test_config_validator.py -q` green with six new passing cases (AC-2).
- `rg -c "def test_rrf_k_" tests/shared/test_config_validator.py` reports 6 (Plan Tests section names).
- `uv run ruff check .` and `uv run mypy scripts` clean (AC-7).

## Completion criteria
- All six named cases exist in `TestRagConfigValidator` and pass: each rejected shape reports exactly one error naming `rrf_k`, `1` and `60` report none, and an absent key reports none (REQ-002, REQ-007; AC-2).

## Out of Scope
- The `_INT_MINIMUMS` registration itself (seq 01); the resolver-level cases (seq 07); the `RagPipelineConfig`-shape case (seq 07); the sqlite-key cases `piprev009` will add later.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the six named validator cases to `TestRagConfigValidator` in the commit-1 commit (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-002, REQ-007; AC-2 executed in commit 17b75779b; gates green at Plan Phase 6 |
| 2 | Run the file's suite, ruff, and mypy (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | AC-2, AC-7 executed in commit 17b75779b; gates green at Plan Phase 6 |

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
- **Requirement ID**: REQ-002, REQ-007
- **Source issue**: issues/20261214-204007_piprev007_single-source-rrf-k.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094805_piprev007_single-source-rrf-k.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-233030
- **Related target files**: `tests/shared/test_config_validator.py`
