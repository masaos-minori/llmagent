## Goal
- Make the MCP process's own fail-fast gate executable: flip the case that today asserts `sqlite_timeout = 0` is accepted into a `load()`-based rejection that names the key while `1` and `30` stay accepted, and add the case asserting the MCP DTO carries neither embedding field (REQ-012).

## Scope
**Release unit**: embedding-field surface removal

## Assumptions
- Verified at HEAD 146f02001: the module collects 39 cases; `test_falsy_present_values_are_not_treated_as_missing` spans `:102-115` and passes `{"sqlite_timeout": 0, "use_mqe": False, "rag_min_score": 0.0}` to `from_dict`, asserting `cfg.sqlite_timeout == 0` at `:113`; `TestRagPipelineConfigLoad` spans `:144-190` and `test_load_rejects_removed_rag_auth_token` (`:178-190`) is the module's existing `load()`-rejection shape - `monkeypatch.setattr(ConfigLoader, "load", fake_load)` with a payload naming the bad key, then `pytest.raises(ValueError, match="rag_auth_token")`; `test_every_supported_key_maps_to_exactly_one_field` spans `:210-241` with a 23-key raw dict containing `sqlite_timeout: 15` at `:218` and `sqlite_busy_timeout_ms: 5000` at `:219`; `test_the_dto_satisfies_the_rag_config_protocol_and_search_is_on` spans `:243-249` and asserts `hasattr(cfg, name)` for every name in `shared.types.RagConfig.__annotations__`. Matches the row's Repository Evidence.
- `rg -n "embed_retry|embed_workers" tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` returns no match at HEAD, so neither the `test_custom_values_are_mapped` dict (`:33-58`) nor the exhaustive key map (`:213-241`) carries either key: this row deletes no fixture entry, which is the Plan's correction to the Issue's inherited claim (REQ-012 verification correction).
- `from_dict` is the documented no-validation mapping layer (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:79-113`), and `load()` (`:116-130`, validation block `:120-127`) is the fail-fast gate: after Commit 2, `from_dict({"sqlite_timeout": 0})` still resolves to `0` because no range check is added to `from_dict` (Design decision 5), while `load()` raises through the shared leaf's `_INT_MINIMUMS` branch (REQ-003, REQ-012). The rejection half of the flip therefore lands on `load()`, and the requirement text's "rejected ... while `1` and `30` are accepted" is read against that split.
- `test_missing_keys_return_defaults` (`:124-129`) asserts `cfg.sqlite_timeout == 30`, which pins the MCP dataclass default at `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:49` - a value REQ-016 defers with the MCP `from_dict` follow-up, not a rag-side default claim - so that case stays byte-identical (seq 08, REQ-016).
- Baselines recorded before any edit (REQ-001): collected count 39; the flipped case currently asserts acceptance of `0`, and `TestRagPipelineConfigTypeValidation`'s three type cases (`:131-142`) already assert the `get_typed` rejections.

## Design decisions
- The flipped assertion moves into one new case named `test_sqlite_timeout_range_is_enforced_on_load` (new) rather than into `test_falsy_present_values_are_not_treated_as_missing`: that case's contract is "a present falsy value is not treated as missing", which stays true for `use_mqe` and `rag_min_score` and is no longer the contract for a range-validated key, so folding a rejection assertion into it would contradict its name while the requirement's flip is preserved by the new case plus the deletion of the acceptance assertion (REQ-012).
- `test_falsy_present_values_are_not_treated_as_missing` keeps its `use_mqe: False` and `rag_min_score: 0.0` pairs and loses only the `sqlite_timeout` pair and its assertion, with a one-line comment naming the case that now owns the `sqlite_timeout` contract - the surviving falsy proof is what the case exists for (REQ-012).
- The new acceptance assertions use `1` and `30` at the `from_dict` level, because REQ-012 names exactly those values and `1` is the boundary seq 03 registers in `_INT_MINIMUMS`, so the pair brackets the boundary against the value the shipped `config/rag_pipeline_mcp_server.toml` states (REQ-011, REQ-012).
- The no-embedding-field case asserts `not hasattr(RagPipelineConfig(), name)` for both keys rather than inspecting `__dataclass_fields__`, matching the parity case's existing `hasattr` style in this module; the guard module (seq 15) is where the `__dataclass_fields__` assertion lives (REQ-012, REQ-014).

## Alternatives considered
- Assert that `from_dict` itself rejects `sqlite_timeout = 0`: rejected - Design decision 5 keeps range rules in `RagConfigValidator` and the typed path, and `from_dict` documents no validation, so the assertion would fail against a correct implementation (Design decision 5, REQ-012).
- Delete the falsy case entirely because its `sqlite_timeout` half is now wrong: rejected - `use_mqe` and `rag_min_score` falsy survival is an independent contract the Issue's "none deleted" instruction protects (REQ-012).
- Add the two embedding keys to the exhaustive key map so the map "covers" them: rejected - after seq 08 the DTO has no such field, and `values[key] == expected` would raise `KeyError`; the manifest exclusion (seq 09) is where those keys are accounted for (REQ-008, REQ-012).
- Assert `cfg.sqlite_timeout == 30` as the MCP acceptance proof instead of `30` plus `1`: rejected - `30` alone cannot show the boundary, and the `:124-129` case already covers the default (REQ-012).

## Implementation
### Target file
`tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`

### Procedure
1. In the Commit 4 commit, add `test_the_dto_carries_no_embedding_keys` (new) asserting `not hasattr(RagPipelineConfig(), "embed_retry")` and `not hasattr(RagPipelineConfig(), "embed_workers")` (REQ-012, AC-5).
2. In the Commit 2 commit, add `test_sqlite_timeout_range_is_enforced_on_load` (new) in `TestRagPipelineConfigLoad`, in the `test_load_rejects_removed_rag_auth_token` shape: `monkeypatch.setattr(ConfigLoader, "load", fake_load)` returning `{"llm_url": "http://from-toml", "sqlite_timeout": 0}`, then `pytest.raises(ValueError, match="sqlite_timeout")` around `RagPipelineConfig.load()` (REQ-012, AC-3).
3. Extend that new case with the acceptance half: assert `RagPipelineConfig.from_dict({"sqlite_timeout": 1}).sqlite_timeout == 1` and `RagPipelineConfig.from_dict({"sqlite_timeout": 30}).sqlite_timeout == 30` (REQ-012).
4. In the same Commit 2 commit, edit `test_falsy_present_values_are_not_treated_as_missing`: delete the `"sqlite_timeout": 0` entry and the `assert cfg.sqlite_timeout == 0` line, keep `use_mqe: False` and `rag_min_score: 0.0` with their assertions byte-identical, and add a one-line comment pointing at the new case for the `sqlite_timeout` contract (REQ-012).
5. Leave the `test_custom_values_are_mapped` dict (`:33-58`), `test_every_supported_key_maps_to_exactly_one_field` (`:210-241`), `test_missing_keys_return_defaults` (`:124-129`), and `test_the_dto_satisfies_the_rag_config_protocol_and_search_is_on` (`:243-249`) byte-identical (REQ-012).
6. Run `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py -q` and confirm the collected count moves 39 to 41 with zero case deletions (Plan Phase 5, Validation plan).

### Method
- One `load()`-based rejection case in the module's existing monkeypatched-`ConfigLoader` shape, two `from_dict` acceptance assertions inside it, one assertion-pair case, and one two-line deletion from the falsy case.

### Details
- The new rejection case must not mock `RagConfigValidator`: the proof is that the shared leaf reaches the MCP loader, which only holds when `load()`'s own validator call runs (REQ-003, REQ-012).
- `from_dict` raises `ValueError` for a wrong type (`tools/_shared_config_helpers.py`'s `get_typed`), which is why `TestRagPipelineConfigTypeValidation` (`:131-142`) already covers type rejection and this row adds only the range contract (row Repository Evidence).
- `tests/conftest.py:38-40` puts `scripts/` and `tools/` on `sys.path`, so `ConfigLoader` and `RagPipelineConfig` import through the module's existing import block with no new path handling (row Related Tests).

## Compatibility considerations
- Blast radius is low and confined to this module: the MCP DTO, posture fingerprint, and health payload are edited by seq 08, and the parity case keeps them consistent with the protocol seq 06 narrows (Affected areas).
- The row's two halves are gated differently: the rejection case is coupled to Commit 2 (seq 03's `_INT_MINIMUMS` entry) and the no-embedding-field case to Commit 4 (seq 08's field deletions), so the module's two edits land in two different commits while staying one row's scope (Plan Implementation Intent).
- The exhaustive key map keeps its `sqlite_timeout: 15` and `sqlite_busy_timeout_ms: 5000` entries: `15` is above the new minimum, so `from_dict`'s no-validation path and the map's `values[key] == expected` assertion both stay green (REQ-012, AC-2).
- Five Frozen Plans also touch this module's neighbors, none of them this module: the Plan's nine recorded overlaps do not include `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` (Plan Assumptions, Step 8b).

## Security considerations
- The new case proves the MCP process cannot start with a `sqlite_timeout` of `0`, which is the configuration shape that would open the query database with no busy-wait tolerance; the message names the key so an operator can fix the TOML line (AC-3, AC-6).
- The no-embedding-field case keeps the MCP config object from silently regrowing an unread setting that the shipped TOML does not state (AC-5).

## Rollback considerations
- The rejection case reverts with Commit 2 and the no-embedding-field case with Commit 4: reverting seq 03 alone makes the rejection case fail, and reverting seq 08 alone makes the no-embedding-field case fail, so each half's coupling is detected by the suite (Plan Implementation Intent, REQ-014).

## Validation plan
- `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py -q` collects 41 (39 plus the two new cases) and is green, with zero case deletions (REQ-012, Validation plan).
- `RagPipelineConfig.load()` with a `sqlite_timeout = 0` payload raises a `ValueError` whose message contains `sqlite_timeout`, and `1` and `30` resolve through `from_dict` (REQ-012, AC-3).
- `test_the_dto_satisfies_the_rag_config_protocol_and_search_is_on` stays green, which requires seq 06 and seq 08 to have landed together (AC-5).
- `rg -n "embed_retry|embed_workers" tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` still returns no match, and `uv run pytest tests/mcp_servers/rag_pipeline -q` plus `uv run mypy scripts` are green (AC-5, AC-8).

## Completion criteria
- The two new cases exist and pass, `test_falsy_present_values_are_not_treated_as_missing` retains its `use_mqe` and `rag_min_score` proof without the `sqlite_timeout` assertion, the fixtures and the exhaustive key map are byte-identical, and the module collects 41 green cases with no deletion (REQ-012; AC-3, AC-5).

## Out of Scope
- The MCP DTO field deletions and the `:69-70` comment rewrite (seq 08); the `_INT_MINIMUMS` entry (seq 03); the validator-level and resolver-level range cases (seq 11, seq 12); the manifest exclusions (seq 09); `test_missing_keys_return_defaults`' `sqlite_timeout == 30` assertion and `from_dict`'s `30` and `30000` default restatements, which REQ-016 hands to the follow-up issue (REQ-016); the new removal-guard module (seq 15).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the 39-case collection and the empty `embed_retry\|embed_workers` module scan before editing | Completed | 2026-12-16 | 2026-12-16 | REQ-001, REQ-012 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 2 | Add `test_sqlite_timeout_range_is_enforced_on_load` (new) and strip the `sqlite_timeout` pair from the falsy case in the Commit 2 commit | Completed | 2026-12-16 | 2026-12-16 | REQ-012, REQ-003, AC-3 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 3 | Add `test_the_dto_carries_no_embedding_keys` (new) in the Commit 4 commit with seq 08 | Completed | 2026-12-16 | 2026-12-16 | REQ-012, REQ-007, AC-5 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 4 | Run the MCP suite (39 to 41 collected) plus mypy and the contract-drift gate | Completed | 2026-12-16 | 2026-12-16 | AC-3, AC-5, AC-8 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-012
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD cdd759d8f: the module collects 39; `test_falsy_present_values_are_not_treated_as_missing` carries the `"sqlite_timeout": 0` entry plus `assert cfg.sqlite_timeout == 0` exactly as recorded; `TestRagPipelineConfigLoad` exists with `test_load_rejects_removed_rag_auth_token` as the shape to copy; `load()` does run the real `RagConfigValidator` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:120-127`), so the new `load()`-range case passes against the Commit 2 map entry already landed.
- Procedure step-2/4 commit placement recorded as superseded: Commit 2 landed without this row, and the module's `from_dict`-level falsy case stayed green because `from_dict` does not consult the validator; the five failures the validator entry caused were in the sibling service/lifespan modules, fixed in a recorded fixup commit (see seq 04 Execution Result). Steps 2 to 4 therefore land with this row's Commit 4 batch rather than a retroactive Commit 2 amendment.
