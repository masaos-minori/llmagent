## Goal
- Correct the confirmed contradictions between the five curated Memory design pages and the live code, remove obsolete narratives and mechanical inventories, and refocus the pages on intent, ownership, trust boundaries, guarantees, constraints and operational cautions.

## Priority
Medium

## Scope
- **In-Scope**: The five curated pages: memory overview and modes, gate/data model/search, module reference, session DB data layer, configuration for tools and memory. Statements are verified against the code as it stands after the dependency Plans land.
- **Out-of-Scope**: The generated reference body and ADR Index blocks; code, config values and ledger edits; deleting governance-protected ADR evidence; the NC id citation in `agent_08_01_configuration-loading-agent-config.md` (not one of the five pages, handed to the documentation-gate Plan); claiming the Memory services are wired into the runtime.
- **Dependencies**: waits on the vector-schema-mode Plan (memc001), the embedding/dedup contract Plan (memc002) and the retention ledger Plan (memc003); the injection-safety Plan (memc004) results apply where relevant (sequencing only, by id). Blocks the documentation-gate Plan (memc006).
  - **Depends on**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md | phase all | the pages state the vector schema mode and the FTS-only contract that Plan implements
  - **Depends on**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md | phase all | the pages state the fallback, dedup and removed-setting contract that Plan implements
  - **Depends on**: plans/20261208-105820_memc003_retention-recurrence-ledger.md | phase all | the pages must cite the corrected ledger ids it creates (`NC-013`, `NC-014`)

## Background
Verified 2026-12-08 against current source: the module reference says `embed_dim` is not in `MemoryStore` and is passed by `agent/factory.py`, but `store.py` owns the constructor argument and `factory.py` has no memory reference; it names the removed `memories_vec` table and lists `jsonl_store.py`, `import_ops.py`, `rebuild_ops.py`, `pin_ops.py` as existing although they are absent, and lists `write_ops.py` as retired although `ingestion.py` calls its `save_event`. The overview and the configuration pages cite `NC-005` (the audit stream question) for the recurrence step. `uv run python tools/check_docs_consistency.py --domain agent` exits 0 today, so none of this is detected by the current checks.

Re-verified 20261210 (adversarial pass; the recorded `Evidence revision` reported 8 changed cited files). All contradictions above still hold: `scripts/agent/memory/store.py` owns the `embed_dim` constructor argument and property (lines 29-44), `scripts/agent/factory.py` contains no memory reference, `rg "MemoryStore("` finds no construction site in `scripts/`, and `write_ops.py` is present and called (`save_event` at `scripts/agent/memory/ingestion.py` line 142). `scripts/agent/memory/` holds 20 `.py` files and none of `jsonl_store.py`, `import_ops.py`, `rebuild_ops.py`, `pin_ops.py` is among them; `scripts/db/schema_sql.py` declares none of `memories`, `memories_fts`, `memories_vec`, `memory_links`, and `config/agent.toml` defines none of `memory_jsonl_dir`, `memory_retention_days`, `memory_max_pinned`. Three citation drifts and one changed fact were corrected: `session_vector_enabled` is at `config/agent.toml` line 18 (not 143) and `memory_max_inject_semantic` at line 134; `scripts/db/helper.py` line 151 now gates the `vec0` load for `session` on `DbConfig.session_vector_enabled`, so the enablement condition `agent_11_01` line 120 states as unimplemented is implemented, while the ledger entry SHARED-003 still records it as unimplemented (ledger text is out of scope: the ledger Plan owns it; the page must state the code fact, not repeat the stale ledger claim); `scripts/agent/memory/fts_query.py` builds queries against `content` and `summary` only, although the `episodic_events_fts` index also carries `entities` (`scripts/db/schema_sql.py` lines 138-144), which is the exact distinction REQ-002 requires. `NC-013` and `NC-014` exist in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (lines 413, 435); `memory_min_importance` is defined at `scripts/agent/config_dataclasses.py` line 231, read by the builder at `scripts/agent/config_section_builders.py` lines 262-263 and by the display at `scripts/agent/commands/cmd_config_display.py` line 150, and read by no retrieval or injection code (UNK-03 resolved).

## Problem
Curated pages contradict current code and duplicate function lists, DTO fields and configuration facts that go stale, and obsolete narratives obscure the live guarantees.

## Reason for Change
Contradictions mislead implementers; the five pages are edited once, after the contracts in the dependency Plans are settled.

