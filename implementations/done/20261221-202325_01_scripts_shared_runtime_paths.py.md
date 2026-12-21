## Goal
- Make `resolve_sudachi_dict_path` return a sudachipy-accepted string in every branch (path string or the `"core"` literal) so the compiled rag-pipeline and ingestion binaries no longer raise `TypeError: argument 'dict': 'PosixPath' object cannot be cast as 'str'` (REQ-001, REQ-002: return type and contract annotation).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The deferred str-versus-call-site question is resolved at the resolver level per the Plan's Design (REQ-002: annotation carries the contract); the two sudachipy call sites forward the value verbatim and stay unedited (REQ-006: no dictionary-path logic enters the rag layer).
- sudachipy stays 0.6.11 (`uv.lock` pinned); the Path rejection and the test fixture CSV shape are version-specific evidence re-checked by the companion negative control.
- Re-verification 2026-12-21 at HEAD `7a742b4be`: all four branch lines and the test pins are unchanged since the Plan's original evidence revision.

## Design decisions
- Return `str` from all branches (`return str(dict_path)`, `return str(_assert_env_path(env, must_be_dir=False))`, `return str(default)`, `return "core"`): the Path-typed contract is the single defect feeding both call sites, so the fix lands at the contract, not per call site.
- Keep precedence, the must-exist validation, and the two `FileNotFoundError` message shapes byte-identical: `_assert_env_path` raises before the conversion, and the compiled branch keeps its existing f-string over the `Path` local.

## Alternatives considered
- `str()` normalization at each sudachipy call site: rejected by the Plan's Design — it leaves the resolver contract wrong for the next consumer and duplicates path semantics in the rag layer.

## Implementation
### Target file
`scripts/shared/runtime_paths.py`

### Procedure
1. In `resolve_sudachi_dict_path` (`:125-147`): change the annotation to `-> str`; convert the three Path-returning branches to `str` as listed in Design decisions; keep the `"core"` branch unchanged.
2. Update the docstring to state the returned value is "a dictionary path string or the `"core"` literal" and that sudachipy accepts only strings (REQ-002: docstring carries the contract).
3. Remove the now-unused `Literal` import (`:25`); keep the `Path` import — the other resolvers in the module still return `Path` (Out of Scope).

### Method
- Surgical edit of one function plus the import line; no new symbols; every branch keeps its existing validation call before the conversion.

### Details
- The compiled branch's existence check stays on the `Path` local (`default.is_file()`) so the existing `FileNotFoundError(f"Sudachi dictionary not found: {default}")` wording is unchanged (REQ-001: error message wording preserved).
- The env branch wraps `_assert_env_path(env, must_be_dir=False)` (it still returns a `Path`; the resolver converts).
- `Literal` has no other user in the file (Plan Background fact), so the import edit is confined to removing that name from the existing import line.

### Companion test files
- `tests/shared/test_runtime_paths.py`
  - Procedure: update the Path-pinning assertions in `TestResolveSudachiDictPath` (`:131`, `:148`, `:162`, `:171`) to string equality against `str(path)` / `isinstance(result, str)`; add `test_compiled_branch_dictionary_loads_through_sudachipy` (new) and `test_sudachipy_rejects_path_dict` (new) per the Plan's REQ-004/REQ-005 fixture recipe (in-test sudachipy build_system_dic matrix/lexicon bytes, `_COMPILED_SUDACHI_DICT` + `__compiled__` simulation, `Dictionary(dict=value, config_path=<Config with SimpleOovPlugin>)`, tokenize the fixture word; negative control `pytest.raises(TypeError)` on `Dictionary(dict=Path(...))`).
  - Validation: `uv run pytest tests/shared/test_runtime_paths.py -v` passes; the fixture test tokenizes `京都`; the negative control raises `TypeError`.

## Compatibility considerations
- Consumers are only the two sudachipy call sites and the tests (Plan search record); the rag wiring tests inject sentinels and assert verbatim forwarding, so they pass unchanged (REQ-006: rag modules untouched).
- No `docs/`, `rules/`, or `skills/` file references the resolver (Plan search record); Documentation Impact is N/A.

## Security considerations
- N/A: no secrets, paths validation semantics unchanged (must-exist checks preserved).

## Rollback considerations
- Revert the single commit; no persisted state or schema is touched.

## Validation plan
- `uv run pytest tests/shared/test_runtime_paths.py -v` — all resolver tests pass on string assertions; both `FileNotFoundError` tests still name the missing path.
- `uv run pytest tests/rag/test_rag_repository.py tests/rag/ingestion/test_chunk_splitter.py -v` — pass unchanged (forwarding sentinels intact).
- `uv run python tools/check_module_size.py` — exit 0 (file stays under the default ceiling; no baseline entry).
- Full filtered suite: `uv run python tools/run_validation_gates.py --full` (the Plan's "rules/toolchain.md section 6 filtered full suite" maps to this command after the toolchain wording update).

## Completion criteria
- No `Path(` return remains in `resolve_sudachi_dict_path`; annotation is `-> str`; `Literal` import gone; all four branch tests assert string values; the compiled-branch sudachipy load test and the Path-rejection negative control pass; targeted rag tests and the filtered suite pass; `check_module_size.py` exits 0 (AC-001..AC-005).
- The rebuild/deploy/production-verification hand-off (REQ-008, Plan Phase 3) is recorded as owner-gated deploy work, not a repository test.

## Out of Scope
- `scripts/rag/repository.py` and `scripts/rag/ingestion/chunk_japanese.py` (verbatim forwarding, unedited).
- The other Path-typed resolvers in `runtime_paths.py` and their tests.
- Binary rebuild, production re-verification (`rag_run_pipeline` call), and the ingestion TypeError observation (REQ-008 deploy hand-off, owner approval).
- Sudachi dictionary selection policy, dictionary bundling, tokenizer performance.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-21 20:30 | 2026-12-21 20:35 | Files: `scripts/shared/runtime_paths.py` (annotation `-> str`, three `str()` conversions, docstring Returns, `Literal` import removed), `tests/shared/test_runtime_paths.py` (4 pinned assertions to string contract, 2 new sudachipy tests + in-test fixture helpers) |
| 2 | Add or update tests per Validation plan (companion test file) | Completed | 2026-12-21 20:35 | 2026-12-21 20:45 | Fixture recipe re-derived in `/tmp/opencode/sudachi_probe` against sudachipy 0.6.11 (upstream v0.6.11 `lex.csv`/`matrix.def` shape fetched from WorksApplications/sudachi.rs): 1707 B build, `京都` tokenizes as one morpheme under SimpleOovPlugin config; negative control raises `TypeError: argument 'dict': 'PosixPath' object cannot be cast as 'str'`. New tests pass; rag wiring tests pass unchanged (167 passed) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-21 20:45 | 2026-12-21 20:55 | ruff format/check pass; mypy (repo invocation, `scripts/shared/runtime_paths.py`) clean — a direct mypy run on the test file flags only the pre-existing pytest autouse-fixture idiom (`-> None` generator), outside the repo scan set; `run_validation_gates.py` fast: all gates pass incl. `check_module_size.py`; targeted scope via `select_cycle_tests.py` escalated to the filtered full suite: 20305 passed, 0 failed |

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
- **Requirement ID**: REQ-001 (string return in every branch), REQ-002 (annotation and docstring contract), REQ-007 (suite and size gate)
- **Source issue**: `issues/20261220-133503_ragsud001_sudachi-path-type-error.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-083034_ragsud001_sudachi-path-type-error.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-202325
- **Related target files**: `scripts/shared/runtime_paths.py`, `tests/shared/test_runtime_paths.py`
