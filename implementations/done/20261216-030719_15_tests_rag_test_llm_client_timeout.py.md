## Goal

- Re-point `tests/rag/test_llm_client_timeout.py:24` from `rag.models_config` to `rag.models_data` in commit 2, so the timeout test keeps constructing `RagConfigImpl` after the module is deleted (REQ-007).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `:24` is `from rag.models_config import RagConfigImpl` and is the file's only rag DTO import; the file asserts explicit `timeout=` propagation on the in-process HTTP calls.
- `Gated`: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` phase 5 - that Plan deletes `embed_retry` and `embed_workers` from this file's `RagConfigImpl(...)` constructions and fixture data, so the assertions this document's import line feeds are those `piprev009` left, not the HEAD ones recorded here
- The patch strings this file uses (`rg -n 'patch\("rag\.' tests`) are untouched by this Plan, which is what `piprev013` `AC-8` checks (Plan AC-8).

## Design decisions

- Change only the module in the import line: the timeout assertions depend on `RagConfigImpl`'s presence, not on its module, so a one-line diff is the whole change (Plan row responsibility).
- Land it in commit 2, the commit that deletes the module (Plan Release unit 2 reason).

## Alternatives considered

- Construct a `SimpleNamespace` instead of importing the dataclass: rejected - it rewrites test intent, which the Plan forbids (`## Out-of-Scope`), and the sibling rewires all keep importing the class.
- Skip the file and let the test fail: rejected - commit 2's gate list runs the rag test suite, and the Plan's AC-3 requires a green suite after the deletion.

## Implementation

### Target file
`tests/rag/test_llm_client_timeout.py`

### Procedure

1. Re-locate the import line by content, after `piprev009` phase 5 landed (Plan Phase 1).
2. Rewrite it as `from rag.models_data import RagConfigImpl`, keeping its position in the import block (Plan Phase 3, REQ-007).
3. Confirm the assertions and patch strings are byte-identical (Plan row responsibility).
4. Run `uv run pytest tests/rag/test_llm_client_timeout.py -q` and `uv run ruff check tests/rag` (Plan Phase 3 gate list).

### Method

- One import-line module change; no body edits.

### Details

- `tools/check_mock_patch_targets.py` validates the patch strings this file uses, and `AC-8` requires its output to be unchanged after the batch (Plan Validation plan).
- The file is the only commit 2 target among the timeout tests: no `rag.types` or `rag.stage` name appears in it.

## Compatibility considerations

- The collected count is unchanged by this Plan (Plan AC-8, Phase 6).

## Security considerations

- No behavior change; the edit is an import path.

## Rollback considerations

- Reverting commit 2 restores the import line with the module (Plan Release unit 2 reason).

## Validation plan

- `rg -n "rag\.models_config" tests/rag/test_llm_client_timeout.py` returns no match, and `git diff` shows only the import line (AC-3).
- `uv run pytest tests/rag/test_llm_client_timeout.py -q` is green, and `uv run python tools/check_mock_patch_targets.py` reports the same set of patch targets as the Plan Phase 1 baseline (Plan AC-8).

## Completion criteria

- The timeout test imports `RagConfigImpl` from `rag.models_data` and its assertions and patch strings are unchanged (REQ-007; AC-3).

## Out of Scope

- the timeout assertions; the patch-target checker logic in `tools/check_mock_patch_targets.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import line after `piprev009` phase 5 landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 5 - deletes the two embedding fields this file's fixtures and constructions pass executed in piprev013 commits 39304e50e |
| 2 | Re-point the import to `rag.models_data` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-3 executed in piprev013 commits 39304e50e |
| 3 | Run the timeout tests, ruff, and the patch-target check | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-3, AC-8 executed in piprev013 commits 39304e50e |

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
- **Requirement ID**: REQ-007
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `tests/rag/test_llm_client_timeout.py`

## Execution Result (2026-12-16)
- Verified at `:24` as cited and executed in Commit 2 (39304e50e) in place; the module's tests pass unchanged.
