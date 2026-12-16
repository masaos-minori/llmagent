## Goal

- Append `test_pipeline_stage_name_renamed` (new) to the guard module `tests/rag/test_removed_rag_names.py` (created by the Frozen `piprev004` Plan), pinning three facts about the renamed enum: the old name is absent, the member set is exactly `{"REFINER"}`, and the stored value is `"refiner"` (REQ-006).

## Scope

**Release unit**: pinned refiner observability

## Assumptions

- `tests/rag/test_removed_rag_names.py` does not exist at HEAD 146f02001, so the Target file row declares it `(new)`: the Frozen `piprev004` Plan's procedure `implementations/20261215-221251_07_tests_rag_test_removed_rag_names.py.md` (which carries the matching `(new)` declaration) creates the module in its Phase 2 commit - module docstring naming the Plan and REQs, `pytestmark = pytest.mark.contract`, five `hasattr` guard functions appended in its Phase 2-6 commits - and this row appends to that landed module rather than creating a module (row Change Responsibility, `plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md:37,51,53`); by this row's execution time the file exists, so the stale checker's own-target note records the created state.
- `Gated`: `plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md` phases 2, 5 - the module is created in that Plan's Phase 2 commit and its `scripts/rag/enums.py` guard function lands in the Phase 5 commit, so this append runs against the module's landed five-function state; the Validation plan compares against "`piprev004`'s landed count" rather than a fixed number (Plan Risks 2).
- Fallback (Plan Assumptions 4, Risks 2): if `piprev004` is deferred, this row becomes a new module containing the module docstring, the `contract` marker, and this single function, and the collected-count baseline changes accordingly; nothing else in the Plan changes.
- Verified at HEAD: `tests/agent/test_rag_get_cfg.py:161-165` is the `hasattr` guard form this function copies (import the module, `assert not hasattr(...)`), and it proves the abandoned `PipelineStageResult` DTO is already guarded; `tools/check_compat_shims.py:359-380` `_REMOVED_NAME_PATTERNS` matches no stage-name pattern, and the recorded repository policy is a guard test, not a new pattern entry (row Reference Files; `plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md` recorded position).
- UNK-02: if the future `piprev013` Plan merges `scripts/rag/enums.py` into another module, re-aim this guard at the surviving module before implementation starts (Plan Unknowns UNK-02).

## Design decisions

- One guard module per source file (REQ-006): `piprev004` already owns a guard module for `scripts/rag/enums.py`, and a second module would split the enforcement; this row appends one function in that module's existing style and `contract` marking.
- The member-set assertion `set(rag.enums.RefinerStageName.__members__) == {"REFINER"}` is what prevents reintroduction of `MQE`, `SEARCH`, `FUSION`, `RERANK`, or `AUGMENT` (Plan Design decision 2, Risks 4).
- The value assertion `rag.enums.RefinerStageName.REFINER == "refiner"` records that the rename did not change the stored value, making the guard itself payload evidence (REQ-006).

## Alternatives considered

- Registering `PipelineStageName` in `tools/check_compat_shims.py`'s `_REMOVED_NAME_PATTERNS`: rejected - the table holds bare name regexes with no owning-file context (the same reasoning `piprev004` recorded for `ChunkRecord`), and the repository's enforcement for a removed rag name is a guard test (row Reference Files).
- Three separate test functions for the three assertions: rejected - REQ-006 mandates one function, and the three assertions read as one contract about one module.

## Implementation

### Target file
`tests/rag/test_removed_rag_names.py` (new)

### Procedure

