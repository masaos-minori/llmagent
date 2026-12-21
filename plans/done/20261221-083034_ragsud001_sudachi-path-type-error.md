## Goal
- Make `scripts/shared/runtime_paths.py::resolve_sudachi_dict_path` return a value type sudachipy accepts (a string in every branch, the `"core"` literal included) so the compiled rag-pipeline and ingestion binaries tokenize Japanese instead of raising `TypeError: argument 'dict': 'PosixPath' object cannot be cast as 'str'`, and pin the contract with resolver tests plus a compiled-branch regression test that loads a real dictionary through sudachipy.

## Priority
High

## Scope
- **In-Scope**: `resolve_sudachi_dict_path` and its return annotation/docstring in `scripts/shared/runtime_paths.py`; the `TestResolveSudachiDictPath` class in `tests/shared/test_runtime_paths.py` (updated assertions plus a new compiled-branch sudachipy-acceptance test with an in-test dictionary fixture)
- **Out-of-Scope**: the two sudachipy call sites (`scripts/rag/repository.py`, `scripts/rag/ingestion/chunk_japanese.py` — they forward the resolver value verbatim and need no change); the other Path-typed resolvers in `runtime_paths.py` (config dir, registry dir, repo root; Issue Out of Scope); the binary rebuild and production re-verification (deploy remains the owner's decision; hand-off recorded in Implementation steps); Sudachi dictionary selection policy, dictionary bundling, tokenizer performance; the embed-llm 501 operational matter
- **Dependencies**: N/A: none

## Background
- Fact (HEAD `6177a79e2`, verified 2026-12-21): `resolve_sudachi_dict_path` (`scripts/shared/runtime_paths.py:125-147`) returns `Path` for the argument branch (`:139` `return Path(dict_path)`), the `LLMAGENT_SUDACHI_DICT` env branch (`:141` `return _assert_env_path(env, must_be_dir=False)`, and `_assert_env_path` returns a `Path`), and the compiled default branch (`:143-146`, `default = Path(...)` then `return default`), and the literal `"core"` only for uncompiled runs (`:147`). The return annotation is `Path | Literal["core"]` (`:127`); `Literal` is imported at `:25` and used nowhere else in the file.
- Fact: the resolver result is passed directly to `sudachipy.dictionary.Dictionary(dict=...)` at `scripts/rag/repository.py:46` (`_SudachiTokenizer._ensure_loaded`) and `scripts/rag/ingestion/chunk_japanese.py:65` (`build_sudachi_tokenizer`). No other consumer exists: a whole-word search of `resolve_sudachi_dict_path` over `scripts/`, `tests/`, `tools/`, `docs/`, `rules/`, `skills/` returns only these two call sites, `tests/shared/test_runtime_paths.py`, and the two rag wiring tests (`tests/rag/test_rag_repository.py:1017`, `tests/rag/ingestion/test_chunk_splitter.py:1252`), which monkeypatch the resolver to their own sentinel and assert verbatim forwarding.
- Step 3 reproduction (dev venv, sudachipy 0.6.11 per `uv.lock`, 2026-12-21): `Dictionary(dict=Path(file))` raises `TypeError: argument 'dict': 'PosixPath' object cannot be cast as 'str'` at the constructor call, before any file processing. `Dictionary(dict="core")` and `Dictionary(dict=<str path to a real dictionary file>, config_path=cfg)` both load. Feeding a string path whose file is not a valid dictionary crashes inside sudachipy's Rust parser (`pyo3_runtime.PanicException`), so a regression test must hand sudachipy a **real** dictionary file.
- Drift against the Issue's Background (recorded): the Issue states `LLMAGENT_SUDACHI_DICT` is unset in production so the compiled default branch executes. At HEAD, `deploy/start_agent.sh:313` exports `LLMAGENT_SUDACHI_DICT="/opt/llm/dict/system.dic"` before starting AgentREPL, and the MCP servers are agent-spawned (same script), so the rag-pipeline inherits the **env branch**. Both branches return a `Path` and crash identically, so the fix covers either; the observation on revision `f7ba8a227` predates the resolver-input block of `start_agent.sh`. `/opt/llm/dict/system.dic` exists (217374303 B).
- Step 3 fixture verification (outside the repository tree, `/tmp/opencode/sudachi_probe`, 2026-12-21): `sudachipy.sudachipy.build_system_dic(matrix, lex, output)` builds a real loadable dictionary. Accepted inputs include `bytes` for the matrix and each lexicon, so a test can hold the fixture in memory and write only the output file. The installed 0.6.11 expects the headerless 19-column CSV (upstream tag `v0.6.11` fixture `python/tests/resources/lex.csv`; the header-schema variant on sudachipy's develop series is rejected: `Invalid i16 literal left_id` at line 1) and a text matrix (`10 10` header + `a b cost` rows, upstream `matrix.def` shape). A 3-entry lexicon built successfully and loaded (1593 B `.dic`): entries for POS `名詞,普通名詞,一般` (required by the test config's `SimpleOovPlugin`), `名詞,数詞` (required by the default `JoinNumericPlugin` setup), plus the tokenize target entry. `Dictionary(dict=<str path>, config_path=cfg)` with a `Config(oovProviderPlugin=[SimpleOovPlugin...])` tokenizes correctly; the **default** config (`MeCabOovPlugin`) rejects a mini dictionary (`max grammar left_id is 10, was 5968`) because MeCab needs full-grammar ids — the production system.dic satisfies it, a CI-built mini dictionary cannot, so the test must pass the oov plugin config explicitly (recorded divergence; the exact default-config `Dictionary(dict=<path>)` form is verified only in production, Step 9 hand-off).
- Fact: `tests/shared/test_runtime_paths.py` pins the Path contract today: `assert isinstance(result, Path)` in `test_env_existing_file_is_used` and `test_dict_path_argument_wins` (`isinstance` lines at `:131` and `:162`), equality against a tmp `Path` in `test_compiled_returns_default_when_exists` (`:148`), `test_dict_path_argument_beats_environment` (`:171`), and `assert resolve_sudachi_dict_path() == "core"` in `test_unset_uncompiled_returns_core_literal` (`:141`). An autouse fixture (`:21-30`) clears `__compiled__` and the resolver env vars around every test; the compiled-branch tests simulate the marker with `rp.__dict__["__compiled__"] = True` and `monkeypatch.setattr(rp, "_COMPILED_SUDACHI_DICT", ...)` — the pattern the new regression test reuses (Issue Constraint).
- History: `git log -S "resolve_sudachi_dict_path" -- scripts/shared/runtime_paths.py` returns `a902feb76` (Nuitka packaging) and `d64301ec9` (env-first resolver), consistent with the Issue's history claim that the compiled exposure is recent.
- Size record: `scripts/shared/runtime_paths.py` is 6096 B and has no entry in `tools/check_module_size_baseline.txt`; `tools/check_module_size.py` measures every `scripts/` file against the default ceiling, so the edit stays comfortably under it. `tests/` files are not size-gated.
- Search record (Documentation Impact): a whole-word search of `resolve_sudachi_dict_path` and `LLMAGENT_SUDACHI_DICT` over `docs/` returns nothing describing the resolver's return type or precedence; the Issue's conditional Known Issue note does not apply.

- Re-verification (2026-12-21, HEAD `7a742b4be`, adversarial pass): resolver branches and test pins re-confirmed byte-identical at the quoted lines; the only cited-file change since the evidence revision is `rules/toolchain.md` (test-duration row), which does not alter the filtered-full-suite semantics this Plan relies on (`tools/run_validation_gates.py --full`).
## Problem
Every compiled entry point that tokenizes Japanese with sudachipy raises TypeError on first use: the deployed rag-pipeline `rag_run_pipeline` returns HTTP 500, and the same resolver feeds the compiled ingestion chunk splitter. Development runs mask the defect because uncompiled runs return the accepted `"core"` literal, and the test suite only pins the Path-typed contract without ever handing a Path to sudachipy.

## Reason for Change
Production RAG query tooling is broken end-to-end at the tokenizer boundary; the Path-typed contract will break any future sudachipy call site, so the type mismatch is corrected at the resolver contract level rather than patched per call site (the Issue's Reason for Change; it also settles the Issue's deferred str-versus-call-site-normalization decision toward the resolver).

## Implementation Intent
Return a string from `resolve_sudachi_dict_path` in every branch (a path string or the `"core"` literal), keeping precedence, the must-exist validation, and the `FileNotFoundError` message wording unchanged; change the return annotation to `str` and drop the now-unused `Literal` import. Update `tests/shared/test_runtime_paths.py` to the string contract and add a compiled-branch regression test that builds a real mini dictionary with `build_system_dic` and loads it through sudachipy with the resolver's returned value, plus a negative control pinning that sudachipy rejects a `Path`.

## Requirements
- `REQ-001`: `resolve_sudachi_dict_path` returns a sudachipy-accepted string in all four branches (argument, env, compiled default, uncompiled `"core"`), preserving precedence and the must-exist validation semantics, including the unchanged `FileNotFoundError` messages naming the missing path (env branch via `_assert_env_path`; compiled branch via the existing f-string).
- `REQ-002`: The return annotation is `str` and the docstring states the string contract and why (sudachipy accepts only strings); the `Literal` import (`scripts/shared/runtime_paths.py:25`, used only by the old annotation) is removed.
- `REQ-003`: The `TestResolveSudachiDictPath` tests that pin a `Path` return (`:125-171`, listed in Background) are updated to assert the string value (equality against `str(path)`, `isinstance(result, str)`); the `"core"` literal test and both missing-path raise tests keep their current assertions.
- `REQ-004`: `tests/shared/test_runtime_paths.py` gains a compiled-branch regression test: it builds a real mini dictionary via `sudachipy.sudachipy.build_system_dic` from in-test fixture bytes (headerless 19-column lexicon rows covering the POS needed by `SimpleOovPlugin` and the default `JoinNumericPlugin`, plus a `10 10` text matrix), points `_COMPILED_SUDACHI_DICT` at it, simulates `__compiled__` as the existing compiled tests do, resolves, asserts the value is a `str`, and loads it with `Dictionary(dict=value, config_path=<Config with SimpleOovPlugin>)` and tokenizes a dictionary word. The test docstring records why the explicit config is required (the default MeCab OOV plugin needs full-grammar ids; a mini dictionary cannot satisfy it; production's full system.dic does).
- `REQ-005`: `tests/shared/test_runtime_paths.py` gains the negative control: `Dictionary(dict=Path(...))` raises `TypeError` under the installed sudachipy 0.6.11, operationalizing the Issue's "stop and report if accepted value types differ".
- `REQ-006`: No dictionary-path logic enters the rag layer: `scripts/rag/repository.py` and `scripts/rag/ingestion/chunk_japanese.py` are not edited (they forward the resolver value verbatim), the two rag wiring tests keep passing unchanged, and the unrelated Path-typed resolvers in `runtime_paths.py` and their tests are untouched (import-layer contract, `skills/DESIGN.md`).
- `REQ-007`: The full filtered local suite passes after the change, and `tools/check_module_size.py` exits `0` (no baseline entry for `runtime_paths.py`; file stays under the default ceiling).
- `REQ-008`: After the code change lands, the production hand-off (rebuild the affected binaries, deploy behind the usual owner approval, re-verify a production-shaped `rag_run_pipeline` call, and observe whether the compiled agent-side chunk splitting hit the same TypeError) is recorded as a deploy hand-off step, not a repository test row (Issue Required Changes; the binary rebuild cannot run in CI).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/runtime_paths.py` | Modify `resolve_sudachi_dict_path` (`:125-147`): return a string in the argument, env, and compiled branches, annotate `-> str`, update the docstring, remove the unused `Literal` import; keep precedence, must-exist checks, and error message wording | The resolver's Path return is the single contract defect feeding both compiled sudachipy call sites | REQ-001, REQ-002, REQ-007; AC-001, AC-005 | Branch lines `:139`, `:141`, `:143-146`, `:147` and annotation `:127` quoted in Background; call sites `scripts/rag/repository.py:46`, `scripts/rag/ingestion/chunk_japanese.py:65`; 6096 B, no baseline entry (checked in Step 3) | `tests/shared/test_runtime_paths.py`, `tools/check_module_size.py` | Verified |
| `tests/shared/test_runtime_paths.py` | Modify `TestResolveSudachiDictPath`: update the Path-pinning assertions to the string contract; add the compiled-branch sudachipy-acceptance test with the in-test dictionary fixture and the Path-rejection negative control | The suite today pins the broken Path contract and never exercises it against sudachipy | REQ-003, REQ-004, REQ-005; AC-001..AC-004 | Pinned assertions `:131`, `:148`, `:162`, `:171`; marker-simulation pattern of the compiled tests; fixture recipe verified in `/tmp/opencode/sudachi_probe` (Background) | the module itself (new tests) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/repository.py` | `:46` shows the exact `Dictionary(dict=...)` call form the resolver value must satisfy; confirms no call-site change is needed | REQ-001, REQ-006 |
| `scripts/rag/ingestion/chunk_japanese.py` | `:65` the second call site; same confirmation | REQ-006 |
| `tests/rag/test_rag_repository.py` | `:1005-1024` the verbatim-forwarding test that must keep passing unchanged | REQ-006 |
| `tests/rag/ingestion/test_chunk_splitter.py` | `:1240-1267` the same pattern on the ingestion side | REQ-006 |
| `deploy/start_agent.sh` | `:313` records the production resolver input (drift record in Background); read only, not edited | REQ-008 |

## Acceptance Criteria
- `AC-001` (REQ-001, REQ-002): all `TestResolveSudachiDictPath` tests pass asserting string values; a search of the resolver function finds no `Path(` in a return position and the annotation is `str`; the `"core"` literal and both FileNotFoundError message assertions are unchanged.
- `AC-002` (REQ-003): the updated pinned tests pass against the corrected contract (env branch, argument branches, compiled equality each assert the expected string value with `isinstance(..., str)` where the old tests asserted `Path`).
- `AC-003` (REQ-004): the new compiled-branch test passes: the resolved value is a `str`, sudachipy builds the fixture dictionary and loads it from that value, and tokenizing the fixture word returns its surface form.
- `AC-004` (REQ-005): the negative-control test passes: passing a `Path` to `Dictionary(dict=...)` raises `TypeError` naming the cast.
- `AC-005` (REQ-006, REQ-007): the diff touches only the two target files; `uv run pytest tests/rag/test_rag_repository.py tests/rag/ingestion/test_chunk_splitter.py tests/shared/test_runtime_paths.py -v` passes; the full filtered suite passes; `uv run python tools/check_module_size.py` exits `0`.
- `AC-006` (REQ-008): the Plan and the implementation record state the rebuild/deploy/production-verification hand-off explicitly (owner approval), and no CI test claims to cover the compiled binary itself.

## Tests
- Updated unit tests for all four resolver branches in `tests/shared/test_runtime_paths.py` (`REQ-001`, `REQ-003`): string assertions replacing the Path pins.
- Compiled-branch regression test (`REQ-004`): `build_system_dic` mini dictionary built from in-test fixture bytes and loaded through `Dictionary(dict=<resolved value>, config_path=...)`; target word tokenizes.
- Negative control (`REQ-005`): `Dictionary(dict=Path(...))` raises `TypeError`.
- Targeted runs then the full filtered suite (`REQ-007`): `uv run pytest tests/shared/test_runtime_paths.py tests/rag/test_rag_repository.py tests/rag/ingestion/test_chunk_splitter.py -v`, then the `rules/toolchain.md` section 6 filtered full-suite command; `uv run python tools/check_module_size.py`.
- Manual production verification after rebuild and approved deploy (`REQ-008`): a production-shaped `rag_run_pipeline` call completes without the TypeError; owner decision.

## Documentation Impact
N/A: no doc requires updating. The Issue's conditional (align doc wording only if an existing doc describes the resolver) is not triggered — the Background search record shows no `docs/` file names `resolve_sudachi_dict_path` or the resolver's semantics.

## Assumptions
- The Issue's deferred decision (str from the resolver versus normalization at call sites) is resolved as: resolver returns `str`, following the Issue's Reason for Change ("corrected at the resolver contract level") and its Constraint to keep resolution centralized.
- sudachipy stays at 0.6.11 (`uv.lock` pinned); the fixture format (headerless 19-column CSV) and the Path rejection are version-specific evidence, re-checked by the negative control on upgrade.
- The str-ness of the resolver value is the complete fix for both call sites because both forward it verbatim (no other type handling at the call sites, verified in Reference Files).
- `str(dict_path)` on the argument branch is contract normalization, not defensive scope creep: the branch previously wrapped the value in `Path`, and every branch must now guarantee a string.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether production ingestion already hit the same TypeError in the compiled agent-side chunk splitting (Issue Unresolved Question) | No ingestion run was observed on 2026-12-20; nothing in the repository can confirm or deny it | Observe production after the rebuild/deploy (REQ-008 hand-off step) | False |
| UNK-02 | Which Path-typed branch executed in production on 2026-12-20 (Issue says the compiled default; env was unset then) | Production environment state at revision `f7ba8a227` | Drift resolved for HEAD (`deploy/start_agent.sh:313` exports the env var, so HEAD production runs the env branch); either way both Path branches crash identically and the fix covers both | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/runtime_paths.py` | Modify | High: the deployed compiled RAG/ingestion paths resolve through it | 2 | High (100% single author) | rsynced |
| `tests/shared/test_runtime_paths.py` | Modify | Low: test-only | 1 | High (100% single author) | rsynced |

## Design
Path B classification: two target files, a production-breaking contract change, and a new test mechanism whose fixture recipe was verified empirically in Step 3 (probe directory `/tmp/opencode/sudachi_probe`).

- Contract decision (the Issue's deferred question): the resolver returns `str`. Both alternatives satisfy the Issue's acceptance criteria, but the resolver level is chosen because the Issue's Reason for Change names the Path-typed contract as the defect, the Constraint forbids reimplementing resolution in the rag layer, and the call sites already forward verbatim — a call-site `str()` normalization would leave the contract wrong for the next consumer.
- Resolver shape: `return str(dict_path)` (argument), `return str(_assert_env_path(env, must_be_dir=False))` (env), `return str(default)` after the existing `is_file()` check (compiled), `return "core"` (uncompiled); annotation `-> str` (`Literal["core"]` is a `str` subtype, so the union collapses); docstring updated to state the returned value is "a dictionary path string or the `"core"` literal"; the `Literal` import line loses its only user and is removed. Precedence, must-exist checks, and the two FileNotFoundError messages stay byte-identical (`_assert_env_path` raises before the conversion; the compiled message is the existing f-string over the `Path`).
- Test fixture (verified recipe from Step 3): matrix bytes `"10 10\n" + "i j 0" pairs` (upstream 0.6.11 `matrix.def` shape); lexicon bytes of three headerless 19-column rows — 京都 (target entry, POS 名詞,固有名詞,地名,一般,*,*), 東 (POS 名詞,普通名詞,一般,*,*,* to satisfy `SimpleOovPlugin`'s oovPOS), 千 (POS 名詞,数詞,*,*,*,* to satisfy the default `JoinNumericPlugin` setup); `build_system_dic(matrix_bytes, [lex_bytes], str(out))` produces a 1593 B loadable `.dic`. Load call: `Dictionary(dict=value, config_path=replace(Config(oovProviderPlugin=[SimpleOovPlugin dict]), system=...))` — the `dict=` kwarg is the repository's call form (`scripts/rag/repository.py:46`); `config_path` supplies the oov plugin because the default `MeCabOovPlugin` requires full-grammar ids a mini dictionary cannot provide (verified failure: `max grammar left_id is 10, was 5968`). The divergence (default config works only for the full production system.dic) is recorded in the test docstring.
- Negative control: `pytest.raises(TypeError)` around `Dictionary(dict=Path(str(dic_file)))` — pyo3 raises the cast TypeError before any file or config processing (verified), so the assertion is order-independent and cheap.
- Why a compiled-branch load test was not done against the production `/opt/llm/dict/system.dic`: it would make a unit test host-dependent (217 MB load) and `runtime_paths` unit tests run on hosts without `/opt/llm`; the Issue's Constraint already pins the simulation pattern to the existing marker monkeypatches.
- Predictable fallout check (Step 3): consumers of the resolver are the two call sites only (search record); the rag wiring tests inject their own sentinels and assert forwarding — unchanged; no `docs/`, `rules/`, or `skills/` file references the resolver (search record); no test pins `runtime_paths.py` sizes; `tools/` does not import it; generated blocks `not affected`; tool inventory `not affected`; no Frozen Plan targets either file (checked before writing this row order).
- Validation quality baseline: unit — four branch assertions plus the two new sudachipy tests; integration — none added (the sudachipy import is already exercised by the rag suite modules); production — the exact `Dictionary(dict=<path>)` default-config form is verified only by the REQ-008 production hand-off (CI cannot compile or load the full grammar, recorded in AC-006).

## Implementation steps
1. **Phase 1: Resolver contract**
   - [ ] Rewrite `resolve_sudachi_dict_path` to return strings in all branches, update the annotation and docstring, remove the `Literal` import (`REQ-001`, `REQ-002`; File Path `scripts/shared/runtime_paths.py`)
2. **Phase 2: Test updates and new regression tests**
   - [ ] Update the Path-pinning assertions in `TestResolveSudachiDictPath` to the string contract (`REQ-003`; File Path `tests/shared/test_runtime_paths.py`)
   - [ ] Add the compiled-branch fixture test (build, resolve under simulated `__compiled__`, load via `Dictionary(dict=value, config_path=...)`, tokenize) and the Path-rejection negative control, with the divergence note in the docstring (`REQ-004`, `REQ-005`; File Path `tests/shared/test_runtime_paths.py`)
3. **Phase 3: Verification and hand-off record**
   - [ ] Run the targeted tests, `uv run python tools/check_module_size.py`, then the full filtered suite (`REQ-007`, `AC-005`; verification)
   - [ ] Confirm the diff touches only the two target files and the two rag wiring tests pass unchanged (`REQ-006`, `AC-005`; verification)
   - [ ] Record the rebuild/deploy/production-verification hand-off (owner approval) including the ingestion observation for UNK-01 (`REQ-008`, `AC-006`; File Path N/A: deploy hand-off note). Deploy hand-off: `scripts/` and `tests/` are rsynced by `deploy/deploy.sh`; the binary rebuild (`deploy/build_binaries.sh`) and the production `rag_run_pipeline` re-verification run under `skills/deploy/SKILL.md` behind the owner's approval, after this Plan's code steps land.

### Release units
N/A: no release unit (Phase 1 is validated by the branch tests, Phase 2 by the new sudachipy tests, Phase 3 by the suite and gates; the deploy hand-off is owner-gated outside the Plan)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/runtime_paths.py` | Unit, four branches | `uv run pytest tests/shared/test_runtime_paths.py -v` | All resolver tests pass on string assertions; both FileNotFoundError tests still name the missing path |
| `tests/shared/test_runtime_paths.py` | Unit, compiled-branch sudachipy load | the new fixture test | Build and load succeed; `tokenize("京都")` returns the surface form; resolved value is `str` |
| `tests/shared/test_runtime_paths.py` | Unit, negative control | the new TypeError test | `Dictionary(dict=Path(...))` raises `TypeError` |
| `scripts/rag/` modules | Regression, unchanged behavior | `uv run pytest tests/rag/test_rag_repository.py tests/rag/ingestion/test_chunk_splitter.py -v` | Pass unchanged (forwarding tests keep their sentinels) |
| `scripts/shared/runtime_paths.py` | Size gate | `uv run python tools/check_module_size.py` | Exit `0` (file well under the default ceiling) |
| Whole repository | Full filtered suite | the `rules/toolchain.md` section 6 filtered full-suite command | Pass |
| Compiled binary behavior | Manual production verification (owner-gated, outside CI) | rebuild via `deploy/`, approved deploy, one production-shaped `rag_run_pipeline` call | No TypeError; ingestion path observed for UNK-01 |

## Risks
- **Risk**: a future sudachipy upgrade changes accepted value types or the CSV fixture format, breaking the new tests → **Mitigation**: the negative control and the fixture test fail loudly on upgrade and re-run the Issue's "accepted value types" check; `uv.lock` pins 0.6.11 so any change is a deliberate dependency decision.
- **Risk**: returning `str` changes behavior for a hypothetical consumer expecting `Path` → **Mitigation**: the search record shows no consumer other than the two sudachipy call sites and the tests; the rag-layer ban on resolution logic (Constraint) prevents new Path-typed consumers.
- **Risk**: the mini-dictionary fixture drifts from the installed sudachipy's parser (header rejection, POS validation errors observed during Step 3 probing) → **Mitigation**: the fixture reproduces the upstream v0.6.11 test-resource shape, including the POS rows Step 3 found necessary (`SimpleOovPlugin` and `JoinNumericPlugin` POS), and the whole recipe is recorded in Background for re-derivation.
- **Risk**: CI passes while the production `Dictionary(dict=<path>)` default-config form stays unproven → **Mitigation**: AC-006 makes the production re-verification an explicit, owner-gated hand-off step rather than a claimed test; the form itself is unchanged from today's crashing shape apart from the value type.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Resolver contract (strings in all branches) | Completed | — | 20261221-211458 |  |
| 2 | Test updates and new regression tests | Completed | — | 20261221-211458 |  |
| 3 | Verification and hand-off record | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-202325_01_scripts_shared_runtime_paths.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-133503_ragsud001_sudachi-path-type-error.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-083034
- **Evidence revision**: 7a742b4be3288f7ebb170dc145557e930b2f0f0c
- **Related target files**: `scripts/shared/runtime_paths.py`, `tests/shared/test_runtime_paths.py` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent and Required Changes (accepted value type in every branch, unchanged precedence and error semantics) | `scripts/shared/runtime_paths.py` | 1 | AC-001, AC-005 | `tests/shared/test_runtime_paths.py` | Explicit in issue |
| REQ-002 | Issue Implementation Intent (align the returned value type; annotation and docstring carry the contract) | `scripts/shared/runtime_paths.py` | 1 | AC-001, AC-005 | `tests/shared/test_runtime_paths.py` | Explicit in issue |
| REQ-007 | Issue Acceptance Criteria (rag modules and full suite pass) | `scripts/shared/runtime_paths.py` | 1 | AC-001, AC-005 | `tests/shared/test_runtime_paths.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (update the tests that assert a Path return) | `tests/shared/test_runtime_paths.py` | 2 | AC-001, AC-002, AC-003, AC-004 | `tests/shared/test_runtime_paths.py` | Explicit in issue |
| REQ-004 | Issue Required Changes and Testing Expectations (compiled-branch regression against sudachipy) | `tests/shared/test_runtime_paths.py` | 2 | AC-001, AC-002, AC-003, AC-004 | `tests/shared/test_runtime_paths.py` | Explicit in issue |
| REQ-005 | Issue AI Implementation Instruction (stop and report if accepted value types differ) | `tests/shared/test_runtime_paths.py` | 2 | AC-001, AC-002, AC-003, AC-004 | `tests/shared/test_runtime_paths.py` | Explicit in issue |
| REQ-006 | Issue Constraints (centralized resolution) and Out of Scope (unrelated Path-typed resolvers) | N/A: verification only, no file row | 3 | AC-005 | | Explicit in issue |
| REQ-008 | Issue Required Changes and Acceptance Criteria (rebuild, deploy approval, production re-verification) | N/A: hand-off only, no file row | 3 | AC-006 | Deploy hand-off recorded in Phase 3 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-202325 -->