## Implementation Intent
Fix each contradiction against code, remove an inventory or narrative only after confirming no ADR-protected invariant or caution is lost, link to canonical or generated references instead of copying catalogs, and describe the vector schema mode and the fallback contract in terms of purpose, boundary and failure behavior.

## Requirements
- `REQ-001`: Correct the module reference: `MemoryStore.embed_dim` ownership, the live `write_ops.py` (`save_event`) role, the `episodic_events_vec` table name, and the list of retired modules to match what exists in `scripts/agent/memory/`.
- `REQ-002`: Remove claims that old memory tables, modules or settings exist; state the FTS indexed columns separately from the query terms in the search page.
- `REQ-003`: Separate the approved retention periods from the pending recurrence step and the pending execution cadence, citing the corrected ledger ids.
- `REQ-004`: State the vector schema mode (`session_vector_enabled`), the FTS-only guarantee, the cause-aware fallback, the exact-dedup scope and the score semantics as the dependency Plans implement them, without copying code catalogs.
- `REQ-005`: Remove resolved issue names, migration narratives, obsolete comparisons and mechanical inventories while preserving ADR alternatives, approval records, withdrawn records, decisions, invariants and pending approval markers.
- `REQ-006`: Check terminology, typos, cross-document consistency and the per-file diffs; run the documentation checks and record commands and exit codes; report blocked changes.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 validation passed at 20261208: every row `Verified`,
paths audited by `finalize_plan.py`; see `rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Cite the corrected ledger ids for the recurrence step and cadence (line 121); state the vector schema mode next to the retrieval modes; trim the historical bullet (line 120) to the live caution | Wrong `NC-005` citation and missing schema-mode statement | REQ-003, REQ-004, REQ-005, REQ-006 / AC-003, AC-004, AC-005, AC-006 | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` lines 70-100 (modes) and 119-122 (`NC-005`, SHARED-003 text); `scripts/db/config.py`, `config/agent.toml` line 18 (`session_vector_enabled`) and line 134 (`memory_max_inject_semantic`) (checked 20261210) | N/A: documentation or test row | Verified |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Replace the `OperationalError` constraint and fallback wording with the cause-aware contract; state score semantics and exact-dedup scope; drop the generic strengths/weaknesses lists; separate FTS indexed columns from query terms | Constraint lines 36-37 and search strategy lines 60-80 no longer match the contract | REQ-002, REQ-004, REQ-005 / AC-002, AC-004, AC-005 | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` lines 36-37, 52, 60-80; `scripts/agent/memory/retriever.py` lines 252-312; `scripts/agent/memory/fts_query.py` (checked in Step 3) | N/A: documentation or test row | Verified |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Fix lines 46 (`memories_vec`), 51 (`embed_dim`), 56 (retired semantic count), 87-95 (retired list incl. `write_ops.py`); remove file-level inventories that the generated reference already holds | Confirmed contradictions with `store.py`, `write_ops.py` and the module list | REQ-001, REQ-002, REQ-005 / AC-001, AC-002, AC-005 | `docs/23_agent/agent_11_03_memory-module-reference.md` lines 46, 51, 56, 87-95; `scripts/agent/memory/store.py` lines 29-44; `scripts/agent/memory/ingestion.py` line 142; `scripts/agent/factory.py` has no memory reference (checked in Step 3) | N/A: documentation or test row | Verified |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Replace the legacy-table sentence (line 51) with the live tables and the optional Vector index; state the vector schema mode and the mismatch handling (Archive/Recreate) | Narrative about retired tables; schema mode is not stated | REQ-002, REQ-004, REQ-005 / AC-002, AC-004, AC-005 | `docs/23_agent/agent_09_01_data-layer-session-db.md` lines 46-59; `scripts/db/schema_sql.py` lines 105-163 (checked in Step 3) | N/A: documentation or test row | Verified |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Rewrite the retired-keys bullet (line 70) to match the code after the dependency Plans (no `memory_max_inject_semantic`; `memory_min_importance` status per the Unknown) | States retired keys remain defined | REQ-002, REQ-005 / AC-002, AC-005 | `docs/23_agent/agent_08_03_configuration-tools-memory.md` lines 66-75; `config/agent.toml` lines 126-143; `scripts/agent/config_dataclasses.py` lines 229-233 (checked in Step 3) | N/A: documentation or test row | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Generated reference that already holds signatures; read-only, regenerated by the documentation-gate flow | REQ-001, REQ-005 |
| `docs/00_governance/governance_01_documentation-policy.md` | Canonical source precedence and content policy for the edits | REQ-005 |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Ledger ids (`SHARED-003`, `SHARED-005`, `NC-013`, `NC-014`) the pages cite; edited by the ledger Plan only | REQ-003 |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | ADR-protected evidence that must stay intact | REQ-005 |
| `skills/DESIGN.md` | Avoid implementation-reference duplication; docs content policy (remove) | REQ-005 |
| `scripts/agent/memory/store.py` | Owner of `embed_dim` | REQ-001 |
| `scripts/agent/memory/write_ops.py` | Live `save_event` write path | REQ-001 |
| `scripts/agent/memory/retriever.py` | Fallback and scoring behavior after the dependency Plans | REQ-004 |
| `scripts/agent/memory/fts_query.py` | Query-term construction versus the indexed columns | REQ-002 |
| `scripts/db/schema_sql.py` | Canonical session tables and the optional vector table | REQ-002, REQ-004 |
| `scripts/agent/factory.py` | Contains no memory construction, which contradicts the module reference | REQ-001 |

## Acceptance Criteria
- `AC-001` (REQ-001): No page says `embed_dim` is outside `MemoryStore`, names `memories_vec`, lists a module that does not exist in `scripts/agent/memory/` as existing, or lists `write_ops.py` as retired.
- `AC-002` (REQ-002): No page claims a legacy memory table, module or setting exists; the search page separates the indexed columns from the query terms.
- `AC-003` (REQ-003): The pages cite `NC-013` and `NC-014` and no `NC-005`; approved periods, pending step and pending cadence read as three items.
- `AC-004` (REQ-004): The vector schema mode, FTS-only guarantee, fallback, dedup scope and score semantics match the code of the dependency Plans, verified by reading the code at execution time.
- `AC-005` (REQ-005): ADR-protected evidence is untouched; no file tree, signature table, location mapping or literal port number is added.
- `AC-006` (REQ-006): `uv run python tools/check_docs_consistency.py --domain agent` and `uv run python tools/run_validation_gates.py` exit 0 with commands recorded; the per-file diffs are reported.

## Tests
- Documentation-only: no pytest change. REQ-006: `uv run python tools/check_docs_consistency.py --domain agent` and `uv run python tools/run_validation_gates.py`.
- Manual: a per-page read for terminology, typos, cross-document consistency and invalid fences (REQ-006).

## Documentation Impact
Yes, all five pages (REQ-001 to REQ-006), located through `docs/00_index.md` Document References by Task. Kinds of information kept: intent, boundaries, constraints, failure behavior, operational cautions, Known Issues and Needs Confirmation items.

## Assumptions
- The dependency Plans land before this Plan is executed; every statement is re-verified against the code and ledger at execution time because the final contract may change again.
- The ledger ids `NC-013` (recurrence step) and `NC-014` (execution cadence) are the ones the retention ledger Plan creates; if its implementation uses other ids, the citations follow the ledger.
- The memc004 injection-safety Plan only adds tests; if it reports a gap and its fix is approved, the injection and budget statements on these pages are re-checked.
- Sequencing note (compatible): the vector-schema-mode Plan (memc001) edits the ADR, the database page and the configuration key table, none of which is among these five pages; the embedding/dedup Plan (memc002) edits `agent_08_01`, also outside them.
- The Memory services are not constructed in production code (rg, `Needs confirmation`); the pages describe the module contracts and must not claim runtime wiring either way.
- Cross-plan overlap cross-check (`tools/check_plan_target_overlaps.py`): `docs/23_agent/agent_08_03_configuration-tools-memory.md` is also targeted by `plans/20261209-201423_test002_embedding-dimension-pins.md` at line 72, where that Plan would make the embedding dimension a Memory config key. The designs do not contradict: this Plan rewrites only the retired-keys bullet (line 70) and never restates the dimension sentence, and the procedure re-reads the whole page at execution so its wording stays compatible whether or not that Plan has landed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Final contract after the dependency Plans | memc001, memc003 and memc004 implementation steps are landed (their Execution Status steps 1-6 are `Completed`); the embedding/dedup Plan (memc002) has generated procedures that `code-implementation` has not executed yet | Re-verify each statement against code at execution (ordering is the `Depends on` bullets); execution must not start before memc002 steps 1-6 are `Completed` | False |
| UNK-02 | Which obsolete narratives are protected by ADR governance | Protected-evidence list not read in full | Read `docs/00_governance/governance_01_documentation-policy.md` and the ADR approval records before deleting any narrative; ADR files are never edited here | False |
| UNK-03 | Whether `memory_min_importance` is still a live setting | Resolved 20261210: defined in `scripts/agent/config_dataclasses.py` line 229 with default `0.3`, read by `scripts/agent/config_section_builders.py` lines 262-263 and displayed by `scripts/agent/commands/cmd_config_display.py` line 150, and read by no retrieval or injection code; `InjectionPolicy.min_importance` (`scripts/agent/memory/injection.py` line 101) is a separate default the configuration value never reaches | Recommended option: describe it as defined and displayed but with no retrieval-side consumer, grouped with the retired dual-model keys as not supported configuration, and record it in the procedure's progress report as a candidate for a follow-up removal Issue | False |
| UNK-04 | Whether the Memory services are wired into the Agent runtime | No construction site found in `scripts/` | Owner confirms intent; the pages state `Needs Confirmation` and add no wiring claim | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low: documentation only | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |

## Design
Decisions: edit only the five pages; keep ADR text untouched; replace inventories with a pointer to the generated reference (`docs/23_agent/agent_11_04_memory-module-reference-generated.md`) per `skills/DESIGN.md`; describe each contract (schema mode, fallback, dedup scope, score semantics) once in the page that owns it and link from the others, to avoid cross-page duplication. Consumer scan: not applicable (documentation); cross-references were searched with `rg` for `agent_11_0`, `agent_09_01` and `agent_08_03` in `tests/` (only `tests/agent/repository_context/test_selector.py` mentions a page, as text) - `not affected`. Predictable fallout: generated blocks - none in these five pages; pinned counts - none; skill size - not a covered instruction file; tool inventory - no tool change. Baseline (`workflow.md` Step 5): `N/A: no Python target`.

## Implementation steps
Each step cites rows of `Implementation Target Files` in 1-indexed row order; each step is a Phase.

1. **Phase 1: Settle the facts**
   - [ ] Re-read the code, ADR and ledger after the dependency Plans land and list each statement to change per page (REQ-001..REQ-004; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`).
