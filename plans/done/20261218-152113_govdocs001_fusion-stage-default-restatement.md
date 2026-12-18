## Goal
- Make `uv run python tools/check_docs_content_policy.py --strict` exit 0 by rewording the one bullet of `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` section 5.3 that restates the `rrf_k` default value outside a table, keeping the owner, configurability, and the rejection of values below 1.

## Priority
Medium

## Scope
- **In-Scope**: the `rrf_k` bullet of section 5.3 (line 53) of `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`.
- **Out-of-Scope**: `tools/check_docs_content_policy.py` and its rules; any other document (including the unflagged mention in `docs/21_rag/rag_03_01_query_pipeline-overview.md`, see Assumptions); any `rrf_k` code; making the local gate strict (a separate Issue and Plan).
- **Dependencies**: N/A: none. The Plan for the strict local gate (govdocs002) waits for this one.

## Background
- Reproduced (Step 2 of this cycle): `uv run python tools/check_docs_content_policy.py --strict` prints `Found 1 warning(s).` and `[WARNING] 21_rag/rag_03_04_query_pipeline-search-stages.md:53: default-value restatement outside a table`, exit 1. Without `--strict` the same run exits 0.
- Line 53 reads "`rrf_k` defaults to 60 for the rag layer (owned by `_DEFAULTS_FOR_ALL` in `rag/config_resolution.py`) and is configurable (`cfg.rrf_k`); values below 1 are rejected at config resolution." `git log -S` attributes it to `32f0ecd6e` (2026-12-16, piprev007 phases 5-6), which states the default, its owner, and the required-pass rule (`plans/done/20261215-094805_piprev007_single-source-rrf-k.md`).
- The detector (`check_default_value_restatement`, `tools/check_docs_content_policy.py` line 282) matches the regex `` `[\w.]+`\s+defaults?\s+to\s+`?[\w.\"']+`? `` outside table rows and outside auto-generated guards, and skips a line with a rationale marker ("because", "since", "to ensure", and others). The regex needs a backticked name followed by "defaults to"; the sentence stays unflagged when it names the owner instead.
- The Governance Docs Consistency workflow runs this command with `--strict` as a blocking step (`.github/workflows/governance-docs-consistency.yml` line 116). The Issue reports 14 consecutive red runs on `master` since 2026-12-16; the run history was not re-read in this cycle (host without a verified route to GitHub), so that count is carried from the Issue.
- No test or document pins the text of line 53 (`rg "defaults to 60"` over `tests/`, `tools/`, and `docs/` finds this line and one other, in `rag_03_01`).

## Problem
- One prose sentence repeats a default value that `skills/DESIGN.md` "Docs content policy — remove" forbids, so the blocking `--strict` check fails on every push to `master`.

## Reason for Change
- The failure is deterministic with a one-sentence cause, and every further push extends the red streak and hides any new failure of the same workflow.

## Implementation Intent
- Replace the clause "defaults to 60 for the rag layer" with a statement of ownership, so the literal value is no longer in prose: the facts kept are the owner (`_DEFAULTS_FOR_ALL` in `rag/config_resolution.py`), the configuration key (`cfg.rrf_k`), and the rejection of values below 1. Preferred order from `skills/issue-creator/workflow.md` documentation cleanup: remove, compress, point to the source; this uses the pointer form. The change is the one bullet.

