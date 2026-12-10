## Goal

Correct `docs/23_agent/agent_11_01_memory-overview-and-modes.md`: cite the retention ledger ids the ledger Plan created instead of `NC-005`, state the vector schema mode next to the retrieval modes, and trim the historical bullet to the live caution (`REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`; `AC-003`, `AC-004`, `AC-005`, `AC-006`).

## Scope
**Release unit**: N/A: not part of a release unit

One curated page: `docs/23_agent/agent_11_01_memory-overview-and-modes.md`. Documentation-only: no code, config or ledger change.

## Assumptions

- Verified 20261210: line 121 cites `NC-005` for the recurrence step and line 120 states that `scripts/db/helper.py` does not gate the `session` `vec0` enablement condition; both are wrong against current code and current ledger.
- Verified 20261210: `NC-013` (the undecided recurrence step value) and `NC-014` (the undecided retention execution cadence) exist in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` lines 413 and 435, and `SHARED-005` carries the approved-periods entry that names them (lines 186-191). 3b correction 20261210: `NC-005` is no longer a ledger item at all — the retention ledger Plan removed it from `governance_03`, so the page's citation is dangling, not a wrong pointer to another item; removing the citation is the fix. The dangling `NC-005` citation left in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` line 213 is outside this Plan (handed to the documentation-gate Plan per the Plan Scope) and is reported as a follow-up finding, not fixed here.
- Verified 20261210: `scripts/db/helper.py` line 151 gates the `vec0` load for the `session` store on `DbConfig.session_vector_enabled`, and `session_vector_enabled = true` sits at `config/agent.toml` line 18. The ledger entry SHARED-003 still records the enablement condition as unimplemented; the ledger is not a target of this Plan, so this page states the code fact and does not copy the stale ledger wording.
- Execution precondition (Plan Blocker Log, Step 2): do not execute before the embedding/dedup Plan's steps 1-6 are `Completed`, because the removed-setting and fallback statements this page must match are what that Plan implements. Re-read every statement against current code at execution time.
- `memory_max_inject_semantic` is at `config/agent.toml` line 134 today and this page does not name it, so its removal does not create an edit here; if the page names any memory setting at execution time, re-verify it exists.

## Design decisions

- State each contract once in the page that owns it and link from the others (Plan Design): the schema-mode contract is owned by the Session DB page (Plan row 4) and the fallback contract by the gate/search page (Plan row 2); this page states only what the mode means for retrieval and links to both.
- Keep the ADR-008 Decision Detail 09 citation: `docs/00_governance/governance_01_documentation-policy.md` (Retain row) requires the current decision, its rationale and Invariants to stay, so the trim at line 120 removes only the superseded code claim, not the ADR reference.
- Keep SHARED-003 named as the open ledger item for the memory-model scope: the item is still open, only its implementation half changed.

## Alternatives considered

- Rewrite the two Known Limitations bullets as a copy of the SHARED-003 ledger text: rejected, the ledger entry is a work register, not documentation content, and its `helper.py` claim is itself stale.
- Delete the whole historical bullet: rejected, it is the record that the legacy Semantic Memory model and memory JSONL are historical record, which the removed-surface scan test and `check_docs_consistency.py` treat as required historical framing in `docs/`.

## Implementation
### Target file
`docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Procedure
- Replace `NC-005` with `NC-013` in the retention sentence at line 121 and add `NC-014` for the execution cadence, so the retention statement reads as three items: the approved periods per Episodic event type (configuration in `config/agent.toml`, applied by `scripts/db/episodic_retention.py`), the undecided recurrence step value (`NC-013`), and the undecided retention execution cadence (`NC-014`).
- Rewrite the first half of line 120 to state the live fact: the `session` `vec0` enablement condition is implemented as the `session_vector_enabled` mode, which `scripts/db/helper.py` applies when opening `session.sqlite`; keep the SHARED-003 and ADR-008 Decision Detail 09 references for the memory-model scope that remains open.
- Add a short statement immediately after the mode table (lines 74-79): the four modes describe retrieval behaviour, and independently `session_vector_enabled` in the `[db]` section decides whether the vector index exists at all; with the mode off every mode that uses vectors degrades to the FTS-only path because `episodic_events_vec` is absent. Link to `agent_09_01_data-layer-session-db.md` for the schema-mode contract and to `agent_11_02_memory-gate-data-model-search.md` for the fallback contract, without restating either.
- Do not change the mode table rows or the mode-transition bullets: `agent_08_03_configuration-tools-memory.md` stays the canonical mode-table definition.

### Method
- Sentence-level edits inside `### Memory Modes` and `## Known Limitations / Unresolved Issues`; no new section and no heading rename.
- No `Needs Confirmation` marker is added here: the wiring question (Plan UNK-04) is stated on the pages that describe construction, and this page states no wiring claim either way.

