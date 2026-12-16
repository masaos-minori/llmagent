## Goal
- Pin the resolver's new contract where the resolver contract lives: add the constant-equality, timeout-range, and vec-requirement cases to `tests/rag/test_config_resolution.py`, extend the named-fields case so it asserts `sqlite_vec_so`, and remove the `embed_retry` and `embed_workers` entries from the module's dict fixture, its `RagConfigImpl(` construction, and `_adapter_cfg` (REQ-010, REQ-013).

## Scope
**Release unit**: rag-side connection contract

## Assumptions
- Verified at HEAD 146f02001: the `_make_cfg` dict fixture ends at `:63` with `"rag_db_path": ":memory:"` at `:54`, `"sqlite_vec_so": "/opt/llm/sqlite-vec/vec0.so"` at `:55`, `"sqlite_timeout": 5` at `:56`, `"sqlite_busy_timeout_ms": 5000` at `:57`, `"embed_retry": 3` at `:58`, `"embed_workers": 4` at `:59`; `test_returns_rag_config_impl_directly` builds `RagConfigImpl(` at `:82-108` with the two kwargs at `:103-104`; `_adapter_cfg` is at `:208-234` with `sqlite_vec_so` at `:227` and the pair at `:228-229`, and its `:209` docstring names `build_rag_cfg_adapter`, which no longer exists in `scripts/` - `piprev014` owns that wording and this row does not rewrite it (Issue verification finding 12); `test_all_empty_required_fields_named_together` spans `:292-299` and asserts `rag_db_path`, `llm_url`, and `embed_url` in one message; `test_module_cfg_layers_below_cfg_and_fills_missing` supplies `"sqlite_timeout": 9` and asserts `result.sqlite_timeout == 9`, proving an explicit value still wins over the new constant default; the module collects 28 cases. Matches the row's Repository Evidence.
- The `mock_validator` fixture (`:66-74`) replaces `RagConfigValidator` inside `rag.config_resolution`, so the four new cases must not request it: the timeout-range case needs the real validator that seq 03 edits, and the vec case needs the real `_require_search_fields` that seq 04 edits (REQ-010, Design decision 3).
- Baselines recorded before any edit (REQ-001): collected count 28, `resolve_rag_config({})` returning `5`, `5000`, and the packaged vec path, and `rg -n "embed_retry|embed_workers" tests/rag/test_config_resolution.py` returning 6 matches (the three fixture pairs above).
- `Gated`: `plans/done/20261215-094805_piprev007_single-source-rrf-k.md` phase 2 - that Plan's eight appended cases land in this module first, and its `rrf_k` cases call `resolve_rag_config(_make_cfg({"rrf_k": ...}))`, which reads the same `_make_cfg` fixture this row edits; the recorded spans here are re-located by content (Plan `Depends on` bullets, Step 8b).

## Design decisions
- Four new cases, all unmocked, because the contract under test is the default-fill path and the startup gate, both of which the `mock_validator` fixture bypasses (REQ-010, row Reason for Modification).
- `test_sqlite_timeouts_resolve_to_db_layer_constants` (new) imports the constants from `db.config` and compares the resolved values against them, so the test fails if the rag layer re-invents its own numbers - the substitute AC-2 needs because mypy cannot prove a default value (REQ-010, AC-2).
- `test_sqlite_timeout_below_minimum_raises` (new) covers `0` and `-1` in one case, matching the existing parametrize-free named-case style of this module and the resolver's raw-dict validation at `scripts/rag/config_resolution.py:221-229` (REQ-010, REQ-003).
- The `use_search=False` vec case is asserted positively (`resolves to a `RagConfigImpl``) rather than as an absence of error text, because `scripts/rag/pipeline.py:213-214`'s early return is the production behavior that must keep working (REQ-010, AC-4).

## Alternatives considered
- Extend the existing parametrized validation cases instead of adding named ones: rejected - the four contracts have different fixtures (unmocked, constant-importing, `use_search`-gated), and folding them into the existing parametrized shapes would hide the constant-equality assertion (REQ-010).
- Assert the literals `30` and `30000` instead of the constant names: rejected - it restates the numbers this Plan exists to centralize and would keep passing if the rag layer reintroduced its own defaults (REQ-010, AC-2).
- Rewrite the `:209` docstring's stale `build_rag_cfg_adapter` reference while editing this file: rejected - `piprev014` owns that wording and this Plan's frozen scope does not include it (Issue verification finding 12).
- Delete the `sqlite_vec_so` values from the fixtures so the new cases exercise the empty default: rejected - the fixtures model a configured process, and the empty default is exercised by the dedicated new cases (REQ-010, AC-4).