## Requirements
- `REQ-001`: The `rrf_k` bullet of section 5.3 no longer contains the default value or a "`x` defaults to" phrase, so `uv run python tools/check_docs_content_policy.py --strict` reports no warning and exits 0.
- `REQ-002`: The bullet still states the owner of the default, that the value is configurable through `cfg.rrf_k`, and that values below 1 are rejected at config resolution.
- `REQ-003`: No other line of the document changes, and the document stays English and passes the documentation consistency checks.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | Modify: reword the `rrf_k` bullet of section 5.3 to name the owner instead of the default value | Line 53 matches the default-value restatement rule outside a table | `REQ-001`, `REQ-002`, `REQ-003`; AC-1, AC-2, AC-3 | Warning reproduced at line 53 (checked in Step 2); `git log -S` gives commit `32f0ecd6e`; owner `_DEFAULTS_FOR_ALL` in `scripts/rag/config_resolution.py` (checked in Step 3) | `tools/check_docs_content_policy.py`, `tools/check_docs_consistency.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_docs_content_policy.py` | `check_default_value_restatement` and `_DEFAULT_VALUE_RE` define what is flagged; not modified | `REQ-001` |
| `.github/workflows/governance-docs-consistency.yml` | Line 116 runs the check with `--strict`; not modified | `REQ-001` |
| `skills/DESIGN.md` | "Docs content policy — remove" and "Avoid implementation-reference duplication" bound the new text | `REQ-001`, `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `uv run python tools/check_docs_content_policy.py --strict` prints no warning and exits 0.
- AC-2 (`REQ-002`): The bullet names `_DEFAULTS_FOR_ALL` and `rag/config_resolution.py`, `cfg.rrf_k`, and the rejection of values below 1.
- AC-3 (`REQ-003`): `git diff` shows one changed line; `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/run_validation_gates.py` report no failure.
- AC-4 (`REQ-001`): The `Governance Docs Consistency` workflow concludes `success` on the commit that lands the change; this is checked after the push and is not decidable from this host.

## Tests
- N/A: documentation only. The checks are the validation plan commands; `tests/tools/test_check_docs_content_policy.py` covers the detector and is not changed.

## Documentation Impact
- This Plan is the documentation change: the `rrf_k` bullet of section 5.3 (`REQ-001`, `REQ-002`). `docs/00_index.md` needs no other row.

## Assumptions
- Owner decision on the Issue's open question (does the owner of piprev007 still want the literal default visible?): taken as the recommended option, drop the literal. The value is owned by code (`_DEFAULTS_FOR_ALL`), the document pointed to it already, and a prose copy is what the policy forbids; the owner can ask for a table row (not flagged) in a later Issue.
- `docs/21_rag/rag_03_01_query_pipeline-overview.md` line 39 also says "rrf_k defaults to 60" inside a diagram line; the detector does not flag it (no backticks around `rrf_k`). It is out of this Issue's scope and is left unchanged; a follow-up Issue could reword it to avoid two copies of the value.
- Overlap judgment (Step 8b): no other Frozen Plan targets this document.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the workflow turns green once the warning is gone | The workflow history is not readable from this host | Check the run for the landing commit after the push (AC-4); any other failing step of the workflow is a separate Issue | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | Modify | Low: one bullet; no tool or test reads its text | N/A | N/A | not applicable (not rsynced) |

## Design
- Path A: one target row, no interface or schema change.
- Chosen text for the bullet: "- The `rrf_k` constant is owned by `_DEFAULTS_FOR_ALL` in `rag/config_resolution.py` for the rag layer and is configurable (`cfg.rrf_k`); values below 1 are rejected at config resolution." It contains no "`x` defaults to" phrase, so `_DEFAULT_VALUE_RE` does not match, and it adds no content the policy forbids (the path is the owner reference the old text already had).
- Alternatives not chosen: a rationale sentence containing "because" (keeps the value but adds invented rationale); a table row (changes the layout of the section); editing the detector (out of scope).
- Predictable fallout check (checked in Step 3): no instruction file changes, no tool added, no test pins the text; consumer scan: `rg "defaults to 60"` finds only this line and `rag_03_01` line 39.
- Validation baseline: `N/A: no Python target`.

## Implementation steps
1. **Phase 1: Reword the bullet**
   - [ ] In `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`, replace the `rrf_k` bullet of section 5.3 with the text of Design (`REQ-001`, `REQ-002`, `REQ-003`; `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`)
2. **Phase 2: Verification**
   - [ ] Run the validation plan commands and confirm one changed line (`REQ-001`, `REQ-003`); no deploy step: no `scripts/` or `config/` file changes

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | Consistency | `uv run python tools/check_docs_content_policy.py --strict` | No warning, exit 0 |
| `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | Consistency | `uv run python tools/check_docs_consistency.py --domain rag`, `uv run python tools/check_docs_quality.py docs/21_rag/rag_03_04_query_pipeline-search-stages.md`, `uv run python tools/run_validation_gates.py` | Exit 0 |
| `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | Diff | `git diff --stat` | One file, one changed line |

## Risks
- **Risk**: The reworded sentence fails another detector rule (for example the implementation-location rule) → **Mitigation**: the old line already held the same path reference and passed those rules; the strict run in the validation plan decides.
- **Risk**: A reader of `rag_03_01` still finds the literal value → **Mitigation**: recorded in Assumptions as a follow-up; the value is owned by code in both cases.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the `rrf_k` bullet in section 5.3 | Completed | — | 20261218-160055 |  |
| 2 | Run the validation plan commands | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-152851_1_docs_21_rag_rag_03_04_query_pipeline-search-stages.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261218-094121_govdocs001_fusion-stage-default-restatement.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-152113
- **Evidence revision**: f82c04f3db04ce0921af33017b8cda4a736f0677
- **Related target files**: `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Summary, Acceptance Criteria; warning reproduced at line 53; `tools/check_docs_content_policy.py:282` | `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | 1 | AC-1, AC-2, AC-3 | N/A | Confirmed by repository evidence |
| REQ-002 | Issue: Required Changes, Constraints; piprev007 commit `32f0ecd6e` | `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | 1 | AC-1, AC-2, AC-3 | N/A | Explicit in issue |
| REQ-003 | Issue: Acceptance Criteria (no other line changes), Constraints (English, policy) | `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | 1 | AC-1, AC-2, AC-3 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-152851 -->
