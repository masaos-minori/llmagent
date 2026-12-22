## Goal
- Stop hand-mirroring the episodic event-type, resolution-state, and relation-type value sets inside `scripts/db` by moving the canonical values into a `shared/` leaf module that both layers import, so a vocabulary change lands in one place and any remaining mirror is pinned by a failing test.

## Priority
Low

## Scope
- **In-Scope**: the shared-leaf route decided by this Plan (see Design and UNK-01): a new `scripts/shared/episodic_values.py` leaf holding the canonical value constants and tuples; `scripts/db/session_consistency.py`'s three tuples and `scripts/db/episodic_retention.py`'s `_EXPIRING_STATES` imported from it; `scripts/db/schema_sql.py`'s three `CHECK ... IN (...)` lists and the `DEFAULT 'unresolved'` clause composed from the shared tuples with byte-identical build output; `scripts/agent/memory/enums.py` members derived from the shared constants; drift-pin tests added to `tests/db/test_session_consistency.py` and `tests/db/test_episodic_retention.py`; the new contract home named in `docs/40_shared/shared_01_overview.md`.
- **Out-of-Scope**: the `_IMPORTANCE_MIN`/`_IMPORTANCE_MAX` bounds mirror in `scripts/db/session_consistency.py` (numeric bounds, not one of the Issue's value sets; Assumptions); the `status` vocabulary mirrors in the workflow DDL (`schema_sql.py:201`, `:212` (corrected at verification 2026-12-21) — already pinned by `tests/db/test_create_schema.py:764-771` (assertions at `:766`, `:771`) and outside this Issue; `scripts/db/rag_consistency_queries.py` probe typing (Issue Out of scope, `memc`/`ragrem` work); whether the consistency checks themselves are correct (Issue Out of scope); `skills/DESIGN.md` Shared Vocabulary rows (N/A: that section holds skill terminology, not module names — `shared/vector_validation.py`, the precedent leaf, is not listed there).
- **Dependencies**: N/A: none. The landed `plans/done/20261207-065349_ragrem009_rag-embedding-validation.md` (shared-leaf precedent) and `plans/done/20261110-095137_adrrev005_schema-fingerprint-unify.md` (fingerprint gate) are policy background, not ordering blocks.

## Background
`scripts/db/session_consistency.py:29-42` defines `_EVENT_TYPE_VALUES` (6 values, `:29-36`), `_RESOLUTION_STATE_VALUES` (3, `:37`), and `_RELATION_TYPE_VALUES` (3, `:38-42`) under the comment at `:25-28` stating (line numbers corrected at verification 2026-12-21) the enums live in `agent/memory/enums.py` and the import-layer contract forbids `db` → `agent` (`.importlinter` `db-only-uses-shared`; `lint-imports` reports 10 kept, 0 broken). `scripts/db/episodic_retention.py:23` carries `_EXPIRING_STATES = ("resolved", "verified")` feeding the protection SQL placeholders. `scripts/db/schema_sql.py` `_SESSION_SCHEMA_TEMPLATE` (plain string constant, consumed only by `build_session_schema_sql` at `:178-188`) repeats the same sets in `CHECK (event_type IN (...))` (`:115`), `CHECK (resolution_state IN (...))` plus `DEFAULT 'unresolved'` (`:116`), and `CHECK (relation_type IN (...))` (`:134`). `scripts/agent/memory/enums.py:20-44` defines `EventType`, `ResolutionState`, `RelationType` as the canonical members. `tests/db/test_create_schema.py:98-134` embeds a fourth copy of the session DDL text. No test under `tests/db` compares the db tuples or DDL literals against `agent.memory.enums` members. Two precedents exist: (1) the workflow-status mirrors — `schema_sql.py:201`/`:212` carry (line numbers corrected at verification 2026-12-21) the comment "status vocabulary mirrors agent/workflow/models.py TASK_STATUSES (tests/db pins equality)" and `tests/db/test_create_schema.py:750-771` parses the DDL `CHECK` set with `_ddl_check_set` and asserts equality with the agent constants; (2) the shared-leaf route — `shared/vector_validation.py` (ragrem009) holds the embedding contract because "`db` must not import `rag` and `shared` is the leaf layer both may import" (`docs/41_db/db_04` section 1a), documented in `docs/40_shared/shared_01_overview.md:89`. The schema-fingerprint manifest `registry/manifests/db_schema_versions.yaml` has no entry for `scripts/db/schema_sql.py` (its three `kind: schema` sources are `audit_store/ddl.py`, `eventbus/schema.sql`, `shared/mcp_dedup_schema.py`; verified 2026-12-21); the `db` gate is the runtime `shared.schema_fingerprint.assert_matches` comparison between canonical DDL text and live connections (`create_schema.py:63`).

## Problem
Four hand-written copies of three vocabularies (db counters, retention SQL, DDL `CHECK` literals, agent enums) have no drift test. Adding or renaming a value in the agent layer silently changes what the db layer classifies as valid, protected, or deletable while the consistency checks reject the new value, with no failing test to surface it.

## Reason for Change
The duplication is a consequence of the `db` → `agent` import prohibition, not a recorded owner decision; the contract already supports the alternative — a `shared/` leaf — and `shared/vector_validation.py` demonstrates it for exactly the same layer pair.

## Implementation Intent
Adopt the shared-leaf route (recommended proposal, UNK-01): create `scripts/shared/episodic_values.py` as a stdlib-only value leaf (per-value constants, the three tuples, `EXPIRING_RESOLUTION_STATES`, and `RESOLUTION_STATE_DEFAULT`); import it in `session_consistency.py` (replacing the three tuples), in `episodic_retention.py` (replacing `_EXPIRING_STATES`), and in `enums.py` (enum members assigned from the shared constants, so the agent classes stay the named API but no longer own the literals); in `schema_sql.py`, replace the four vocab sites in `_SESSION_SCHEMA_TEMPLATE` with unique placeholders substituted in `build_session_schema_sql` from the shared tuples, and mark the DDL with a "vocabulary from shared/episodic_values (tests/db pins equality)" comment in the style of the workflow-status comments. The built DDL text stays byte-identical (verified by a before/after snapshot of `build_session_schema_sql(384)` in both vector modes), so the fingerprint gate, the recorded test DDL copies, and any deployment schema gate see no change. Add drift-pin tests in `tests/db` in the workflow-status style (parse the built DDL `CHECK` sets; compare the db tuples and `_EXPIRING_STATES` with `agent.memory.enums` members) so a future edit to either side fails loudly.

## Requirements
- `REQ-001`: `scripts/shared/episodic_values.py` exists as a leaf module (imports only the standard library) defining the canonical per-value constants, `EVENT_TYPE_VALUES`, `RESOLUTION_STATE_VALUES`, `RELATION_TYPE_VALUES`, `EXPIRING_RESOLUTION_STATES`, and `RESOLUTION_STATE_DEFAULT`, matching the values live today (`session_consistency.py:29-42` (corrected at verification 2026-12-21), `episodic_retention.py:23`, `enums.py:20-44` (line range corrected at verification 2026-12-21)).
- `REQ-002`: `scripts/db/session_consistency.py` and `scripts/db/episodic_retention.py` no longer hand-write the vocabularies: their tuples are the shared tuples imported from `shared.episodic_values`; behavior is unchanged.
- `REQ-003`: `scripts/db/schema_sql.py` generates the three `CHECK ... IN (...)` lists and the `DEFAULT 'unresolved'` clause from the shared tuples, and `build_session_schema_sql` output is byte-identical to today in both `vector_enabled` modes (snapshot diff empty); the fingerprint gate stays green.
- `REQ-004`: `scripts/agent/memory/enums.py` members are assigned from the shared constants; member names, values, and the classes' public API are unchanged.
- `REQ-005`: `tests/db` pins the mirrors: a test asserts the db tuples and `_EXPIRING_STATES` equal the `agent.memory.enums` member values, and a test asserts the built session DDL `CHECK` sets equal the shared tuples; a deliberate value edit to either side makes a test fail (verified as a mutation drill, then reverted).
- `REQ-006`: The `db` → `agent` prohibition and all import contracts stay kept (`lint-imports`: 10 kept, 0 broken, plus the new `db` → `shared` and `agent` → `shared` imports inside existing contracts); `docs/40_shared/shared_01_overview.md` names the new contract home.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/episodic_values.py` | Create: stdlib-only leaf with per-value constants and the four tuples | Contract home for values currently mirrored in four places | REQ-001 | Values taken from `scripts/db/session_consistency.py:29-42` (corrected at verification 2026-12-21), `scripts/db/episodic_retention.py:23`, `scripts/agent/memory/enums.py:20-44` (line range corrected at verification 2026-12-21) (checked in Step 2); no name collision repo-wide (`rg episodic_values` empty, checked in Step 2) | `tests/db/test_session_consistency.py` (new pins) | Verified |
| `scripts/db/session_consistency.py` | Modify: replace `_EVENT_TYPE_VALUES`/`_RESOLUTION_STATE_VALUES`/`_RELATION_TYPE_VALUES` literals with imports from `shared.episodic_values`; update the mirror comment | The counters must read the contract home, not a copy | REQ-002, REQ-005 | `scripts/db/session_consistency.py:25-28` comment and `:29-42` tuples (checked in Step 2; corrected at verification 2026-12-21); file already imports `shared.*`-legal surface per `.importlinter` `db-only-uses-shared` | `tests/db/test_session_consistency.py` | Verified |
| `scripts/db/episodic_retention.py` | Modify: replace `_EXPIRING_STATES = ("resolved", "verified")` with the shared `EXPIRING_RESOLUTION_STATES`; update the comment | The protection SQL must read the contract home | REQ-002, REQ-005 | `scripts/db/episodic_retention.py:23`, `:92`, `:98` (checked in Step 2) | `tests/db/test_episodic_retention.py` | Verified |
| `scripts/db/schema_sql.py` | Modify: replace the `IN (...)` vocab sites and `DEFAULT 'unresolved'` in `_SESSION_SCHEMA_TEMPLATE` with placeholders composed from the shared tuples in `build_session_schema_sql`; add the mirror-pin comment in the workflow-status style | The DDL literals are the third copy; generation keeps text identical | REQ-003, REQ-005 | `scripts/db/schema_sql.py:115`, `:116`, `:134`, `:178-188`; template consumed only by `build_session_schema_sql` (checked in Step 2) | `tests/db/test_create_schema.py` (DDL copies stay green), new pins in `tests/db/test_session_consistency.py` | Verified |
| `scripts/agent/memory/enums.py` | Modify: assign `EventType`/`ResolutionState`/`RelationType` member values from the shared constants | The canonical members stop owning duplicate literals | REQ-004 | `scripts/agent/memory/enums.py:20-44` (line range corrected at verification 2026-12-21) (checked in Step 2); `agent` → `shared` import is contract-legal (`.importlinter` hierarchy, checked in Step 2) | `tests/agent` memory tests (member values unchanged) | Verified |
| `tests/db/test_session_consistency.py` | Modify: add a test class pinning db tuples == enum members and built DDL `CHECK` sets == shared tuples (parse style of `tests/db/test_create_schema.py::_ddl_check_set`) | The Issue's drift-detection requirement under a mirror that stays textual | REQ-005 | `tests/db/test_create_schema.py:750-771` precedent (checked in Step 2) | itself | Verified |
| `tests/db/test_episodic_retention.py` | Modify: add a test pinning `_EXPIRING_STATES` == `EXPIRING_RESOLUTION_STATES` == `{ResolutionState.RESOLVED, ResolutionState.VERIFIED}` ordering | The retention eligibility must follow the contract home | REQ-005 | `scripts/db/episodic_retention.py:23` (checked in Step 2) | itself | Verified |
| `docs/40_shared/shared_01_overview.md` | Modify: name `shared/episodic_values.py` as the episodic vocabulary contract home beside the existing `shared/vector_validation.py` contract note | The contract home must be discoverable like the precedent leaf | REQ-006 | `docs/40_shared/shared_01_overview.md:89` precedent paragraph (checked in Step 2) | N/A: prose claim verified by `tools/check_docs_consistency.py --domain shared` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/db/test_create_schema.py` | Fourth DDL copy (`:98-134`) must stay green; `_ddl_check_set` (`:750-771`) is the parse style the new pins copy | REQ-003, REQ-005 |
| `scripts/shared/vector_validation.py` | Style model for a stdlib-only leaf contract module | REQ-001 |
| `plans/done/20261207-065349_ragrem009_rag-embedding-validation.md` | Precedent for putting a cross-layer value contract in a `shared/` leaf (Issue Dependencies) | REQ-001 |
| `scripts/db/create_schema.py` | `assert_matches` call site (`:63`): proves the fingerprint gate compares built DDL text against live DBs, not the manifest | REQ-003 |
| `registry/manifests/db_schema_versions.yaml` | Verified 2026-12-21: no `scripts/db/schema_sql.py` entry (three `source:` lines only), so manifest regeneration is N/A while DDL text is byte-identical | REQ-003 |
| `scripts/agent/shared/__init__.py` | Re-exports the enums for the agent public surface; confirms the enum public API must stay unchanged | REQ-004 |
| `.importlinter` | `shared-is-leaf` and `db-only-uses-shared` contracts; the new imports stay inside them | REQ-006 |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Issue's Documentation Impact candidate; verified in Step 2 to contain no shared-leaf vocabulary note, so it is not a target (the note home is `shared_01_overview.md`) | REQ-006 |

## Acceptance Criteria
- `AC-001` (REQ-001, REQ-002): `rg "_EVENT_TYPE_VALUES: tuple|_RESOLUTION_STATE_VALUES: tuple|_RELATION_TYPE_VALUES: tuple|_EXPIRING_STATES = \\("` over `scripts/db` yields nothing; `scripts/shared/episodic_values.py` imports only the standard library.
- `AC-002` (REQ-003): the before/after snapshot of `build_session_schema_sql(384)` (both `vector_enabled` modes) is byte-identical; `uv run pytest tests/db/test_create_schema.py -q` is green without editing its embedded DDL copies.
- `AC-003` (REQ-004): `agent.memory.enums` member names and values are unchanged (`rg` before/after of member lines shows only the right-hand sides changed).
- `AC-004` (REQ-005): the new pin tests pass; a deliberate single-value edit in `shared/episodic_values.py` makes at least one `tests/db` test fail (mutation drill recorded, then reverted).
- `AC-005` (REQ-006): `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken; `tools/check_docs_consistency.py --domain shared` reports no issue for the changed page.

## Tests
- `T-001` (REQ-002, REQ-003, REQ-005): targeted pytest on `tests/db/test_session_consistency.py` and `tests/db/test_episodic_retention.py` plus `tests/db/test_create_schema.py` (the DDL-copy guard).
- `T-002` (REQ-006): `PYTHONPATH=scripts uv run lint-imports` once (per the Issue's Testing Expectations).
- `T-003` (REQ-004): `uv run pytest tests/agent -q` (enum consumers: `memory/models.py`, `write_ops.py`, `mapper.py`, `scoring.py`).
- `T-004` (REQ-005): mutation drill — temporarily edit one value in `shared/episodic_values.py`, confirm a `tests/db` pin fails, revert.
- `T-005` (all REQs): the release gates of `rules/toolchain.md` at the implementation gate (full suite).

## Documentation Impact
`docs/40_shared/shared_01_overview.md` (the `docs/00_index.md` Shared/DB task row): names the new contract home beside the `vector_validation` note. `docs/41_db/db_01` is N/A-with-evidence: it carries no shared-leaf vocabulary note (Step 2). Driven by REQ-006.

## Assumptions
- The `DEFAULT 'unresolved'` clause is part of the resolution-state mirror and is generated from `RESOLUTION_STATE_DEFAULT`; leaving it literal would preserve a fifth copy inside the same statement (Scope).
- `_IMPORTANCE_MIN`/`_IMPORTANCE_MAX` and the DDL `importance` bounds stay as-is: numeric bounds, not one of the Issue's three value sets; recommend a separate issue if the owner wants them centralized too.
- The workflow-status mirrors (`schema_sql.py:201`, `:212` (corrected at verification 2026-12-21)) stay on their existing drift-test pattern: already pinned by `tests/db/test_create_schema.py:764-771`, outside this Issue.
- Test files may import `agent.memory.enums` even though `db` may not: import-linter contracts cover package imports, and `tests/db` already imports `agent.workflow.models` at `test_create_schema.py:764` import, assertion at `:766` (line number verified at HEAD 2026-12-21).
- The enum classes remain the agent-layer public API (`agent/shared/__init__.py` re-exports unchanged); only their member value expressions change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Route choice (`Needs confirmation`, owner decision): shared leaf vs agent-layer ownership plus a drift test. Recommended proposal: shared leaf — the Issue's review prefers it; the `vector_validation` precedent covers the same layer pair; full derivation removes all copies instead of policing them. Recorded counterweight: the workflow-status mirror uses the drift-test pattern with literal DDL, so the alternative is repo-established; it was rejected because it leaves four copies permanent and the Issue's Constraints warn against DDL drift | An owner statement recorded before Issue-filing time | Resolved this cycle with the recommended proposal per the owner's live instruction in the 2026-12-21 memo1 batch; implementation begins only after plan approval | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/episodic_values.py` | Create | Medium: new contract home for two layers | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/db/session_consistency.py` | Modify | Medium: consistency counters read the shared tuples | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/episodic_retention.py` | Modify | Medium: retention eligibility | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/schema_sql.py` | Modify | High: canonical DDL text for session.sqlite; guarded by byte-identical output | 4 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/memory/enums.py` | Modify | Medium: agent memory vocabulary public API | 4 | High (91% single author) | not applicable (rsynced) |
| `tests/db/test_session_consistency.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_episodic_retention.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_01_overview.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B classification: owner route decision (`Needs confirmation`), cross-layer (shared/db/agent), DDL-text risk. Recorded in Step 3.
- Decision analysis (python-design, applied narrowly to the route question): ownership — today three modules own copies of one vocabulary; the import-layer contract makes `shared` the only legal single home (`shared-is-leaf`, and both `db` and `agent` may import `shared`). Two contract-legal routes: (A) shared leaf: one value home, all four sites derive, no permanent mirror; cost — the session DDL block becomes generated text, so byte-identity must be proven. (B) keep literals + `tests/db` drift pins: zero DDL restructuring, mirrors the workflow-status precedent; cost — the copies stay and only a test prevents drift. The Issue's Required Changes accept either; its review prefers A, and the AC-001 "constructed from the shared constants" branch plus the fingerprint-conscious AI instruction show the author's expectation. Recommend A with the workflow-status pin pattern retained on top (belt: pins prove the generated DDL and the agent classes). Decision recorded in UNK-01.
- DDL-generation mechanics (schema_sql.py): `_SESSION_SCHEMA_TEMPLATE` is a plain string consumed only by `build_session_schema_sql` (`:178-188`, which already does a `.replace("DIMS", ...)`); the four vocab sites become unique placeholders substituted from the shared tuples (single-quoted, comma-space separated exactly as today). This keeps the template readable and the built text byte-identical; the before/after snapshot (AC-002) is the gate. The fingerprint manifest has no `schema_sql.py` entry (Step 2), so "regenerate the manifest" resolves to N/A-with-evidence; the live gate is runtime `assert_matches` against unchanged text.
- Architecture analysis: `shared` stays leaf (stdlib-only import in the new module); `db` → `shared` and `agent` → `shared` are inside existing contracts; `lint-imports` must report 10 kept, 0 broken after. No cycle is introduced (the leaf imports nothing internal).
- Dependency graph: target rows above are the complete change list; `rg` found the vocab sites only in `session_consistency.py`, `episodic_retention.py`, `schema_sql.py`, `enums.py` and the `tests/db/test_create_schema.py` DDL copy (plus archived records). `scripts/db/rag_consistency*.py` and `mcp_servers` touch no episodic vocabularies (Step 2 greps).
- Historical analysis (`git log --since=30.days`, 2026-12-21): churn `schema_sql.py` 4, `enums.py` 4, `shared_01_overview.md` 6, the two db modules and two test files 3 each — every copy site is actively edited, which is the drift hazard. The comment "mirrors ... (tests/db pins equality)" at `schema_sql.py:201` (corrected at verification 2026-12-21) proves the repo previously shipped the same vocabulary-mirror problem without pins for the episodic tables. `tools/fill_affected_areas.py` records the churn/bus-factor columns after plan fill.
- Operational dependency inspection: N/A — no live DB file is opened by this change (source-level DDL text stays identical); nothing to probe with socket/lock tools.
- Persisted schema check: no schema change — `assert_matches` compares shape against the same canonical text; live databases keep their current shape. The deployment schema gate sees no diff (byte-identical built DDL).
- Validation quality baseline (Step 5): suite baseline recorded 2026-12-21: 20210 passed, 1 skipped (filtered run per `rules/toolchain.md` section 7); the clean tree has no diff against master, so `diff-cover` measures no changed lines before implementation; after implementation, changed `scripts/` lines are the four derivation sites plus the leaf module, exercised by `tests/db` (counters, retention SQL, DDL pins) and `tests/agent` (enum consumers); the mutation drill (T-004) is the mutation test for the new contract.
- Consumer scan (`tools/scan_change_consumers.py --seed _EXPIRING_STATES` and `--seed ResolutionState`, 2026-12-21): candidates are the target rows, the `tests/db/test_create_schema.py` DDL copies, `tests/db/test_db_store_impl.py:19` (imports the three enums at HEAD but is deleted by `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`, so it cannot host a pin; added at verification 2026-12-21), the `tests/db/test_session_vector_mode.py` episodic-shape tests (cited via `docs/10_adr/adr_01_index.md:232`; unchanged DDL keeps them green), and the generated enum table in `docs/23_agent/agent_11_04_memory-module-reference-generated.md:46` (generated from class docstrings, which stay unchanged, so no regeneration is required). The enum public API (`agent/shared/__init__.py` re-export) is unchanged, matching REQ-004.

## Implementation steps
1. **Phase 1: Contract home + derivation**
   - [ ] Create `scripts/shared/episodic_values.py` (constants + tuples, stdlib-only, module docstring) (REQ-001; `scripts/shared/episodic_values.py`)
   - [ ] Replace the tuple literals in `scripts/db/session_consistency.py` and `scripts/db/episodic_retention.py` with imports from `shared.episodic_values`; update the mirror comments (REQ-002; `scripts/db/session_consistency.py`, `scripts/db/episodic_retention.py`; Step 4 mapping decision 2026-12-21: mapped — the item modifies both cited rows)
   - [ ] Set `scripts/agent/memory/enums.py` member values from the shared constants (REQ-004; `scripts/agent/memory/enums.py`; Step 4 mapping decision 2026-12-21: mapped — the item modifies the cited row; the original "Assign" wording read as unknown to `tools/propose_step_mapping.py`)
2. **Phase 2: DDL composition (byte-identical)**
   - [ ] Snapshot `build_session_schema_sql(384)` (both vector modes) and the hash of the workflow/rag DDL text before editing (REQ-003; `scripts/db/schema_sql.py`)
   - [ ] Replace the four vocab sites in `_SESSION_SCHEMA_TEMPLATE` with placeholders composed from the shared tuples in `build_session_schema_sql`; add the mirror-pin comment in the workflow-status style; re-run the snapshot and confirm byte-identity (REQ-003; `scripts/db/schema_sql.py`)
3. **Phase 3: Drift pins + docs**
   - [ ] Add the vocab-pin test class to `tests/db/test_session_consistency.py` (db tuples == enum members; built DDL `CHECK` sets == shared tuples) (REQ-005; `tests/db/test_session_consistency.py`)
   - [ ] Add the `_EXPIRING_STATES` pin test to `tests/db/test_episodic_retention.py` (REQ-005; `tests/db/test_episodic_retention.py`)
   - [ ] Name the contract home in `docs/40_shared/shared_01_overview.md` beside the `vector_validation` note (REQ-006; `docs/40_shared/shared_01_overview.md`)
4. **Phase 4: Verification, deploy hand-off**
   - [ ] Run `uv run pytest tests/db/test_session_consistency.py tests/db/test_episodic_retention.py tests/db/test_create_schema.py tests/agent -q`, `PYTHONPATH=scripts uv run lint-imports`, and the T-004 mutation drill (REQ-002..REQ-006; `tests/db/test_session_consistency.py`)
   - [ ] Deploy hand-off per `skills/deploy/SKILL.md`: `scripts/` files are touched by Phases 1-2, so deploy after the commit is pushed; deploying is the user's decision (approval gate); the schema gate sees no DDL diff (REQ-003; `scripts/db/schema_sql.py`; Step 4 mapping decision 2026-12-21: check-only, left unmapped)

### Release units
**Unit**: Contract home and derivation | **Phases**: 1, 2 | **Reason**: the leaf module, the importing modules, the enum derivation, and the byte-identical DDL composition must land together — a half-migrated state leaves one copy unpinned; `tests/db` and the DDL snapshot validate the unit alone.
**Unit**: Pins and contract-home documentation | **Phases**: 3, 4 | **Reason**: the drift tests and the docs note only assert the already-derived state; validation and deploy hand-off close the unit.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/episodic_values.py` | Contract check | `rg "^from \\|^import " scripts/shared/episodic_values.py`; `uv run python tools/check_docstrings.py` | stdlib-only imports; docstring gate passes |
| `scripts/db/schema_sql.py` | Byte-identity + fingerprint | before/after snapshot of `build_session_schema_sql(384)` (both modes); `uv run pytest tests/db/test_create_schema.py -q` | identical bytes; DDL-copy tests green unchanged |
| `scripts/db/session_consistency.py`, `scripts/db/episodic_retention.py` | Unit | `uv run pytest tests/db/test_session_consistency.py tests/db/test_episodic_retention.py -q` | green |
| `scripts/agent/memory/enums.py` | Unit (consumers) | `uv run pytest tests/agent -q` | green, member values unchanged |
| Drift pins | Mutation drill | edit one value in `shared/episodic_values.py`, run `tests/db` pins, revert | at least one test fails during the drill |
| Import contracts | Static | `PYTHONPATH=scripts uv run lint-imports` | 10 kept, 0 broken |
| `docs/40_shared/shared_01_overview.md` | Consistency check | `uv run python tools/check_docs_consistency.py --domain shared`; `tools/check_docs_structure.py` | no issues |
| Whole change | Release gates | `uv run python tools/run_validation_gates.py --full` | pass; changed-line coverage at least 90% |

## Risks
- **Risk**: the placeholder composition changes built DDL bytes (spacing/quoting drift) and trips `assert_matches` against live databases → **Mitigation**: Phase 2 snapshots before/after byte-identity; `tests/db/test_create_schema.py` embedded copies act as a second guard; deploy hand-off confirms the schema gate sees no diff.
- **Risk**: enum members derived from shared constants break a pinned member literal in some test → **Mitigation**: `tests/agent` run (T-003) in the same cycle; values are the same strings, only the right-hand side changes.
- **Risk**: the owner picks the drift-test route (B) instead → **Mitigation**: UNK-01 records both routes with the analysis; approval amends this Plan before Phase 1; route B is a strict subset of Phase 3 (keep literals, keep pins).
- **Risk**: a later plan regenerates the manifest for `schema_sql.py` and treats the placeholders as the canonical text → **Mitigation**: the Design pins the invariant "built text byte-identical"; the AC-002 snapshot is reproducible via `build_session_schema_sql`, not the raw template.
- **Risk**: shared target overlaps with sibling Plans (dbrev004/dbrev005 touch `store_protocols.py`, dbrev001/dbrev002 touch `helper.py` and `db_01`) → **Mitigation**: no target file of this Plan appears in any sibling frozen table (`tools/check_plan_target_overlaps.py` at post-freeze).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: contract home + derivation | Completed | — | 20261222-094403 |  |
| 2 | Phase 2: DDL composition (byte-identical) | Completed | — | 20261222-094359 |  |
| 3 | Phase 3: drift pins + docs | Completed | — | 20261222-094412 |  |
| 4 | Phase 4: verification, deploy hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded during planning | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-210639_01_scripts_shared_episodic_values.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-210639_02_scripts_db_session_consistency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-210639_03_scripts_db_episodic_retention.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-210639_04_scripts_db_schema_sql.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261221-210639_05_scripts_agent_memory_enums.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-210639_06_tests_db_test_session_consistency.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261221-210639_07_tests_db_test_episodic_retention.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261221-210639_08_docs_40_shared_shared_01_overview.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261221-055134_dbrev006_db-enum-value-mirrors.md` (archived at verification 2026-12-21; the Plan cited `issues/`, which is empty for this issue at HEAD)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-141136
- **Evidence revision**: eb302c61e2b68fa3ac915d413bcb3ac478ec13f7
- **Related target files**: `scripts/shared/episodic_values.py`, `scripts/db/session_consistency.py`, `scripts/db/episodic_retention.py`, `scripts/db/schema_sql.py`, `scripts/agent/memory/enums.py`, `tests/db/test_session_consistency.py`, `tests/db/test_episodic_retention.py`, `docs/40_shared/shared_01_overview.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent (shared-leaf route); Target Files (`scripts/shared/`); `session_consistency.py:29-42` (corrected at verification 2026-12-21), `enums.py:20-44` (corrected at verification 2026-12-21) | `scripts/shared/episodic_values.py` | 1 | AC-001 | `tests/db/test_session_consistency.py` | Explicit in issue |
| REQ-002 | Target Files / Required Changes; `scripts/db/session_consistency.py:25-42` (comment `:25-28`, tuples `:29-42`; corrected at verification 2026-12-21) | `scripts/db/session_consistency.py` | 1 | AC-001 | `tests/db/test_session_consistency.py` | Explicit in issue |
| REQ-005 | Required Changes ("One of the three copies is derived... or a test fails"); Acceptance Criteria | `scripts/db/session_consistency.py` | 1 | AC-004 | `tests/db/test_session_consistency.py` | Explicit in issue |
| REQ-002 | Target Files; `scripts/db/episodic_retention.py:23` | `scripts/db/episodic_retention.py` | 1 | AC-001 | `tests/db/test_episodic_retention.py` | Explicit in issue |
| REQ-005 | Required Changes; Acceptance Criteria | `scripts/db/episodic_retention.py` | 1 | AC-004 | `tests/db/test_episodic_retention.py` | Explicit in issue |
| REQ-003 | Target Files (`schema_sql.py` CHECK literals); Constraints (fingerprint gate); AI Implementation Instruction; `schema_sql.py:115,116,134` | `scripts/db/schema_sql.py` | 2, 4 | AC-002 | `tests/db/test_create_schema.py`, `tests/db/test_session_consistency.py` | Explicit in issue |
| REQ-005 | Required Changes (DDL literals covered); `tests/db/test_create_schema.py:750-771` pin precedent | `scripts/db/schema_sql.py` | 2, 4 | AC-004 | `tests/db/test_create_schema.py`, `tests/db/test_session_consistency.py` | Derived from Step 2 verification |
| REQ-004 | Target Files (`agent/memory/enums.py` canonical members) | `scripts/agent/memory/enums.py` | 1 | AC-003 | `tests/agent` | Explicit in issue |
| REQ-005 | Target Files (`tests/db/test_session_consistency.py`); Testing Expectations | `tests/db/test_session_consistency.py` | 3, 4 | AC-004 | `tests/db/test_session_consistency.py` | Explicit in issue |
| REQ-005 | Target Files (`tests/db/test_episodic_retention.py`); Testing Expectations | `tests/db/test_episodic_retention.py` | 3 | AC-004 | `tests/db/test_episodic_retention.py` | Explicit in issue |
| REQ-006 | Documentation Impact; Constraints (`lint-imports` stays kept) | `docs/40_shared/shared_01_overview.md` | 3 | AC-005 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-210639 -->