## Implementation
### Target file
`tests/rag/test_config_resolution.py`

### Procedure
1. After the gated piprev007 phase 2 cases land, re-locate `_make_cfg`, `_adapter_cfg`, and the named-fields case by content rather than by the recorded spans (Plan Phase 3).
2. Delete the `"embed_retry"` and `"embed_workers"` entries from the `_make_cfg` dict, the two kwargs from the `RagConfigImpl(` construction at `:103-104`, and the two attributes from `_adapter_cfg`, keeping the surrounding key order and the `SimpleNamespace` construction shape (REQ-010, REQ-013).
3. Add `test_sqlite_timeouts_resolve_to_db_layer_constants` (new): call `resolve_rag_config({"use_search": True, "rag_db_path": "/x", "llm_url": "u", "embed_url": "e"})` with no validator mock and assert the resolved `sqlite_timeout` and `sqlite_busy_timeout_ms` equal `DEFAULT_SQLITE_TIMEOUT` and `DEFAULT_SQLITE_BUSY_TIMEOUT_MS`, adding the `db.config` import (REQ-010, AC-2).
4. Add `test_sqlite_timeout_below_minimum_raises` (new): unmocked `resolve_rag_config` with `"sqlite_timeout": 0` and with `"sqlite_timeout": -1` each raising `ValueError` whose message names `sqlite_timeout` (REQ-010, AC-3).
5. Add `test_vec_path_required_when_use_search` (new): `use_search=True` with `"sqlite_vec_so": ""` raising a message naming `sqlite_vec_so`, and `test_vec_path_not_required_when_use_search_false` (new): `use_search=False` with no vec path resolving to a `RagConfigImpl` (REQ-010, AC-4, AC-6).
6. Extend `test_all_empty_required_fields_named_together` with one assertion that the same single message also names `sqlite_vec_so`, keeping its existing three assertions byte-identical (REQ-010).
7. Run `uv run pytest tests/rag/test_config_resolution.py tests/agent/test_rag_get_cfg.py -q`, then `uv run pytest tests/rag -q` (Plan Phase 3, Validation plan).

### Method
- Unmocked `resolve_rag_config` calls in the module's existing flat-dict style, plus one extended assertion in an existing case.

### Details
- `test_module_cfg_layers_below_cfg_and_fills_missing` (`:221-236`-region, `"sqlite_timeout": 9`) must keep passing: the module_cfg layer still overrides the constant default, which is the precedence rule the documentation row states (REQ-010, seq 22).
- The `mock_validator` cases keep their fixture: with the mock in place a `sqlite_timeout` of `0` still resolves, so the range proof must live only in the unmocked cases (REQ-010).
- `resolve_rag_config` returns `RagConfigImpl`, so the constant-equality case reads attributes on the DTO; after seq 06 deletes the two DTO fields, a fixture that still supplied them would raise `TypeError`, which is why this row's fixture deletions land in the same commit as the deletions (REQ-013).

## Compatibility considerations
- This module pins the resolver contract for all three config shapes and is the file five other Frozen Plans also cite, so the edits are additive in behavior: existing 28 cases keep their assertions, and the only existing case touched gains one assertion (Affected areas, AC-2).
- The `:209` docstring stays stale until `piprev014` lands, which is a recorded, accepted residue rather than a failure this Plan must fix (Issue verification finding 12).
- The fixture deletions couple this module to seq 04 and seq 06: the dict fixture feeds `_apply_defaults`, and the `RagConfigImpl(` construction feeds the DTO directly, so landing this row before the deletions leaves inert extra keys and landing it after leaves a `TypeError` (REQ-013).

## Security considerations
- The new cases make the fail-fast behavior executable: a sub-minimum timeout and an empty extension path on the search path must abort resolution, and both are asserted with the key named in the message (AC-3, AC-6).

## Rollback considerations
- Revert with Commit 2 (seq 03, seq 04, seq 12): the constant-equality case fails against the rag-side literals and the vec-requirement cases fail against the old `_require_search_fields` tuple, so the four cases are the commit's regression detector (Plan Implementation Intent).
- The fixture deletions must revert with the DTO deletions (Commit 4), otherwise the fixtures supply fields the DTO no longer declares (REQ-013).