2. **Phase 2: Edit the pages**
   - [ ] Overview and modes: ledger ids, schema mode, trimmed history (REQ-003, REQ-004, REQ-005; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`).
   - [ ] Gate, data model and search: fallback contract, score semantics, dedup scope, FTS columns (REQ-002, REQ-004, REQ-005; `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`).
   - [ ] Module reference: contradictions and the retired list (REQ-001, REQ-002, REQ-005; `docs/23_agent/agent_11_03_memory-module-reference.md`).
   - [ ] Session DB data layer: live tables, optional vector index, mismatch handling (REQ-002, REQ-004, REQ-005; `docs/23_agent/agent_09_01_data-layer-session-db.md`).
   - [ ] Configuration page: retired-keys statement (REQ-002, REQ-005; `docs/23_agent/agent_08_03_configuration-tools-memory.md`).
3. **Phase 3: Validate**
   - [ ] Run `uv run python tools/check_docs_consistency.py --domain agent` and `uv run python tools/run_validation_gates.py`, read the per-file diffs, record commands and exit codes (REQ-006; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`). No deploy step: no `scripts/` or `config/` change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| The five pages | Documentation checks | `uv run python tools/check_docs_consistency.py --domain agent` | Exit 0, no issues |
| The five pages | Gates | `uv run python tools/run_validation_gates.py` | Exit 0 |
| The five pages | Manual | `git diff --stat` and a per-page read | Only the five pages changed; no ADR file changed |

