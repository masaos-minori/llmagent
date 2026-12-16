## Goal
- Pass `rrf_k=` at the single `FusionStage(use_rrf=False)` site in `tests/rag/test_fusion_mode_diagnostics.py`, the one test construction the Issue mis-recorded as explicit and that breaks when the parameter becomes required (REQ-003, REQ-007).

## Scope
**Release unit**: single-owner declarations

## Assumptions
- Verified at HEAD 146f02001: `stage = FusionStage(use_rrf=False)` at `:68`; `rg -n "FusionStage\(" tests` returns 14 sites of which 4 already pass `rrf_k` - this file contributes the one site that does not. Matches the Plan's recorded evidence.
- The constructed stage runs in dedup-only mode, where the fusion body never reads `self._rrf_k`; the value passed is therefore diagnostic-neutral and `60` (the shipped value) is chosen so the reader sees the configured constant, not a magic test number (REQ-007).
- No gate on this row: none of the five gated Frozen Plans edits this file.
- Adversarial verification 2026-12-16 at HEAD f00ed6e33: all five gated Plans have landed; the file is unchanged since 146f02001 - `stage = FusionStage(use_rrf=False)` at `:68` re-confirmed byte-identical, and `rg -n "FusionStage\(" tests` still counts 14 sites (this file's `:68` plus `test_rag_stages.py`'s eleven and `test_rag_pipeline_stage.py:249,259`, the four already passing `rrf_k` being `test_rag_stages.py:969,986` and the two pipeline-stage sites).

## Design decisions
- Update the site in place (add the keyword) rather than restructure the module: the file's purpose is the diagnostics behavior of the two fusion modes, unchanged by this Plan (REQ-003).

## Alternatives considered
- Dropping `use_rrf` and relying on the default - rejected: this file exists to exercise the `use_rrf=False` mode, which `piprev`-series out-of-scope decisions protect (Plan Scope Out-of-Scope).

## Implementation
### Target file
`tests/rag/test_fusion_mode_diagnostics.py`

### Procedure
1. Plan Phase 3 (commit 2): locate the construction by content and rewrite the single line as `stage = FusionStage(rrf_k=60, use_rrf=False)` - keyword order irrelevant, both keywords present (REQ-003, REQ-007; AC-3).
2. Change nothing else in the file: the mode diagnostics, stage records, and every other line stay byte-identical (REQ-009).

### Method
- One-line edit; after the commit run `uv run pytest tests/rag/test_fusion_mode_diagnostics.py -q` and confirm it passes with the file's collected count unchanged (Plan Validation plan).

### Details
- No new test symbol in this file; it contributes one of AC-3's 14 `rrf_k`-carrying sites.

## Compatibility considerations
- The site compiles only after seq 02 lands in the same commit; running the file's suite before the seq 02 change would show the old default still at work, so the signature and site land together (Plan Release units).

## Security considerations
- N/A for behavior: the test exercises construction and diagnostics only (REQ-003).

## Rollback considerations
- The one-line edit reverts with the seq 02/03 commit unit (single-owner declarations).

## Validation plan
- `uv run pytest tests/rag/test_fusion_mode_diagnostics.py -q` green unchanged (Plan Validation plan).
- `rg -n "FusionStage\(" tests` contributes to the AC-3 count of 15 with this site carrying `rrf_k` (AC-3).

## Completion criteria
- The single site carries an explicit `rrf_k`, the file passes unchanged, and no other line in it differs (REQ-003, REQ-007; AC-3).

## Out of Scope
- `FusionStage`'s signature (seq 02); the `use_rrf=False` mode behavior and its warning (Plan Scope Out-of-Scope); the other 13 test construction sites (seq 08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pass `rrf_k=60` at the single `FusionStage(use_rrf=False)` site in the commit-2 commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-003, REQ-007; AC-3 executed in commit 0e57129b3; gates green at Plan Phase 6 |
| 2 | Run the file's suite and the four-suite acceptance set (Plan Phases 3, 6) | Completed | 2026-12-16 | 2026-12-16 | AC-3 executed in commit 0e57129b3; gates green at Plan Phase 6 |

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
- **Requirement ID**: REQ-003, REQ-007
- **Source issue**: issues/20261214-204007_piprev007_single-source-rrf-k.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094805_piprev007_single-source-rrf-k.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-233030
- **Related target files**: `tests/rag/test_fusion_mode_diagnostics.py`