## Validation plan
- `uv run pytest tests/rag/test_config_resolution.py tests/agent/test_rag_get_cfg.py -q` collects 28 to 32 (measured against the piprev007 result if that Plan lands first) and is green (REQ-010, Validation plan).
- The resolved timeouts equal the imported constants, `0` and `-1` each raise naming `sqlite_timeout`, empty `sqlite_vec_so` with `use_search=True` raises naming the key, and `use_search=False` still resolves (AC-2, AC-3, AC-4, AC-6).
- `test_all_empty_required_fields_named_together` names all four fields in one message, and `test_module_cfg_layers_below_cfg_and_fills_missing` still resolves `"sqlite_timeout": 9` (AC-6, AC-2).
- `rg -n "embed_retry|embed_workers" tests/rag/test_config_resolution.py` returns no match, and `uv run pytest tests/rag -q` stays green (AC-5, AC-8).

## Completion criteria
- The four named cases exist and pass unmocked, the named-fields case asserts `sqlite_vec_so`, the three fixture pairs no longer carry the embedding keys, the `:209` docstring is untouched, and the module's collected count grows by four with zero deletions (REQ-010, REQ-013; AC-2, AC-3, AC-4).

## Out of Scope
- The `"sqlite_timeout": 1` map entry and the resolver edits themselves (seq 03, seq 04); the six validator-level cases (seq 12); the `:209` docstring wording (`piprev014`); the eight `SimpleNamespace` embedding pairs in the seven modules listed by REQ-013 that are not this module's `_adapter_cfg` (Plan Assumptions); `tests/rag/test_pipeline_db_error.py` and the stage suites, which stay green unedited (row Related Tests).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate `_make_cfg`, `_adapter_cfg`, and the named-fields case by content after the gated piprev007 phase 2 cases land | Completed | 2026-12-16 | 2026-12-16 | REQ-010; Gated: plans/done/20261215-094805_piprev007_single-source-rrf-k.md phase 2 - appends eight cases to this module and shifts every recorded span ; executed in Commits 2 and 4 (1237e6660, ecf433273); gates green at Plan Phase 5 |
| 2 | Delete the three embedding fixture pairs in the Commit 2 and Commit 4 commits the DTO deletions require | Completed | 2026-12-16 | 2026-12-16 | REQ-010, REQ-013, AC-5 ; executed in Commits 2 and 4 (1237e6660, ecf433273); gates green at Plan Phase 5 |
| 3 | Add the four named unmocked cases and the `db.config` import | Completed | 2026-12-16 | 2026-12-16 | REQ-010, AC-2, AC-3, AC-4, AC-6 ; executed in Commits 2 and 4 (1237e6660, ecf433273); gates green at Plan Phase 5 |
| 4 | Extend the named-fields case and run the resolver, agent, and rag suites | Completed | 2026-12-16 | 2026-12-16 | AC-6, AC-8 ; executed in Commits 2 and 4 (1237e6660, ecf433273); gates green at Plan Phase 5 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | piprev007 phase 2 is unexecuted at HEAD, so this module's collected count and spans must be re-measured after that Plan lands before the 28 to 32 delta is applied | Yes | 2026-12-16 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-010, REQ-013
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `tests/rag/test_config_resolution.py`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD 9bbbf3427: the gated piprev007 phase 2 cases have landed (the module collects 36, not 28: the eight `rrf_k` cases are at `:33-56` plus module-level cases at `:205-266`), so the recorded span delta becomes 36 to 40 and every recorded span was re-located by content. `_make_cfg` carries the two embedding keys at `:59-60`, the `RagConfigImpl(` construction at `:104-105`, `_adapter_cfg` at `:289-290`, and the named-fields case is at `:353-359` with its three assertions.
- Constant-equality case correction (measured): the supplied call `resolve_rag_config({"use_search": True, "rag_db_path": "/x", "llm_url": "u", "embed_url": "e"})` would, in the post-seq-04 state this same commit produces, raise from `_require_search_fields` because the absent `sqlite_vec_so` resolves to the new `""` sentinel. The case must supply a non-empty `sqlite_vec_so` value in its dict; the assertion pair on the resolved timeouts is unchanged.
- Fixture-deletion placement: deleting the two kwargs from the direct `RagConfigImpl(` construction at `:104-105` before the DTO fields exist would raise `TypeError` (all 25 DTO fields are required, probed at HEAD), so all three embedding fixture pairs land in Commit 4 together with the DTO deletions, exactly as the Plan's Phase 5 bullet lists this module's fixtures; Commit 2 adds the four cases and the extended assertion only. `test_none_rag_db_path_raises_when_use_search` keeps passing after seq 04 because its `match="rag_db_path"` substring still appears in the four-name message.
