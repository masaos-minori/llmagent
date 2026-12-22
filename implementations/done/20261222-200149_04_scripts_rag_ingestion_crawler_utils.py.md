## Goal
- Re-express `_validate_target_url` in `crawler_utils.py` as `validate_url(url) or is_local_file_url(url)`, so the targets-file validator delegates the scheme rule to the shared predicates and now rejects bare `file://` and `file:/x` at `--targets-file` parsing (REQ-004).

## Scope
**Release unit**: N/A: no release unit (Plan Release units).

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — `scripts/rag/ingestion/crawler_utils.py:64-73` (private validator with its own scheme set) and `:105` (its use in `parse_targets_file`) verified unchanged at revision ce4c9bee2aba.
- `is_local_file_url` and `validate_url` already exist (ingestrev004 landed); `crawler_utils.py:25` already imports `validate_url` from `rag.utils` — extend that import line with `is_local_file_url`.
- 20261223 adversarial re-verification: `:64-73` and `:105` confirmed unchanged; the function-local `urlparse` import (`:70`) is the only one removed — the module-level `urlparse` import (`:20`) stays because `:167` `:177` `:186` `:200` `:201` still use it. Behavior delta confirmed as exactly the two added rejections: `file:/x` (scheme `file` but no `//` authority part) and bare `file://`; the error message at `:105-107` stays byte-identical.

## Design decisions
- Two-predicate composition rather than a third scheme set: `validate_url` owns http/https (ingestrev004 settled its behavior), `is_local_file_url` owns the `file://` rule with the non-empty-remainder edge; the local `{"http", "https", "file"}` set and the function-local `urlparse` import disappear.
- Error message at the use site (`:105-107`, "must be http, https, or file") stays byte-identical: the pins in `test_parse_targets_file_invalid_scheme` keep their expected text (AC-4).

## Alternatives considered
- Folding file acceptance into `validate_url`: rejected — `validate_url` behavior is settled by ingestrev004 and stays unmodified (Plan Out-of-Scope); composition at the validator is the deferral's prescribed shape.

## Implementation
### Target file
`scripts/rag/ingestion/crawler_utils.py`

### Procedure
- Rewrite `_validate_target_url` (`:64-73`) as `return validate_url(url) or is_local_file_url(url)`; update its docstring to name the two shared predicates; drop the function-local `from urllib.parse import urlparse` import (verify `urlparse` remains imported at module level only if still used elsewhere in the file).
- Extend the `from rag.utils import ...` line (`:25`) with `is_local_file_url`.
- Keep the `raise ValueError` block at `:105-107` unchanged.

### Method
- Behavior delta is exactly two rejections added at parse time: `file://` (bare prefix fails `is_local_file_url`) and `file:/x` (no `//` prefix, and `validate_url` rejects the scheme); all previously accepted http/https and `file:///...` forms stay accepted.

### Details
- The validator stays private to the module; only its body and docstring change.

## Compatibility considerations
- `--targets-file` CLI behavior otherwise unchanged (crawlrev012 landed; `tests/rag/ingestion/test_crawler_cli_claims.py` and the `parse_targets_file` pins stay green, AC-4).

## Security considerations
- Rejecting malformed file URLs at parse time prevents them from reaching the dispatch and persist paths, where the same forms previously produced bogus path slices.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_rag_utils.py tests/rag/ingestion/test_crawler_targets_file.py tests/rag/ingestion/test_crawler_cli_claims.py tests/rag/test_removed_utils_names.py -q` (Plan Validation plan row 1).
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence.

## Completion criteria
- Bare `file://` and `file:/x` raise `ValueError` at `--targets-file` parsing (REQ-004, pinned by the sibling test document); all AC-4 pins pass unmodified.

## Out of Scope
- Other schemes (`file:` without slashes beyond rejection at validation, Windows paths, `s3://`) deferred by ingestrev004; the dispatch and persist rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-express _validate_target_url via the shared predicates | Completed | 20261223 | 20261223 | Function-local import dropped; module-level `urlparse` kept (still used elsewhere); message at `:105-107` unchanged |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223 | 20261223 | ruff/mypy Pass; all pins green in the combined run (82 passed, 20261223); new rejection cases pinned by row 5 |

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
- **Requirement ID**: `REQ-004` (validator delegates to shared predicates)
- **Source issue**: `issues/done/20261221-045559_crawlrev005_file-url-predicate-residue.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-190958_crawlrev005_file-url-predicate-residue.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-200149
- **Related target files**: `scripts/rag/ingestion/crawler_utils.py`, `scripts/rag/utils.py`, `tests/rag/ingestion/test_crawler_targets_file.py`
