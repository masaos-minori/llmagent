## Goal

Reword the `rrf_k` bullet of section 5.3 in `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` so it no longer restates the default value in prose, which makes `uv run python tools/check_docs_content_policy.py --strict` exit 0 (`REQ-001`, `REQ-002`, `REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: line 53 (the `rrf_k` bullet) of the document.
- Out of scope: the detector, `docs/21_rag/rag_03_01_query_pipeline-overview.md` line 39, any `rrf_k` code, other documents.

## Assumptions

- The default value is owned by `_DEFAULTS_FOR_ALL` in `scripts/rag/config_resolution.py`, so dropping the literal from prose loses no fact that code does not own (Plan Assumptions; owner question taken as the recommended option).
- The detector regex needs a backticked name followed by "defaults to"; text without that phrase is not flagged (verified in the Plan, Step 3).

## Design decisions

- Use the pointer form: name the owner, keep the configuration key and the lower-bound rejection; drop the literal 60 and the phrase "defaults to".

## Alternatives considered

- A rationale sentence with a marker such as "because": rejected, it keeps the value and adds invented rationale. A table row: rejected, it changes the section layout. Editing the detector: out of scope.

## Implementation
### Target file
`docs/21_rag/rag_03_04_query_pipeline-search-stages.md`

### Procedure

1. In section 5.3 `FusionStage`, replace the `rrf_k` bullet (line 53) with the text in Method.
2. Run the Validation plan commands.

### Method

Current line:
```
- `rrf_k` defaults to 60 for the rag layer (owned by `_DEFAULTS_FOR_ALL` in `rag/config_resolution.py`) and is configurable (`cfg.rrf_k`); values below 1 are rejected at config resolution.
```
New line:
```
- The `rrf_k` constant is owned by `_DEFAULTS_FOR_ALL` in `rag/config_resolution.py` for the rag layer and is configurable (`cfg.rrf_k`); values below 1 are rejected at config resolution.
```

### Details

- Exactly one line changes; no other line of the document is touched.
- The new text contains no "`x` defaults to" phrase, so `_DEFAULT_VALUE_RE` does not match.

## Compatibility considerations

Documentation only; no tool or test reads the text of this line (`rg "defaults to 60"` finds this line and `rag_03_01` line 39 only).

## Security considerations

N/A: documentation-only change.

## Rollback considerations

Revert the one-line diff.

## Validation plan

- `uv run python tools/check_docs_content_policy.py --strict` prints no warning and exits 0.
- `uv run python tools/check_docs_consistency.py --domain rag`, `uv run python tools/check_docs_quality.py docs/21_rag/rag_03_04_query_pipeline-search-stages.md`, `uv run python tools/run_validation_gates.py` exit 0.
- `git diff --stat` shows one file, one changed line.

## Completion criteria

- AC-1 to AC-3 of the Plan hold; AC-4 (the workflow concludes `success` on the landing commit) is checked after the push.

## Out of Scope

- `docs/21_rag/rag_03_01_query_pipeline-overview.md` line 39 (a follow-up Issue candidate); the strict local gate (Plan govdocs002).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-160055 | 20261218-160055 | Reworded the rrf_k bullet; strict policy check exits 0 |
| 2 | Add or update tests per Validation plan | Completed | 20261218-160055 | 20261218-160055 | Reworded the rrf_k bullet; strict policy check exits 0 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-160055 | 20261218-160055 | Reworded the rrf_k bullet; strict policy check exits 0 |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261218-160055 | 20261218-160055 | Reworded the rrf_k bullet; strict policy check exits 0 |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261218-094121_govdocs001_fusion-stage-default-restatement.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-152113_govdocs001_fusion-stage-default-restatement.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-152851
- **Related target files**: `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`