1. After the gated `piprev004` Phase 2 and Phase 5 commits have landed, confirm the module exists with its landed guard-function count (`rg -c "def test_" tests/rag/test_removed_rag_names.py`) as the baseline for the AC-4 count check (Plan Phase 1, REQ-001 discipline).
2. Append `test_pipeline_stage_name_renamed` (new) to the module in its existing guard style: import `rag.enums` and assert `not hasattr(rag.enums, "PipelineStageName")`, `set(rag.enums.RefinerStageName.__members__) == {"REFINER"}`, and `rag.enums.RefinerStageName.REFINER == "refiner"`; keep the module docstring, the `pytestmark = pytest.mark.contract` marker, and the five landed functions untouched (Plan Phase 4, REQ-006).
3. Land step 2 in its own commit after the rename commit (Plan commit 3 - the guard's assertions describe the post-rename module), then run `uv run pytest tests/rag/test_removed_rag_names.py -q` (Plan Phase 4).

### Method

- One appended function; the guard's power is that it fails loudly on reintroduction (`__members__` set equality) and on a value change, which is what turns AC-1's static scan into executable enforcement.

### Details

- Follow the module's existing function conventions (no fixture parameters, plain asserts, the module's import style), as recorded in the `piprev004` procedure `implementations/20261215-221251_07_tests_rag_test_removed_rag_names.py.md`.
- AC-4's scan rule: `rg -n "PipelineStageName" tests/rag/test_removed_rag_names.py` matches only inside this test function's `hasattr` string argument - the old name appears nowhere else in the file.
- If the fallback path (deferred `piprev004`) is taken, create the module with the docstring naming both Plans and REQs, the `contract` marker, and this function only.

## Compatibility considerations

- The module is `contract`-marked, so `uv run pytest -m contract` selection includes the new function; `pyproject.toml` already registers the marker (established at `tests/agent/test_rag_get_cfg.py`'s guard block).
- The row lands after seq 01-05 (Plan commit 3): the guard asserts the post-rename module state, so running it before the rename commit would fail by design.

## Security considerations

- None; the guard reads module attributes.

## Rollback considerations

- Plan commit 3 is a single appended function; reverting it removes the guard while keeping the rename, which is the intended independent revertability of the "pinned refiner observability" unit (Plan Release units).

## Validation plan

- `uv run pytest tests/rag/test_removed_rag_names.py -q` passes, and `rg -c "def test_" tests/rag/test_removed_rag_names.py` is one greater than `piprev004`'s landed count (Validation plan, AC-4).
- `rg -n "PipelineStageName" tests/rag/test_removed_rag_names.py` matches only inside `test_pipeline_stage_name_renamed` (new)'s `hasattr` string argument (AC-4).
- `uv run pytest -m contract -q` still selects the module (module stays contract-marked).

## Completion criteria

- The module contains `test_pipeline_stage_name_renamed` (new) asserting the three pinned facts, keeps the `contract` marking and piprev004's style, passes, and the AC-4 count and scan checks hold (REQ-006; AC-4).

## Out of Scope

- The five `piprev004` guard functions and the module creation itself (Frozen `piprev004` Plan, procedure `implementations/20261215-221251_07_tests_rag_test_removed_rag_names.py.md`); any `_REMOVED_NAME_PATTERNS` registration; the enum rename itself (seq 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm the landed guard module and record its function-count baseline (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | landed count 5 confirmed with contract marker and the enums guard function |
| 2 | Append `test_pipeline_stage_name_renamed` (new) with the absence, member-set, and value assertions in the module's guard style (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | executed in Commit 3 f37957534 |
| 3 | Run the guard module suite and the AC-4 count and scan checks (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | 6 passed; count 5 to 6; AC-4 scan holds - old name only inside the new assertions |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/done/20261214-204010_piprev010_stage-name-vocabulary-mix.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-113740_piprev010_stage-name-vocabulary-mix.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-015113
- **Related target files**: `tests/rag/test_removed_rag_names.py`

## Execution Result (2026-12-16)
- Verification at HEAD e76862bbe: the guard module landed with exactly the five functions piprev004 recorded (`rg -c "def test_"` = 5), the `pytestmark = pytest.mark.contract` marker, and `test_dead_enums_not_reintroduced` in place. UNK-02 (piprev013) resolved as in seq 01: the guard's target `rag.enums` stays valid and piprev013 appends its own function to this same module rather than creating a second one.
- Executed in Commit 3 (f37957534): `test_pipeline_stage_name_renamed` was appended in the module's parenthesized-message guard style with the absence, member-set, and value assertions; function count 5 to 6; the module passed 6; `rg -n "PipelineStageName" tests/rag/test_removed_rag_names.py` matches only inside the new function's assertion strings (AC-4).