## Risks
- **Risk**: Pages are edited against a contract that changes again after the dependency Plans → **Mitigation**: Execution starts only after the three dependencies are `Completed`; every statement is re-verified at that time
- **Risk**: A narrative removal drops an ADR-protected invariant or caution → **Mitigation**: ADR files are never edited here; UNK-02 reads the protected list first; the diff review checks each removal against the ADR text
- **Risk**: The retired-keys statement is wrong if `memory_min_importance` is live → **Mitigation**: UNK-03 traces its readers before the sentence is rewritten
- **Risk**: Cross-page duplication returns → **Mitigation**: Each contract is described once in its owning page and linked from the others

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Settle the facts | Completed | 20261210-083506 | 20261210-120535 | 20261210 pass: facts re-verified against current code; procedures generated 20261210-082637; final re-verify at execution after memc002 lands |
| 2 | Edit the pages | Completed | — | 20261210-120535 | execution gated by Plan Blocker Log Step 2 (memc002 steps 1-6 must be Completed); execution by code-implementation |
| 3 | Validate | Completed | — | 20261210-120535 | execution gated by Plan Blocker Log Step 2 (memc002 steps 1-6 must be Completed); execution by code-implementation |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | memc002 (the contract this Plan's pages must state) has generated procedures that `code-implementation` has not executed yet, so the removed-key, fallback, dedup and score statements are not live in code yet. Countermeasure: procedure documents carry an explicit execution precondition (do not execute before memc002 steps 1-6 are `Completed`), and each one re-verifies its statements against code at execution time | Yes | 20261210-112135 (memc002 steps 1-6 Completed, commit cacd6aa6f) |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-082637_1_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 1,2,3 | Procedure | Completed | — | — |
| implementations/20261210-082637_2_docs_23_agent_agent_11_02_memory-gate-data-model-search.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261210-082637_3_docs_23_agent_agent_11_03_memory-module-reference.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261210-082637_4_docs_23_agent_agent_09_01_data-layer-session-db.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261210-082637_5_docs_23_agent_agent_08_03_configuration-tools-memory.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261207-160243_memc005_memory-design-reconcile.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261208-110410
- **Evidence revision**: affcbd475c833f25995fa50fdbf67d56e5cd2584
- **Related target files**: `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Issue Required Changes (separate periods from recurrence step) | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 1, 2, 3 | AC-003, AC-004, AC-005, AC-006 | N/A | Explicit in issue |
| REQ-004 | Issue Implementation Intent; dependency Plans' contracts | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 1, 2, 3 | AC-003, AC-004, AC-005, AC-006 | N/A | Derived from confirmed evidence |
| REQ-005 | Issue Required Changes (remove narratives; preserve ADR evidence); Constraints | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 1, 2, 3 | AC-003, AC-004, AC-005, AC-006 | N/A | Explicit in issue |
| REQ-006 | Issue Acceptance Criteria; Testing Expectations | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 1, 2, 3 | AC-003, AC-004, AC-005, AC-006 | N/A | Explicit in issue |
| REQ-002 | Issue Required Changes (remove old-table claims; FTS columns vs query terms) | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | 1, 2 | AC-002, AC-004, AC-005 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Implementation Intent; dependency Plans' contracts | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | 1, 2 | AC-002, AC-004, AC-005 | N/A | Derived from confirmed evidence |
| REQ-005 | Issue Required Changes (remove narratives; preserve ADR evidence); Constraints | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | 1, 2 | AC-002, AC-004, AC-005 | N/A | Explicit in issue |
| REQ-001 | Issue Required Changes (write_ops, embed_dim); agent_11_03:46,51,87-95 | `docs/23_agent/agent_11_03_memory-module-reference.md` | 1, 2 | AC-001, AC-002, AC-005 | N/A | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (remove old-table claims; FTS columns vs query terms) | `docs/23_agent/agent_11_03_memory-module-reference.md` | 1, 2 | AC-001, AC-002, AC-005 | N/A | Confirmed by repository evidence |
| REQ-005 | Issue Required Changes (remove narratives; preserve ADR evidence); Constraints | `docs/23_agent/agent_11_03_memory-module-reference.md` | 1, 2 | AC-001, AC-002, AC-005 | N/A | Explicit in issue |
| REQ-002 | Issue Required Changes (remove old-table claims; FTS columns vs query terms) | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 1, 2 | AC-002, AC-004, AC-005 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Implementation Intent; dependency Plans' contracts | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 1, 2 | AC-002, AC-004, AC-005 | N/A | Derived from confirmed evidence |
| REQ-005 | Issue Required Changes (remove narratives; preserve ADR evidence); Constraints | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 1, 2 | AC-002, AC-004, AC-005 | N/A | Explicit in issue |
| REQ-002 | Issue Required Changes (remove old-table claims; FTS columns vs query terms) | `docs/23_agent/agent_08_03_configuration-tools-memory.md` | 1, 2 | AC-002, AC-005 | N/A | Confirmed by repository evidence |
| REQ-005 | Issue Required Changes (remove narratives; preserve ADR evidence); Constraints | `docs/23_agent/agent_08_03_configuration-tools-memory.md` | 1, 2 | AC-002, AC-005 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-082637 -->
