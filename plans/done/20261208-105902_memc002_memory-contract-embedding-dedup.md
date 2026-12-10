## Goal
- Keep only live Episodic Memory APIs and settings, reject malformed embeddings before they reach vector storage, make optional-vector degradation distinct from database failure in retrieval, and make repository/branch-scoped exact-hash dedup independent of a top-k window.

## Priority
High

## Scope
- **In-Scope**: Remove `ConsistencyReport`, `MemoryMaintenanceResult`, the `memory_max_inject_semantic` setting (field, validator, builder, display, config key, tests) and the unused `memory_type` KNN argument; validate embeddings (element count, element type rejecting `bool`, finiteness) through the shared helper; cause-aware FTS fallback; full-scope exact-hash lookup; repository/branch filtering that no longer drops eligible KNN hits; explicit score semantics; regeneration of the manifest and generated references through their owner tool; regression tests.
- **Out-of-Scope**: DB DDL, schema mode and recovery (memc001 Plan); the retention recurrence step and scheduler; context budget and injection safety; the curated design pages; creating new service modules; choosing a recurrence-step value; wiring the Memory services into the Agent runtime.
- **Dependencies**: waits on the vector-schema-mode Plan (memc001) for the `session_vector_enabled` contract and on the RAG embedding-validation Plan (ragrem009) for the shared validation helper. Receives config and validator handoff from the retention ledger Plan (memc003) only after owner approval of a recurrence step. Blocks the design-reconcile Plan (memc005) and the documentation-gate Plan (memc006).
  - **Depends on**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md | phase all | retrieval and write fallback key off the `session_vector_enabled` mode and the helper property that Plan adds; `retriever.py` and `store.py` are read-only there
  - **Depends on**: plans/20261207-065349_ragrem009_rag-embedding-validation.md | phase 1 | reuse the shared vector validation helper (`scripts/shared/vector_validation.py`) instead of adding parallel validation logic

## Background
Verified 2026-12-08: `ConsistencyReport` and `MemoryMaintenanceResult` have no caller outside the package re-export and the manifest; `memory_max_inject_semantic` has only display, validator and test readers and no injection consumer; `_fetch_embedding` accepts any non-empty list and converts with `float()`, so `True`, `nan` and `inf` pass; the dimension check in `_floats_to_blob` runs only when `expected_dim` is given and the KNN path omits it; `HybridRetriever.search` treats every `sqlite3.OperationalError` as FTS fallback; the KNN query filters repository and branch after the `k` bound; `_find_exact_hash_duplicate` reads `search_events` with its default `limit=10`. The generated reference drift check is two-way (manifest-vs-source and block-vs-manifest), so a removed public class requires regenerated manifest and reference.

Re-verified 20261210 (post-freeze drift check): both `Depends on` Plans are implemented. The shared helper exists at `scripts/shared/vector_validation.py` (see UNK-01 for its signature) and `scripts/db/store_protocols.py` keeps `QWEN3_EMBEDDING_DIMS = 1024`, `get_embedding_dims()` (line 27) and `validate_embedding_blob()` (line 37). The mode contract exists as `DbConfig.session_vector_enabled` (`scripts/db/config.py:48`) and the `SQLiteHelper.session_vector_enabled` property (`scripts/db/helper.py:304`), and `scripts/agent/memory/write_ops.py` `save_event` (line 73) is still the single embedding write path, gating the `episodic_events_vec` insert (lines 128-129) through that property. `scripts/db/session_consistency.py` counts stored-vector faults through `validate_embedding_blob` (line 167). Two citations shifted because the memc001 Plan inserted lines above them: `config/agent.toml` (128 to 134) and `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` (200 to 201); the table rows were corrected.

## Problem
Malformed embeddings can reach vector storage, database defects are reported as normal FTS fallback, exact duplicates outside the 10 newest events are missed, eligible KNN hits can be dropped by post-KNN scoping, and compatibility-only interfaces blur the live contract.

## Reason for Change
Correctness of stored memory and of dedup depends on this, and the curated design and generated reference work must be written against a settled contract.

## Implementation Intent
Delete only confirmed-unused interfaces, route embedding validation through the shared helper (no new validation logic), classify fallback by cause (vector capability absent by design is degradation; schema, SQL or integrity failure raises), iterate the repository/branch scope for exact-hash lookup, and widen the KNN candidate bound until enough in-scope hits are found or the vector table is exhausted.