### Details
- The retention sentence at line 121 also carries the context-overflow statement (`REASON_IRREDUCIBLE_OVERFLOW` in `scripts/agent/context_budget.py`) and the Session DB schema-mismatch statement (ADR-008 Decision Detail #22). Both stay; only the ledger citation and the three-item separation change.
- `scripts/db/config.py` line 48 declares `session_vector_enabled: bool = True` and line 234 reads it from the `[db]` section; name the setting, do not copy the reader code.

## Compatibility considerations

- `docs/23_agent/agent_11_01_memory-overview-and-modes.md` is cross-linked from `agent_11_02`, `agent_11_03` and `agent_08_03`; those pages are Plan rows 2 and 3 and their own procedures keep their links intact, so no link rewrite is needed here.
- The ledger text (`governance_03`) is owned by the retention ledger Plan; this document reads it for the ids and never edits it.

## Security considerations

- N/A: documentation-only edit; no trust boundary changes. The trust-boundary statement at line 68 (injected snippets are data, never instructions) is untouched.

## Rollback considerations

- Revert this file alone (`git checkout -- docs/23_agent/agent_11_01_memory-overview-and-modes.md`); no generated artifact depends on it.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain agent` exits 0.
- `uv run python tools/run_validation_gates.py` exits 0.
- `git diff --stat` shows only the five curated pages changed across the Plan, and no file under `docs/10_adr/` or `docs/00_governance/`.
- Manual read of the page for terminology, typos and fence integrity (`REQ-006`).

## Completion criteria

- The page cites `NC-013` and `NC-014` and contains no `NC-005` citation.
- The page states the `session_vector_enabled` schema mode next to the retrieval modes and no longer claims `scripts/db/helper.py` fails to gate the `vec0` load.
- Both validation commands exit 0, with the commands and exit codes recorded in the execution report.

## Out of Scope

- The ledger entry text for SHARED-003, `NC-005`, `NC-013` and `NC-014` (owned by the ledger Plan).
- The FTS-only and fallback contract wording, owned by `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` (Plan row 2), and the schema-mode contract wording, owned by `docs/23_agent/agent_09_01_data-layer-session-db.md` (Plan row 4).
- Any change to the mode table, which `agent_08_03_configuration-tools-memory.md` owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-verify the page's statements against current code and the ledger (precondition: dependency Plan steps 1-6 `Completed`) | Completed | — | 20261210-111153 | re-verify: Pass; 3b correction: NC-005 removed from ledger by memc003, citation is dangling; helper.py:151 gates session vec0 (verified); config/agent.toml:18, config.py:48/234 verified; NC-013/NC-014 at governance_03:413/435 verified |
| 2 | Apply the Procedure edits to the page | Completed | 20261210-111201 | 20261210-111249 | edits: Files: docs/23_agent/agent_11_01_memory-overview-and-modes.md; mode-table paragraph + 3-item retention sentence + DD-09 fact |
| 3 | Run the documentation checks and record commands and exit codes | Completed | — | 20261210-111249 | checks: N/A: documentation-only change; replaced by run_validation_gates.py (Pass) + check_docs_consistency.py --domain agent (Pass, exit 0) |
| 4 | Read the per-file diff and report it | Completed | — | 20261210-111249 | `git diff --stat` |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Dependency Plan memc002 procedures are not executed yet; the contract statements must be re-verified after they land | Yes | 20261210-112135 (memc002 steps 1-6 Completed, commit cacd6aa6f) |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`
- **Source issue**: issues/20261207-160243_memc005_memory-design-reconcile.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-110410_memc005_memory-design-reconcile.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-082637
- **Related target files**: `docs/23_agent/agent_11_01_memory-overview-and-modes.md`
