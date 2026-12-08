## Goal

Keep the vec-scope static check green and make it also require the session-mode override in `scripts/db/helper.py` (`REQ-003`).

## Scope
**Release unit**: mode-switch

`check_vec_loading()` and one new regular expression. The existing literal pin is kept.

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- The helper row writes the override as `if resolved == "session" and not db_cfg.session_vector_enabled:`; this procedure matches that statement.
- `tools/TOOL_DESCRIPTIONS.md` needs no row: the tool's documented purpose (vec scope) is unchanged (`check_tool_descriptions_sync.py` confirms at validation).

## Design decisions

- `_SESSION_VEC_MODE_RE` (new) matches `resolved\s*==\s*["']session["']\s+and\s+not\s+db_cfg\.session_vector_enabled`.
- A missing match appends a `[vec-scope]` problem saying the session default load no longer follows the mode.

## Alternatives considered

Replacing the old literal pin was rejected: the old pin still guards the `rag`/`session` default and the new line is additive.

## Implementation
### Target file
`tools/check_db_separation.py`

### Procedure
- Define `_SESSION_VEC_MODE_RE` (new) beside `_DEFAULT_LOAD_VEC_RE`.
- In `check_vec_loading()` search the helper text for it and append one `[vec-scope]` problem when absent.
- Adjust the `[vec-scope]` messages to name both rules.

### Method
- Reuse the existing `helper.read_text` result so the file is read once.

### Details
- Per `routing.md` Adding a new tool: run ruff format and check, mypy, bandit on the file, then smoke-test `uv run python tools/check_db_separation.py` against the live repository (expected exit 0 after the helper row lands).
- Run `uv run python tools/check_tool_descriptions_sync.py`.

### Companion test files
- `tests/tools/test_check_db_separation.py`
  - Procedure: Extend `_HELPER_RAG_SESSION` with the override statement so the accept case stays valid; add a case that a helper without the override is reported with `[vec-scope]`; keep the reject-rag-only and reject-extra-target cases.
  - Validation: `uv run pytest tests/tools/test_check_db_separation.py` passes.

## Compatibility considerations

The check becomes stricter by one rule; it only fails when the helper lacks the override, which the helper row adds.

## Security considerations

N/A: reads repository text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run python tools/check_db_separation.py` and `uv run python tools/check_tool_descriptions_sync.py`.

## Completion criteria

- The check passes on the real repository and fails on a helper without the override.
- Tool validation sequence of `routing.md` Adding a new tool is complete.

## Out of Scope

- Changing other checks in the file.
- `tools/TOOL_DESCRIPTIONS.md` edits.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-124705 | 20261208-124705 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261208-124705 | 20261208-124705 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the Adding a new tool sequence | Completed | 20261208-124705 | 20261208-124705 |  |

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
- **Requirement ID**: `REQ-003` (static vec-scope check follows the new rule)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `tools/check_db_separation.py`, `tests/tools/test_check_db_separation.py`