## Requirements
- `REQ-001`: Remove `ConsistencyReport`, `MemoryMaintenanceResult`, `memory_max_inject_semantic` (field, validator, builder read, display row, config key) and the unused `memory_type` KNN argument, with all callers and tests; the removed key stays rejected as an unknown key.
- `REQ-002`: Reject non-finite values, booleans, non-numeric elements and wrong dimensions before any vector use (provider response, blob packing, KNN query) by calling the shared validation helper; no parallel validation logic is added.
- `REQ-003`: Replace the broad `OperationalError` fallback with a cause-aware decision: a vector capability that is absent by design (mode disabled, missing vec table or module) is FTS-only degradation; any other database error is raised.
- `REQ-004`: Detect an exact-hash duplicate across the whole repository and branch scope with a store accessor that iterates in batches, independent of a ranking limit.
- `REQ-005`: Make repository/branch filtering of KNN candidates not drop eligible hits: widen the candidate bound up to the vector row count before filtering.
- `REQ-006`: State the score semantics explicitly: an FTS-only score and an RRF score are not comparable; ordering is meaningful only within one retrieval mode.
- `REQ-007`: Add regression tests for malformed embeddings, false-negative dedup, duplicate hashes, fallback classification, KNN scoping, and the removed names.
- `REQ-008`: Regenerate the manifest and generated references only through `tools/generate_reference_table.py`, update the hand-written key table, and run the validation gates.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 validation passed at 20261208: every row `Verified`,
paths audited by `finalize_plan.py`; see `rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze)).
Amended 2026-12-10 (fallout): added registry/manifests/agent_api.yaml — The manifest-vs-source half of the two-way drift check fails once `validate_memory_max_inject_semantic` is deleted from `scripts/agent/services/config_validators.py` while this manifest still lists it.

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Remove the `memory_max_inject_semantic` field and its validator call | Setting has no injection consumer | REQ-001 / AC-001 | `scripts/agent/config_dataclasses.py` line 229 (field) and line 92 (`validate_memory_max_inject_semantic as _v_mem_mis`); 19977 B (checked in Step 3) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/services/config_validators.py` | Delete `validate_memory_max_inject_semantic` | Dead after the field is removed | REQ-001 / AC-001 | `scripts/agent/services/config_validators.py` lines 308-312; `scripts/agent/services/config_field_registry.py` has no entry for the key (rg), so the Issue's registry target is not a row (checked in Step 3) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_section_builders.py` | Remove the key read (lines 256-257) and the constructor argument (line 314) | Builder must not read a removed field | REQ-001 / AC-001 | `scripts/agent/config_section_builders.py` lines 253-318 (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/commands/cmd_config_display.py` | Remove the `max_inject_semantic` display row (line 148) | Display reads the removed field | REQ-001 / AC-001 | `scripts/agent/commands/cmd_config_display.py` line 148 (checked in Step 3) | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `config/agent.toml` | Remove `memory_max_inject_semantic = 5` (line 134) | A deployed key that is no longer a field is rejected as unknown | REQ-001 / AC-001 | `config/agent.toml` line 134 (re-verified 20261210 after the memc001 Plan added keys above it; was line 128 at freeze); `scripts/agent/production_config_validator.py` derives accepted keys from dataclass fields (lines 175-213) | N/A: documentation or test row | Verified |
| `scripts/agent/memory/models.py` | Delete `ConsistencyReport` (line 101) and `MemoryMaintenanceResult` (line 110); document the score semantics on `EpisodicHit` | No production caller; stale table names in the docstring | REQ-001, REQ-006 / AC-001, AC-006 | `rg -w` finds the two names only in `scripts/agent/memory/__init__.py`, `registry/manifests/memory_api.yaml` and `docs/23_agent/agent_11_04_memory-module-reference-generated.md` (checked in Step 3) | `tests/agent/memory/test_memory_types.py` | Verified |
| `scripts/agent/memory/__init__.py` | Remove the `ConsistencyReport` import (line 31) and `__all__` entry (line 56) | Re-export of a deleted class | REQ-001 / AC-001 | `scripts/agent/memory/__init__.py` lines 31 and 56 (checked in Step 3) | `tests/agent/memory/test_memory_types.py` | Verified |
| `scripts/agent/memory/mapper.py` | Make `_floats_to_blob` validate through the shared helper with the configured dimension when `expected_dim` is `None` | The dimension check is optional and non-finite and boolean values are packed | REQ-002 / AC-002 | `scripts/agent/memory/mapper.py` lines 21-31; `scripts/agent/memory/retriever.py` line 186 calls it without a dimension (checked in Step 3) | `tests/agent/memory/test_mapper.py` | Verified |
| `scripts/agent/memory/embedding_client.py` | Validate the provider response with the shared helper in `_fetch_embedding` and return `INVALID_RESPONSE` on failure | Response accepts any non-empty list and `float()` conversion | REQ-002 / AC-002 | `scripts/agent/memory/embedding_client.py` lines 55-78 (checked in Step 3) | `tests/agent/memory/test_embedding_client.py` | Verified |
| `scripts/agent/memory/store.py` | Add a batched `iter_events(repository, branch, batch_size)` accessor for the full scope | `search_events` is ranked and limited (default 10) | REQ-004 / AC-004 | `scripts/agent/memory/store.py` lines 60-100 (`search_events`, `limit: int = 10`) (checked in Step 3) | `tests/agent/memory/test_memory_store.py` | Verified |
| `scripts/agent/memory/retriever.py` | Cause-aware fallback; skip KNN when the mode is disabled; widen the KNN bound; drop `memory_type` | Broad `OperationalError` catch (line 286), post-KNN filtering (lines 188-190), unused `memory_type` (lines 174, 182, 306, 312) | REQ-001, REQ-003, REQ-005 / AC-001, AC-003, AC-005 | `scripts/agent/memory/retriever.py` lines 165-312; 11141 B so under the 32768 B gate (checked in Step 3) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Use `iter_events` in `_find_exact_hash_duplicate`; drop `memory_type=None` from the KNN call (line 193) | Exact dedup compares only the 10 newest events | REQ-001, REQ-004 / AC-001, AC-004 | `scripts/agent/memory/ingestion.py` lines 123, 157-173, 191-195 (checked in Step 3) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `tests/agent/test_config_dataclasses.py` | Remove the negative-value test for the removed field (lines 517-521) | Pins the removed validator | REQ-001 / AC-001 | `tests/agent/test_config_dataclasses.py` lines 517-521 (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/agent/test_config_builders.py` | Remove the key from the builder fixtures and the negative-value case (lines 236, 296, 765-767) | Pins the removed key | REQ-001 / AC-001 | `tests/agent/test_config_builders.py` lines 236, 296, 765-767 (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/agent/commands/test_agent_cmd_config.py` | Remove the attribute set (line 241) and any display assertion | Pins the removed field | REQ-001 / AC-001 | `tests/agent/commands/test_agent_cmd_config.py` line 241 (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/agent/test_production_config_validator.py` | Add a case that `memory_max_inject_semantic` is rejected as an unknown key | Removed key must stay rejected | REQ-001 / AC-001 | `tests/agent/test_production_config_validator.py` lines 179-209 show the unknown-key assertion pattern (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/agent/memory/test_mapper.py` | Add non-finite, boolean and wrong-dimension cases for `_floats_to_blob` | Cover REQ-002 and REQ-007 | REQ-002, REQ-007 / AC-002, AC-007 | `tests/agent/memory/test_mapper.py` exists (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/agent/memory/test_embedding_client.py` | Add malformed-response cases (nan, inf, bool, string, wrong length) | Cover REQ-002 and REQ-007 | REQ-002, REQ-007 / AC-002, AC-007 | `tests/agent/memory/test_embedding_client.py` exists (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/agent/memory/test_memory_store.py` | Add `iter_events` tests (batch boundaries, scope isolation) | Cover REQ-004 | REQ-004, REQ-007 / AC-004, AC-007 | `tests/agent/memory/test_memory_store.py` lines 132-137 build the store (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Add fallback classification, widened-KNN scoping, vector-disabled and score-semantics tests; update the `memory_type` call (line 593) | Cover REQ-003, REQ-005, REQ-006 | REQ-003, REQ-005, REQ-006, REQ-007 / AC-003, AC-005, AC-006, AC-007 | `tests/agent/memory/test_memory_retriever.py` lines 223-233, 593 (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/agent/memory/test_memory_vec_session.py` | Drop the `memory_type` argument in the KNN calls (lines 101-118) and remove the type-filter assertion | Pins the removed argument | REQ-001, REQ-005 / AC-001, AC-005 | `tests/agent/memory/test_memory_vec_session.py` lines 101-118 (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/agent/memory/test_memory_layer.py` | Add exact-hash dedup tests beyond the 10-event window and for duplicate hashes | Cover REQ-004 | REQ-004, REQ-007 / AC-004, AC-007 | `tests/agent/memory/test_memory_layer.py` is the ingestion test module (rg `MemoryIngestionService`) (checked in Step 3) | N/A: documentation or test row | Verified |
| `registry/manifests/memory_api.yaml` | Regenerate with `uv run python tools/generate_reference_table.py --manifests` (never by hand) | Two-way drift check fails after the class removal and the new public accessor | REQ-008 / AC-008 | `registry/manifests/memory_api.yaml` lines 145-155 list the removed classes; `tools/generate_reference_table.py` lines 13-14 define `--manifests` and `--check` (checked in Step 3) | N/A: documentation or test row | Verified |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Regenerate through the owner tool; protected body is never hand-edited | Lists the removed classes (lines 69-70) | REQ-008 / AC-008 | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` lines 69-70 (checked in Step 3) | N/A: documentation or test row | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Regenerate through the owner tool | Lists `validate_memory_max_inject_semantic` (line 126) | REQ-008 / AC-008 | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` line 126 (checked in Step 3) | N/A: documentation or test row | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Remove the key from the Memory key list (line 60) and the key table row (line 201) | Documents a removed key | REQ-008 / AC-008 | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` lines 60 and 201 (re-verified 20261210 after the memc001 Plan added a row above it; the table row was 200 at freeze) | N/A: documentation or test row | Verified |
| `registry/manifests/agent_api.yaml` | Regenerate with `uv run python tools/generate_reference_table.py --manifests` (never by hand); the `--manifests` pass rewrites every manifest, including this one, which lists the deleted validator. | The manifest-vs-source half of the two-way drift check fails once `validate_memory_max_inject_semantic` is deleted from `scripts/agent/services/config_validators.py` while this manifest still lists it. | REQ-008 / N/A: none cites REQ-008 | `registry/manifests/agent_api.yaml` lines 1053-1055 list `validate_memory_max_inject_semantic` (name, signature, summary); `tools/generate_reference_table.py` docstring: `--manifests` writes `registry/manifests/*.yaml` | N/A: generated artifact, checked by `tools/generate_reference_table.py --check` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/vector_validation.py` | Shared helper created by the RAG embedding-validation Plan; its final signature is read when the procedure is generated | REQ-002 |
| `scripts/db/store_protocols.py` | `get_embedding_dims()` and `validate_embedding_blob` supply the expected dimension and stored-blob contract | REQ-002 |
| `scripts/agent/production_config_validator.py` | Derives accepted keys from dataclass fields, so removal alone rejects the key | REQ-001 |
| `scripts/agent/memory/exceptions.py` | `MemoryStorageError` is the existing failure type for a raised database error | REQ-003 |
| `scripts/agent/memory/rrf.py` | RRF score is the merged-mode score whose semantics are documented | REQ-006 |
| `scripts/agent/memory/scoring.py` | FTS-only score source whose semantics are documented | REQ-006 |
| `scripts/agent/memory/write_ops.py` | `save_event` is the single embedding write path (read-only here; mode handling is in the memc001 Plan) | REQ-002 |
| `scripts/db/session_consistency.py` | Read-only: stored-vector dimension and finiteness counters use `validate_embedding_blob` | REQ-002 |
| `tools/generate_reference_table.py` | Owner tool for the manifest and generated references | REQ-008 |
| `docs/00_governance/governance_01_documentation-policy.md` | Documentation placement rules for the key table edit | REQ-008 |

## Acceptance Criteria
- `AC-001` (REQ-001): No reference to `ConsistencyReport`, `MemoryMaintenanceResult`, `memory_max_inject_semantic` or the `memory_type` KNN argument remains in `scripts/`, `tests/` or `config/`; the production config validator rejects `memory_max_inject_semantic` as an unknown key.
- `AC-002` (REQ-002): A provider response or blob with `nan`, `inf`, a boolean, a non-numeric element or a wrong length never reaches storage or a KNN query; the validation is the shared helper's, with no duplicated rule in `scripts/agent/memory/`.
- `AC-003` (REQ-003): A missing vec table, missing vec0 module or disabled mode yields FTS-only results with `last_retrieval_mode == "fts_only"`; any other `sqlite3.OperationalError` is raised and not counted as fallback.
- `AC-004` (REQ-004): An exact duplicate that is older than the 10 newest events of the same repository and branch is detected; an identical content in another repository or branch is not.
- `AC-005` (REQ-005): With more out-of-scope neighbors than `limit` ahead of an in-scope one, the in-scope hit is still returned up to the vector row count.
- `AC-006` (REQ-006): The `EpisodicHit.score` documentation and a test state that FTS-only and RRF scores are not comparable across modes.
- `AC-007` (REQ-007): The new regression tests fail on the pre-change code and pass after; the memory and config test packages stay green.
- `AC-008` (REQ-008): `uv run python tools/generate_reference_table.py --check` exits 0, the hand-written key table no longer lists the key, and `uv run python tools/run_validation_gates.py` exits 0.

## Tests
- REQ-001: `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/test_production_config_validator.py`.
- REQ-002: `tests/agent/memory/test_mapper.py`, `tests/agent/memory/test_embedding_client.py`.
- REQ-003, REQ-005, REQ-006: `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_vec_session.py`.
- REQ-004: `tests/agent/memory/test_memory_store.py`, `tests/agent/memory/test_memory_layer.py`.
- REQ-007, REQ-008: `uv run pytest tests/agent tests/db` and the validation gates.

## Documentation Impact
Yes. REQ-008 drives the removal of the key from the hand-written Agent configuration page (located through `docs/00_index.md` Document References by Task) and the regeneration of the two generated references through their owner tool. API and setting description changes for the curated Memory pages are handed to the design-reconcile Plan (memc005); the documentation-gate Plan (memc006) verifies the drift-free state.

## Assumptions
- Exact dedup scope is repository plus branch, matching the current `search_events` filters; the owner has not approved a different scope (non-blocking, the procedure only changes the accessor arguments).
- The expected embedding dimension is `get_embedding_dims()` (a code-level constant, `scripts/db/store_protocols.py`); `MemoryStore.embed_dim` stays as a test hook and defaults to that constant at the validation boundary.
- Removing `memory_max_inject_semantic` is the confirmed-unused cleanup the Issue allows: the only readers are display, validator, builder and tests, and `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` states no injection consumer applies it.
- The vec0 `k` bound cannot filter by repository or branch without a partition key, which would change the persisted schema; widening `k` is the approach that needs no schema change (alternative rejected).
- Overlap judgment (Step 8b, compatible): the memc001 Plan also edits `config/agent.toml` (adds a key), `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` (adds a table row) and `tests/agent/memory/test_memory_vec_session.py` (adds disabled-mode cases) while this Plan removes a different key, row and argument; it is a sequencing dependency recorded through `Depends on`. The RAG validation Plans edit `scripts/db/store_protocols.py`-adjacent code; this Plan runs after both through `Depends on`, so the edits are sequential, not competing.
- The Memory services are not constructed in production code (rg, `Needs confirmation` for dynamic wiring); wiring is out of scope by user decision, so the fixes are verified at module and test level.
- Post-freeze overlap report (20261210, `tools/check_plan_target_overlaps.py`): besides the memc001 Plan, `plans/20261209-201423_test002_embedding-dimension-pins.md` is also `Frozen` and targets `config/agent.toml`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md`. Designs verified compatible: that Plan adds the `memory_embed_dim` key, field, builder read, validator, fixture entry and key-table row, while this Plan removes `memory_max_inject_semantic` from the same locations; no shared symbol or key is edited by both, and neither Plan's `Acceptance criteria` names the other's key. `scripts/agent/services/config_field_registry.py` is a target there but only an evidence reference here (`no entry for the key`), so this Plan edits no file that Plan adds an entry to.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Final signature and error type of the shared validation helper | Resolved 20261210: `scripts/shared/vector_validation.py` exists. `first_element_violation(values: Sequence[object], expected_dims: int | None = None) -> VectorViolation | None`, `blob_violation(blob: object, expected_dims: int, *, check_finite: bool = True) -> VectorViolation | None`, `VectorFault` (StrEnum: `LENGTH`, element faults) and the `VectorViolation` dataclass. The helper never raises and never carries vector contents; each call site keeps its own exception type. | Read the file when generating procedures for `mapper.py` and `embedding_client.py`; the dependency gates this | False |
| UNK-02 | Approved scope of exact dedup (repository, branch, session) | No owner decision recorded | Owner confirms; default repository plus branch per Assumptions | False |
| UNK-03 | Performance of a full-scope iteration at large event counts | No event-count data; retention caps growth | Batch iteration with early exit; measure with a synthetic 10k-event test in the procedure | False |
| UNK-04 | Whether the Memory services are wired into the Agent runtime | No construction site found in `scripts/` outside `scripts/agent/memory/` | Owner confirms intent in the design-reconcile Plan; no wiring is added here | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Modify | Medium: MemoryConfig is read widely | 21 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_validators.py` | Modify | Low | 12 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/config_section_builders.py` | Modify | Medium | 15 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_config_display.py` | Modify | Low | 7 | High (94% single author) | not applicable (rsynced) |
| `config/agent.toml` | Modify | Medium: stale deployed config would be rejected | 25 | High (98% single author) | existing cp line at deploy/deploy.sh:152; no change needed |
| `scripts/agent/memory/models.py` | Modify | Low | 3 | High (88% single author) | not applicable (rsynced) |
| `scripts/agent/memory/__init__.py` | Modify | Low | 1 | High (83% single author) | not applicable (rsynced) |
| `scripts/agent/memory/mapper.py` | Modify | Medium: used by write and KNN paths | 2 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/memory/embedding_client.py` | Modify | Medium | 0 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/memory/store.py` | Modify | Low | 5 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/memory/retriever.py` | Modify | Medium: only production caller is ingestion | 3 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/memory/ingestion.py` | Modify | Low | 4 | High (92% single author) | not applicable (rsynced) |
| `tests/agent/test_config_dataclasses.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_config_builders.py` | Modify | Low | 20 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_production_config_validator.py` | Modify | Low | 14 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_mapper.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_embedding_client.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_store.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_vec_session.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/memory_api.yaml` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | 23 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Not assessed (amendment 2026-12-10) | N/A | N/A | Not assessed (amendment 2026-12-10) |

## Design
Decisions: (1) validation lives in the shared helper (RAG Plan) and is called at three memory boundaries (provider response, blob packing, KNN query); rejected: a memory-local validator (parallel logic the Issue forbids). (2) Fallback classification: the retriever consults the session mode first (no query in the disabled mode); on `sqlite3.OperationalError` it treats only the messages `no such table: episodic_events_vec` and `no such module: vec0` as degradation and re-raises anything else wrapped in `MemoryStorageError`; rejected: catching nothing (breaks the approved operational fallback). (3) KNN scoping: repeat the KNN with `k = limit`, then doubling up to the vec row count while fewer than `limit` in-scope rows return; rejected: vec0 partition key (persisted schema change). (4) Exact dedup: `MemoryStore.iter_events` yields batches ordered by `event_time` descending, `_find_exact_hash_duplicate` stops at the first normalized-hash match; no stored hash column is added (schema change avoided). (5) Score semantics are documentation plus a test, no behavior change. Consumer scan (`tools/scan_change_consumers.py`, seed `memory_max_inject_semantic`): direct hits are rows 1-5, 13-16 and 26; `ConsistencyReport` and `MemoryMaintenanceResult` were checked with `rg -w` (rows 6, 7, 23, 24); `knn_search` callers are `scripts/agent/memory/ingestion.py` and the two test files (rows 12, 20, 21); `not affected`: `scripts/agent/services/config_field_registry.py` (no entry for the key), `scripts/agent/memory/types.py` and `scripts/agent/memory/store.py` legacy-name hits (none). Predictable fallout: generated blocks - `agent_11_04` and `agent_14` change because the manifest changes (rows 23-25); pinned counts - none found for the memory API listing; module size - all edited files stay under 32768 B; tool inventory - no tool change. Architecture: the import direction was verified against `.importlinter` (`root_packages` lists `agent`, and the layer comment allows `agent → rag, db, shared`); `uv run lint-imports` runs here (10 contracts kept at 20261210), so the new `agent.memory` imports of `shared.vector_validation` and `db.store_protocols` are checked by that contract set rather than exempted from it. Operational: deployed `config/agent.toml` must not carry the removed key, so the deploy copies the new file in the same step.

## Implementation steps
Each step cites rows of `Implementation Target Files` in 1-indexed row order; each step is a Phase.

1. **Phase 1: Remove the legacy setting**
   - [ ] Delete the field, validator call, builder read, display row and config key (REQ-001; `scripts/agent/config_dataclasses.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/commands/cmd_config_display.py`, `config/agent.toml`).
2. **Phase 2: Remove the legacy classes**
   - [ ] Delete the two classes and the re-export; document the score semantics (REQ-001, REQ-006; `scripts/agent/memory/models.py`, `scripts/agent/memory/__init__.py`).
3. **Phase 3: Embedding validation**
   - [ ] Validate through the shared helper at blob packing and at the provider response (REQ-002; `scripts/agent/memory/mapper.py`, `scripts/agent/memory/embedding_client.py`).
4. **Phase 4: Dedup and retrieval**
   - [ ] Add the batched accessor, the cause-aware fallback, the widened KNN and the exact-hash lookup (REQ-003, REQ-004, REQ-005; `scripts/agent/memory/store.py`, `scripts/agent/memory/retriever.py`, `scripts/agent/memory/ingestion.py`).
5. **Phase 5: Tests**
   - [ ] Update and add tests for every requirement (REQ-001..REQ-007; `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/test_production_config_validator.py`, `tests/agent/memory/test_mapper.py`, `tests/agent/memory/test_embedding_client.py`, `tests/agent/memory/test_memory_store.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_layer.py`).
6. **Phase 6: Generated references and documentation**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests`, then `--check`; update the key table; run `uv run python tools/run_validation_gates.py` (REQ-008; `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`).
   - [ ] Regenerate with `uv run python tools/generate_reference_table.py --manifests` (never by hand); the `--manifests` pass rewrites every manifest, including this one, which lists the deleted validator. (REQ-008; `registry/manifests/agent_api.yaml`) — amendment 2026-12-10
7. **Phase 7: Deployment and verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first and deploying is the user's decision; `config/agent.toml` is copied in the same deploy so the removed key is not left in the deployed file (REQ-001; `config/agent.toml`).

### Release units
**Unit**: config-key-removal | **Phases**: 1, 5 | **Reason**: removing the field breaks the pinned builder, dataclass and display tests until phase 5 updates them.
**Unit**: api-surface | **Phases**: 2, 6 | **Reason**: removing public classes makes the two-way reference drift check fail until the manifest and generated references are regenerated.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Memory modules | Unit | `uv run pytest tests/agent/memory` | Pass; new tests fail on the pre-change code |
| Config removal | Unit | `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py tests/agent/commands/test_agent_cmd_config.py tests/agent/test_production_config_validator.py` | Pass |
| Generated references | Drift check | `uv run python tools/generate_reference_table.py --check` | Exit 0, no drift |
| Changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts -c pyproject.toml` | No findings |
| Docs and tools | Gates | `uv run python tools/run_validation_gates.py` after `git add -N` of new files | Exit 0 |
| Blast radius | Count | `rg -l '\bmemory_max_inject_semantic\b' tests/ | wc -l` before and after | Zero after |
| Coverage | diff-cover | per `rules/toolchain.md` section 7 | At or above threshold |

## Risks
- **Risk**: A deployed `agent.toml` that still carries `memory_max_inject_semantic` is rejected at startup → **Mitigation**: The deploy step copies the new `config/agent.toml` in the same deploy; the unknown-key rejection is covered by a test
- **Risk**: The shared validation helper is not yet implemented when this Plan is executed → **Mitigation**: `Depends on` the RAG Plan phase 1; UNK-01 reads the real signature at procedure generation
- **Risk**: Widened KNN costs more queries on large vec tables → **Mitigation**: Doubling stops at the row count and at `limit` in-scope hits; a bounded-cost test is added
- **Risk**: Re-raising non-degradation `OperationalError` surfaces errors that were silently masked → **Mitigation**: Intended by the Issue; the wrapped `MemoryStorageError` keeps the cause chain and the retrieval counters stay unchanged for the degradation cases
- **Risk**: High churn in `scripts/agent/config_dataclasses.py` (21 commits in 30 days) causes merge conflicts → **Mitigation**: Run the post-freeze overlap report and land the config removal first

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the legacy setting | Completed | 20261210-082041 | 20261210-105834 | procedures generated 20261210-073952; execution by code-implementation |
| 2 | Remove the legacy classes | Completed | 20261210-082041 | 20261210-105834 | procedures generated 20261210-073952; execution by code-implementation |
| 3 | Embedding validation | Completed | 20261210-082041 | 20261210-105834 | procedures generated 20261210-073952; execution by code-implementation |
| 4 | Dedup and retrieval | Completed | 20261210-082041 | 20261210-105834 | procedures generated 20261210-073952; execution by code-implementation |
| 5 | Tests | Completed | 20261210-082041 | 20261210-105834 | procedures generated 20261210-073952; execution by code-implementation |
| 6 | Generated references and documentation | Completed | 20261210-082041 | 20261210-105834 | procedures generated 20261210-073952; execution by code-implementation |
| 7 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-073952_01_scripts_agent_config_dataclasses.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261210-073952_02_scripts_agent_services_config_validators.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261210-073952_03_scripts_agent_config_section_builders.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261210-073952_04_scripts_agent_commands_cmd_config_display.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261210-073952_05_config_agent.toml.md | 1,7 | Procedure | Completed | — | — |
| implementations/20261210-073952_06_scripts_agent_memory_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-073952_07_scripts_agent_memory___init__.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-073952_08_scripts_agent_memory_mapper.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-073952_09_scripts_agent_memory_embedding_client.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-073952_10_scripts_agent_memory_store.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261210-073952_11_scripts_agent_memory_retriever.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261210-073952_12_scripts_agent_memory_ingestion.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261210-073952_13_tests_agent_test_config_dataclasses.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261210-073952_16_tests_agent_test_production_config_validator.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261210-073952_21_tests_agent_memory_test_memory_vec_session.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261210-073952_23_registry_manifests_memory_api.yaml.md | 6 | Procedure | Completed | — | — |
| implementations/20261210-073952_24_docs_23_agent_agent_11_04_memory-module-reference-generated.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261210-073952_25_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261210-073952_26_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261210-073952_27_registry_manifests_agent_api.yaml.md | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261208-105902
- **Evidence revision**: affcbd475c833f25995fa50fdbf67d56e5cd2584
- **Related target files**: `scripts/agent/config_dataclasses.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/commands/cmd_config_display.py`, `config/agent.toml`, `scripts/agent/memory/models.py`, `scripts/agent/memory/__init__.py`, `scripts/agent/memory/mapper.py`, `scripts/agent/memory/embedding_client.py`, `scripts/agent/memory/store.py`, `scripts/agent/memory/retriever.py`, `scripts/agent/memory/ingestion.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/test_production_config_validator.py`, `tests/agent/memory/test_mapper.py`, `tests/agent/memory/test_embedding_client.py`, `tests/agent/memory/test_memory_store.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_layer.py`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `registry/manifests/agent_api.yaml`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (inventory, delete confirmed unused); rg -w and consumer scan | `scripts/agent/config_dataclasses.py` | 1 | AC-001 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (inventory, delete confirmed unused); rg -w and consumer scan | `scripts/agent/services/config_validators.py` | 1 | AC-001 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (inventory, delete confirmed unused); rg -w and consumer scan | `scripts/agent/config_section_builders.py` | 1 | AC-001 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (inventory, delete confirmed unused); rg -w and consumer scan | `scripts/agent/commands/cmd_config_display.py` | 1 | AC-001 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (inventory, delete confirmed unused); rg -w and consumer scan | `config/agent.toml` | 1, 7 | AC-001 | N/A | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (inventory, delete confirmed unused); rg -w and consumer scan | `scripts/agent/memory/models.py` | 2 | AC-001, AC-006 | `tests/agent/memory/test_memory_types.py` | Confirmed by repository evidence |
| REQ-006 | Issue Implementation Intent (score semantics) | `scripts/agent/memory/models.py` | 2 | AC-001, AC-006 | `tests/agent/memory/test_memory_types.py` | Explicit in issue |
| REQ-001 | Issue Required Changes (inventory, delete confirmed unused); rg -w and consumer scan | `scripts/agent/memory/__init__.py` | 2 | AC-001 | `tests/agent/memory/test_memory_types.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (reject non-finite, booleans, wrong dimensions); embedding_client.py:55-78, mapper.py:21 | `scripts/agent/memory/mapper.py` | 3 | AC-002 | `tests/agent/memory/test_mapper.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (reject non-finite, booleans, wrong dimensions); embedding_client.py:55-78, mapper.py:21 | `scripts/agent/memory/embedding_client.py` | 3 | AC-002 | `tests/agent/memory/test_embedding_client.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (exact-hash over full scope); ingestion.py:157, store.py:67 | `scripts/agent/memory/store.py` | 4 | AC-004 | `tests/agent/memory/test_memory_store.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (inventory, delete confirmed unused); rg -w and consumer scan | `scripts/agent/memory/retriever.py` | 4 | AC-001, AC-003, AC-005 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (cause-aware fallback); retriever.py:286 | `scripts/agent/memory/retriever.py` | 4 | AC-001, AC-003, AC-005 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-005 | Issue Required Changes (verify KNN scoping); retriever.py:188-190 comment | `scripts/agent/memory/retriever.py` | 4 | AC-001, AC-003, AC-005 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (inventory, delete confirmed unused); rg -w and consumer scan | `scripts/agent/memory/ingestion.py` | 4 | AC-001, AC-004 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (exact-hash over full scope); ingestion.py:157, store.py:67 | `scripts/agent/memory/ingestion.py` | 4 | AC-001, AC-004 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (inventory, delete confirmed unused); rg -w and consumer scan | `tests/agent/test_config_dataclasses.py` | 5 | AC-001 | N/A | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (inventory, delete confirmed unused); rg -w and consumer scan | `tests/agent/test_config_builders.py` | 5 | AC-001 | N/A | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (inventory, delete confirmed unused); rg -w and consumer scan | `tests/agent/commands/test_agent_cmd_config.py` | 5 | AC-001 | N/A | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (inventory, delete confirmed unused); rg -w and consumer scan | `tests/agent/test_production_config_validator.py` | 5 | AC-001 | N/A | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (reject non-finite, booleans, wrong dimensions); embedding_client.py:55-78, mapper.py:21 | `tests/agent/memory/test_mapper.py` | 5 | AC-002, AC-007 | N/A | Confirmed by repository evidence |
| REQ-007 | Issue Testing Expectations | `tests/agent/memory/test_mapper.py` | 5 | AC-002, AC-007 | N/A | Explicit in issue |
| REQ-002 | Issue Required Changes (reject non-finite, booleans, wrong dimensions); embedding_client.py:55-78, mapper.py:21 | `tests/agent/memory/test_embedding_client.py` | 5 | AC-002, AC-007 | N/A | Confirmed by repository evidence |
| REQ-007 | Issue Testing Expectations | `tests/agent/memory/test_embedding_client.py` | 5 | AC-002, AC-007 | N/A | Explicit in issue |
| REQ-004 | Issue Required Changes (exact-hash over full scope); ingestion.py:157, store.py:67 | `tests/agent/memory/test_memory_store.py` | 5 | AC-004, AC-007 | N/A | Confirmed by repository evidence |
| REQ-007 | Issue Testing Expectations | `tests/agent/memory/test_memory_store.py` | 5 | AC-004, AC-007 | N/A | Explicit in issue |
| REQ-003 | Issue Required Changes (cause-aware fallback); retriever.py:286 | `tests/agent/memory/test_memory_retriever.py` | 5 | AC-003, AC-005, AC-006, AC-007 | N/A | Confirmed by repository evidence |
| REQ-005 | Issue Required Changes (verify KNN scoping); retriever.py:188-190 comment | `tests/agent/memory/test_memory_retriever.py` | 5 | AC-003, AC-005, AC-006, AC-007 | N/A | Confirmed by repository evidence |
| REQ-006 | Issue Implementation Intent (score semantics) | `tests/agent/memory/test_memory_retriever.py` | 5 | AC-003, AC-005, AC-006, AC-007 | N/A | Explicit in issue |
| REQ-007 | Issue Testing Expectations | `tests/agent/memory/test_memory_retriever.py` | 5 | AC-003, AC-005, AC-006, AC-007 | N/A | Explicit in issue |
| REQ-001 | Issue Required Changes (inventory, delete confirmed unused); rg -w and consumer scan | `tests/agent/memory/test_memory_vec_session.py` | 5 | AC-001, AC-005 | N/A | Confirmed by repository evidence |
| REQ-005 | Issue Required Changes (verify KNN scoping); retriever.py:188-190 comment | `tests/agent/memory/test_memory_vec_session.py` | 5 | AC-001, AC-005 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (exact-hash over full scope); ingestion.py:157, store.py:67 | `tests/agent/memory/test_memory_layer.py` | 5 | AC-004, AC-007 | N/A | Confirmed by repository evidence |
| REQ-007 | Issue Testing Expectations | `tests/agent/memory/test_memory_layer.py` | 5 | AC-004, AC-007 | N/A | Explicit in issue |
| REQ-008 | Issue Documentation Impact; generate_reference_table.py two-way check | `registry/manifests/memory_api.yaml` | 6 | AC-008 | N/A | Derived from confirmed evidence |
| REQ-008 | Issue Documentation Impact; generate_reference_table.py two-way check | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | 6 | AC-008 | N/A | Derived from confirmed evidence |
| REQ-008 | Issue Documentation Impact; generate_reference_table.py two-way check | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 6 | AC-008 | N/A | Derived from confirmed evidence |
| REQ-008 | Issue Documentation Impact; generate_reference_table.py two-way check | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 6 | AC-008 | N/A | Derived from confirmed evidence |
| REQ-008 | Amendment 2026-12-10: The manifest-vs-source half of the two-way drift check fails once `validate_memory_max_inject_semantic` is deleted from `scripts/agent/services/config_validators.py` while this manifest still lists it. | registry/manifests/agent_api.yaml | Phase 6 | N/A: none cites REQ-008 | N/A: generated artifact, checked by `tools/generate_reference_table.py --check` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-073952 -->
