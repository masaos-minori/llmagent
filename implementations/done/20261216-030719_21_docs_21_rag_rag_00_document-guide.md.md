## Goal

- Rewrite the chapter-map row for the DTO page so its description names the surviving modules instead of `DTO: models_data, models_result, models_config, types`, so the rag guide's index no longer advertises a deleted module (REQ-009).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `docs/21_rag/rag_00_document-guide.md:111` is the row `| [rag_04_dto-models-types.md](rag_04_dto-models-types.md) | DTO: models_data, models_result, models_config, types |`.
- No closed Plan targets this page: `piprev010` and `piprev004` target the DTO page and the chapter table's other rows, not this row, so no gate applies and the recorded line number holds until commit 2 lands (Plan row evidence).
- Only the commit 2 half belongs here: the `types` name in the same cell is removed by the same edit, because commit 4 also deletes `scripts/rag/types.py` and the cell must end up naming only surviving modules (Plan AC-7).

## Design decisions

- Rewrite the cell once, in commit 2, so it names the modules that survive both merges (`models_data`, `models_result`, and the pipeline types in `stage.py`) rather than patching it twice - the Plan's `AC-7` asserts the row lists neither `models_config` nor `types`, which one edit can achieve without an intermediate false state (Plan row evidence, AC-7).
- Keep the row's link target and table position unchanged: the page itself is not renamed, so only the description cell changes (Plan row responsibility).

## Alternatives considered

- Edit the cell in commit 2 for `models_config` and again in commit 4 for `types`: rejected - it leaves the guide naming a module commit 4 deletes for one commit's lifetime, and the cell is one short phrase.
- Rename the DTO page to `rag_04_dto-models-and-pipeline-types.md`: rejected - the Plan's `## Out-of-Scope` forbids renaming pages, and every inbound link would need rewiring (Plan Scope).
- Delete the cell's module list entirely: rejected - the chapter table's purpose is to say which modules each page covers, and an empty description loses that function.

## Implementation

### Target file
`docs/21_rag/rag_00_document-guide.md`

### Procedure

1. Re-locate the `rag_04_dto-models-types.md` row of the chapter table by content (Plan Phase 1).
2. Rewrite the description cell so it names the surviving modules for the DTO family and the pipeline types owned by `scripts/rag/stage.py` (Plan Phase 3, REQ-009).
3. Leave the link text, the link target, and every other row of the chapter table byte-identical (Plan row responsibility).
4. Run `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_quality.py` (Plan Validation plan).

### Method

- One table cell rewrite in one row; no heading, link, or other row changes.

### Details

- The chapter table is what `tools/check_docs_consistency.py --domain rag` cross-checks against the pages it lists, so a cell naming a deleted module is a checkable inconsistency, not only a stale sentence (Plan row evidence).
- The cell must agree with seq 20's retitled sections in the same commit, which is why both rows land in commit 2 even though the `types` half describes commit 4's deletion.

## Compatibility considerations

- No pending Plan targets this page, so no line-number drift is expected before this edit (Plan row evidence).

## Security considerations

- No security property; the edit keeps the documentation index truthful.

## Rollback considerations

- Reverting commit 2 restores the cell together with the module name it re-introduces (Plan Release unit 2 reason).

## Validation plan

- `rg -n "rag_04_dto-models-types.md" docs/21_rag/rag_00_document-guide.md`'s row no longer lists `models_config` or `types` (AC-7).
- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_quality.py` are green (Plan Validation plan).

## Completion criteria

- The rag guide's DTO row names only surviving modules, its link is unchanged, and the docs gates are green (REQ-009; AC-7).

## Out of Scope

- the other chapter-table rows; the DTO page's own sections (seq 20); renaming pages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the chapter-table row by content | Completed | 2026-12-16 | 2026-12-16 | REQ-009 evidence executed in piprev013 commits 39304e50e 219ad572f |
| 2 | Rewrite the description cell to name the surviving modules | Completed | 2026-12-16 | 2026-12-16 | REQ-009, AC-7 executed in piprev013 commits 39304e50e 219ad572f |
| 3 | Run the rag docs consistency and docs quality gates | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-7 executed in piprev013 commits 39304e50e 219ad572f |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | —

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-009
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `docs/21_rag/rag_00_document-guide.md`

## Execution Result (2026-12-16)
- Executed in two commits rather than one. `39304e50e` rewrote `:111` to `DTO: models_data, models_result, types` as the row prescribes; the verification pass then recorded that commit 4 deletes `scripts/rag/types.py` inside the same batch, so the row would name a deleted module. `219ad572f` completed the row as `DTO: models_data, models_result, stage` with its own commit, keeping the batch's no-stale-name rule (REQ-009, AC-7).
- Gate: `check_docs_consistency.py --domain rag` clean.
