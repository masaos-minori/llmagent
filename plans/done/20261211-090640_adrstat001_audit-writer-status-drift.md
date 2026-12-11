## Goal
- Make the implementation-status statements of ADR-018, ADR-001, and ADR-012 agree with the code: the Audit Writer process, its IPC surface, the client call sites, the query interface, and the Agent startup launch are implemented, and only the `registry/component_mandatoriness.yaml` row for the Writer remains later work, without touching any Decision, Invariant, Approval, Known Deviation, or pending approval text.

## Priority
Medium

## Scope
- **In-Scope**: remove "the audit query interface is not implemented" from the ADR-018 context and align it with `docs/41_db/db_10_audit_store.md`; rewrite the ADR-018 `## Implementation References` paragraph to the current state; update the status mentions in ADR-001 (the Implementation Notes bullet and the Related ADRs item) and ADR-012 (the Data Ownership sentence that says ADR-018 is not implemented and describes a JSON-lines record, and the Related ADRs item); record the result of one repository-wide search of `docs/` for "not implemented" near "Audit Writer" or "ADR-018" as fixed or intentionally kept.
- **Out-of-Scope**: ADR Index verification cells and any `AUTO-GENERATED` block regeneration; approving or changing NC-011, NC-012, AAL-021 to AAL-023, AAL-044, or NC-015; adding the component-mandatoriness registry row; Writer behavior, tests, or `session_vector_enabled`; the stale Writer sentence in `docs/91_security/security_01_architecture-and-trust-boundaries.md` and the ADR-008 Known Deviations bullets that cite SHARED-009 (a sibling Issue, adrdev001, owns them); the retired `db.py` reference in ADR-006 (evbc005 owns it); the stale "is not implemented" sentence in the ADR-013 Data Ownership section (a stale hit outside the three named ADRs, reported as a follow-up and left unchanged here, see Design); the ADR-008 amendment record of 2026-12-06 (approval text, historical); any other ADR cleanup.
- **Dependencies**: coordination only, no required order: the gitreview007 Issue also lists ADR-012 as a target; the two edits stay on different passages. The Writer status wording stays identical to the one adrdev001 will use.

## Background
- ADR-018 states in its opening paragraph that the Writer process, IPC surface, client call sites, and the Agent startup launch are implemented in `scripts/audit_store/`, and in the same sentence that "the audit query interface is not implemented". Its `## Implementation References` paragraph says the Writer process, IPC surface, and client call sites "are not implemented" and that "later implementation issues own" them.
- The code exists: `scripts/audit_store/writer_main.py`, `writer_server.py`, `writer_config.py`, `socket_writer.py`, `client.py`, `ipc_protocol.py`, and `maintenance_query.py` (`run_query`); `deploy/start_agent.sh` carries an `audit-writer` block and `deploy/deploy.sh` copies `config/audit_writer.toml`. `docs/41_db/db_10_audit_store.md` states that the read path of the query interface is current behavior.
- ADR-001 (Implementation Notes and Related ADRs) and ADR-012 (Related ADRs) still call ADR-018 "`Accepted`, not implemented" or "a future Audit Writer boundary". ADR-012's Data Ownership paragraph also says ADR-018 is not implemented and that each call produces one JSON-lines record through the shared MCP audit helper, while `scripts/mcp_servers/audit.py` now appends through the audit client and `scripts/agent/tool_audit.py` appends `tool_approval` events through the client.
- ADR-018 Decision 10 states that the registry row recording the Writer's component-mandatoriness classification is later work; `registry/component_mandatoriness.yaml` has no audit entry, so that sentence stays true.
- The ADR checkers (`check_adr_structure.py`, `check_adr_authority.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`) exit 0 on the current tree, so no gate detects the stale passages.

## Problem
A reader of ADR-001 or ADR-012 concludes that audit evidence has no process boundary yet, and a reader of ADR-018's Implementation References concludes the Writer must still be built. Both are wrong, and no checker detects the mismatch.

## Reason for Change
The Writer was implemented on 2026-12-07 to 2026-12-09 and the ADR text was only partly updated. The contradiction can lead an AI implementer to rebuild or bypass the Writer. Nothing fails today, so the priority is Medium.

## Implementation Intent
State the current behavior in each passage: the Writer process, IPC surface, clients, query interface, and Agent startup launch are implemented, and only the registry row stays later work. Express status through a reference to `scripts/audit_store/` and `docs/41_db/db_10_audit_store.md` instead of a file inventory. Keep every protected passage unchanged and record, for the three items that the preservation checker compares by exact text, why each changes.

## Requirements
- `REQ-001`: The ADR-018 opening paragraph MUST NOT say the audit query interface is not implemented, and MUST agree with `docs/41_db/db_10_audit_store.md` that the read path is current behavior.
- `REQ-002`: The ADR-018 `## Implementation References` paragraph MUST state that the Writer process, IPC surface, client call sites, and query interface are implemented in `scripts/audit_store/` (see db_10), keep the registry-row statement of Decision 10 consistent with it, and the ADR-018 opening paragraph and Implementation References MUST agree.
- `REQ-003`: ADR-001 MUST describe ADR-018 as implemented in its Implementation Notes bullet and Related ADRs item, with no "future boundary" or "not implemented" wording, and the sentence that INV-11's content rule stays as stated MUST remain.
- `REQ-004`: ADR-012 MUST describe ADR-018 as implemented in its Data Ownership paragraph and Related ADRs item, MUST NOT describe the audit record as a JSON-lines record from the shared MCP audit helper, and MUST keep the statement that Decision Details #7 and #10 govern the record content.
- `REQ-005`: No Decision, Invariant, Approval, Known Deviation, `Current Decision Approval`, front matter, or H2 sequence text changes; `uv run python tools/check_adr_preservation.py` reports ERROR only for the three expected item-text changes named in Design, and no WARNING other than the expected Data Ownership section text change of ADR-012; the four ADR structure checkers, `check_docs_content_policy.py --strict`, and `generate_adr_authority.py --check` exit 0.
- `REQ-006`: The one search of `docs/` for "not implemented" near "Audit Writer" or "ADR-018" MUST have each hit recorded as fixed or intentionally kept, in the change report.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Correct the opening paragraph's trailing query-interface clause and rewrite the `## Implementation References` paragraph | Both passages contradict the ADR's own Decision 3 text, its line 79 statement, and `db_10_audit_store.md` | REQ-001, REQ-002, REQ-005; Acceptance Criteria 1, 3 | Opening paragraph lines 46-50 ("is not implemented" at line 50); Implementation References lines 371-376; `scripts/audit_store/maintenance_query.py` defines `run_query` (line 194); `docs/41_db/db_10_audit_store.md` line 27 (checked in Step 2) | N/A: documentation-only; checkers listed in Validation plan | Verified |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Update the Implementation Notes bullet and the Related ADRs item for ADR-018 | Line 225 calls ADR-018 "not implemented" and "a future Audit Writer boundary"; line 273 calls it "not implemented" | REQ-003, REQ-005; Acceptance Criteria 2, 3 | `scripts/agent/tool_audit.py` line 311 appends `tool_approval` events through the client, so INV-11's audit log is the Writer path; lines 225 and 273 (checked in Step 2) | N/A: documentation-only; checkers listed in Validation plan | Verified |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Update the Data Ownership paragraph and the Related ADRs item for ADR-018 | Line 159 says ADR-018 is not implemented and that the record is a JSON-lines record from the shared helper; line 213 calls ADR-018 "not implemented" | REQ-004, REQ-005; Acceptance Criteria 2, 3 | `scripts/mcp_servers/audit.py` module docstring: all ten MCP servers append through the client; no `jsonl` or "JSON-lines" match under `scripts/mcp_servers/git` or `audit.py` (checked in Step 2) | N/A: documentation-only; checkers listed in Validation plan | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks.
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/41_db/db_10_audit_store.md` | Canonical source for the audit query interface and the Writer status; cited instead of a file inventory | REQ-001, REQ-002 |
| `scripts/audit_store/maintenance_query.py` | Confirms the query interface exists (`run_query`) | REQ-001, REQ-002 |
| `scripts/audit_store/writer_main.py` | Confirms the Writer process entry point | REQ-002 |
| `scripts/audit_store/client.py` | Confirms the client call sites | REQ-002, REQ-003 |
| `scripts/mcp_servers/audit.py` | Confirms that the MCP audit helper appends through the client, not as a JSON-lines record | REQ-004 |
| `scripts/agent/tool_audit.py` | Confirms that `tool_approval` events (INV-11) are appended through the client | REQ-003 |
| `deploy/start_agent.sh` | Confirms the Agent startup launch (`audit-writer` block) | REQ-002 |
| `registry/component_mandatoriness.yaml` | Confirms no audit entry exists, so the Decision 10 registry-row sentence stays true | REQ-002 |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Holds the protected 2026-12-06 amendment record and the SHARED-009 bullets owned by adrdev001; read, never edited | REQ-005 |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Holds the out-of-scope stale sentence found by the one `docs/` search; read, never edited | REQ-006 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-002): ADR-018 contains no statement that the Writer process, IPC surface, client call sites, or query interface is not implemented; its opening paragraph and Implementation References agree.
- AC-2 (REQ-003, REQ-004): ADR-001 and ADR-012 describe ADR-018 as implemented, with no "future boundary" wording, and ADR-012 no longer calls the audit record a JSON-lines record of the shared helper.
- AC-3 (REQ-005): `uv run python tools/check_adr_preservation.py` reports ERROR only for the three expected item-text changes (ADR-018 Implementation References item, ADR-001 Related ADRs item, ADR-012 Related ADRs item); `check_adr_structure.py`, `check_adr_authority.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`, `check_docs_content_policy.py --strict`, and `generate_adr_authority.py --check` exit 0.
- AC-4 (REQ-005): `uv run python tools/run_validation_gates.py` passes for the changed files.
- AC-5 (REQ-006): the change report lists each `docs/` hit of the one search as fixed or intentionally kept.

## Tests
- Documentation consistency checks only (no behavior change): `REQ-005` is exercised by the ADR checkers and `check_adr_preservation.py` against `HEAD`, recorded with commands and exit codes.
- `REQ-001` to `REQ-004`: a manual read of each changed passage against `scripts/audit_store/`, `scripts/mcp_servers/audit.py`, `scripts/agent/tool_audit.py`, and `db_10_audit_store.md`.
- `REQ-006`: `rg -n -i "not implemented" docs` filtered to lines naming "Audit Writer" or "ADR-018", run once.

## Documentation Impact
The three ADRs are the only documents changed (`REQ-001` to `REQ-004`). They state current implementation status and the remaining registry-row work only. The status of INV-20/21/22 in the ADR Index is handled by another Plan, and `docs/10_adr/` is located through `docs/00_index.md`'s "Document References by Task" table.

## Assumptions
- The status text is hand-written: none of the three files contains an `AUTO-GENERATED` marker (`grep -c` returned 0 for each), so the passages are not generated blocks.
- The Related ADRs item in ADR-001 and ADR-012 and the Implementation References paragraph in ADR-018 are compared by exact text by `tools/check_adr_preservation.py` (`_list_items`, lines 219-221 and 301-308), which is documented as a check for shortening or rewording without intent to change content. An intentional status correction of these three items therefore cannot pass that check without ERROR; the Plan accepts exactly these three ERRORs and requires any other finding to be zero. The Issue's constraint "reports no ERROR" and its Required Changes conflict on these items (see UNK-01); the Required Changes are the primary intent.
- The compatible overlap with the gitreview007 Issue on ADR-012 is resolved by editing different passages (Data Ownership paragraph and Related ADRs item here).
- The Issue's line numbers for ADR-001 (225, 273) and ADR-012 (213) and ADR-018 (50, 373-376) still match the current text (checked in Step 2).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the maintainer accepts the three intentional `check_adr_preservation.py` ERRORs on the Related ADRs and Implementation References items, which `governance_01_documentation-policy.md` says to report for maintainer approval when a rule conflicts | No maintainer statement on status-only edits to these items | Report the three findings with a sentence-level mapping in the change report; if the maintainer refuses, the items stay verbatim and this Plan is amended with the owner's decision | False |
| UNK-02 | Whether the registry-row work should be recorded as a Known Issue instead of a sentence in Decision 10 | No decision found | Keep the existing Decision 10 sentence; no change here | False |
| UNK-03 | Whether a document outside `docs/10_adr/` besides the two named out-of-scope files still says the Writer is not implemented | The one `docs/` search runs in the implementation phase | Run the one search and record each hit as fixed or intentionally kept (REQ-006) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Modify | Low: documentation text only; the ADR authority and invariant checkers read it | N/A | N/A | not applicable (rsynced) |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A (3 documentation files, no interface, no schema), decided in Step 3. Python quality baseline: `N/A: no Python target`.
- Target statements (English, one claim per sentence, `docs/` content policy): ADR-018 opening paragraph ends after the Agent startup launch clause and says the read path of the query interface is current behavior (see db_10); ADR-018 Implementation References says the Writer process, IPC surface, client call sites, and query interface are implemented in `scripts/audit_store/` (see db_10) and that only the `registry/component_mandatoriness.yaml` row for the Writer is later work; ADR-001 line 225 says the audit log of Decision Detail 10 and INV-11 is the path through the Audit Writer boundary of ADR-018 and that INV-11's content rule stays as stated; the Related ADRs items of ADR-001 and ADR-012 drop "not implemented" and say `Accepted`, implemented; ADR-012's Data Ownership paragraph says the audit record is appended through the audit client by the shared MCP audit helper and that the Writer boundary is owned by ADR-018.
- Expected `check_adr_preservation.py` output (REQ-005): ERROR for exactly the ADR-018 Implementation References item, and the ADR-001 and ADR-012 Related ADRs items (exact-text set comparison); WARNING for the ADR-012 `## Data Ownership and Persistence` section text, which carries a sentence-level mapping in the change report. Any other finding fails the change.
- Search result of Step 2 (the one `docs/` search): ADR-013 `## Data Ownership` says the ADR-018 boundary "is not implemented" (stale, outside the Issue's three files and its "edit only the three ADR files" instruction: intentionally kept here and reported for a separate Issue); the ADR-008 2026-12-06 amendment record repeats the old status as an approval record (protected, intentionally kept); `security_01_architecture-and-trust-boundaries.md` says "not implemented yet (SHARED-009)" (owned by adrdev001, out of scope).
- Consumer scan: no symbol, schema, or constant changes, so `scan_change_consumers.py` is not applicable. Predictable fallout: no tool is added or removed, no covered instruction file gains text, no pinned count applies, and no generated block changes — not affected.

## Implementation steps
1. **Phase 1: Correct ADR-018**
   - [ ] Remove the trailing query-interface clause of the opening paragraph and rewrite the Implementation References paragraph (REQ-001, REQ-002, REQ-005; `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`)
2. **Phase 2: Correct ADR-001**
   - [ ] Rewrite the Implementation Notes bullet and the Related ADRs item for ADR-018 (REQ-003, REQ-005; `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`)
3. **Phase 3: Correct ADR-012**
   - [ ] Rewrite the Data Ownership sentences and the Related ADRs item for ADR-018 (REQ-004, REQ-005; `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`)
4. **Phase 4: Verification (no deploy step)**
   - [ ] Run the ADR checkers, `check_adr_preservation.py`, `check_docs_content_policy.py --strict`, `generate_adr_authority.py --check`, and `uv run python tools/run_validation_gates.py`; run the one `docs/` search and record each hit (REQ-005, REQ-006; all three target files). No file under `scripts/` or `config/` changes, so no deploy step is required.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Documentation consistency | `uv run python tools/check_adr_structure.py`; `check_adr_authority.py`; `check_adr_reference.py`; `check_adr_invariant_matrix.py`; `generate_adr_authority.py --check` | Exit 0 |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`, `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Preservation and policy | `uv run python tools/check_adr_preservation.py`; `uv run python tools/check_docs_content_policy.py --strict` | Only the three expected item-text ERRORs and the expected ADR-012 section WARNING; policy check exits 0 |
| All three files | Gate runner | `git add -N` for new files, then `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: a rewritten Related ADRs or Implementation References item trips `check_adr_preservation.py` and is read as lost content → **Mitigation**: the Plan names the three expected ERRORs, requires a sentence-level mapping in the change report, and fails on any other finding (UNK-01).
- **Risk**: the edit alters a protected passage (Decision, Invariant, Approval, Known Deviation, pending approval) → **Mitigation**: only the named passages change; the preservation checker reports any other change, and implementation stops if a fix requires protected content.
- **Risk**: a new statement describes an unapproved decision as approved → **Mitigation**: statements state implementation status only and cite `scripts/audit_store/` and db_10; no approval wording is added.
- **Risk**: the edit to ADR-012 collides with the gitreview007 edit → **Mitigation**: different passages; re-read the file before editing and check overlap after both Plans are frozen.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Correct ADR-018 opening paragraph and Implementation References | Completed | — | 20261211-095425 |  |
| 2 | Correct ADR-001 Implementation Notes bullet and Related ADRs item | Completed | — | 20261211-095425 |  |
| 3 | Correct ADR-012 Data Ownership paragraph and Related ADRs item | Completed | — | 20261211-095425 |  |
| 4 | Verification: ADR checkers, preservation check, policy check, validation gates, one `docs/` search | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-092912_01_docs_10_adr_adr_02_01_018_platform-audit-writer-process-boundary.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-092912_02_docs_10_adr_adr_02_02_001_agent-workflow-engine-mandatory.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-092912_03_docs_10_adr_adr_02_03_012_mcp-git-server-side-write-enforcement.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261210-093032_adrstat001_audit-writer-status-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-090640
- **Evidence revision**: 4d837de2b32e8150849ad213a3a4e7ff62fe1689
- **Related target files**: `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`, `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes 1; Background (ADR-018 line 50) | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 1 | AC-1 | Manual read against `docs/41_db/db_10_audit_store.md`; `check_adr_authority.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes 2; Background (ADR-018 lines 373-376) | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 1 | AC-1 | Manual read; `check_adr_preservation.py` (expected item ERROR) | Confirmed by repository evidence |
| REQ-005 | Issue Constraints 1-2; Acceptance Criteria 3; conflict with Required Changes found in Step 2 | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 1 | AC-3, AC-4 | `check_adr_preservation.py`; the four ADR checkers; `run_validation_gates.py` | Derived from confirmed evidence |
| REQ-003 | Issue Required Changes 3 (ADR-001 lines 225, 273) | `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | 2 | AC-2 | Manual read; `check_adr_preservation.py` (expected item ERROR) | Confirmed by repository evidence |
| REQ-005 | Issue Constraints 1-2; Acceptance Criteria 3; conflict with Required Changes found in Step 2 | `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | 2 | AC-3, AC-4 | `check_adr_preservation.py`; the four ADR checkers; `run_validation_gates.py` | Derived from confirmed evidence |
| REQ-004 | Issue Required Changes 3 (ADR-012 line 213); Data Ownership line 159 found in Step 2 | `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | 3 | AC-2 | Manual read; `check_adr_preservation.py` (expected item ERROR and section WARNING) | Derived from confirmed evidence |
| REQ-005 | Issue Constraints 1-2; Acceptance Criteria 3; conflict with Required Changes found in Step 2 | `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | 3 | AC-3, AC-4 | `check_adr_preservation.py`; the four ADR checkers; `run_validation_gates.py` | Derived from confirmed evidence |
| REQ-006 | Issue Required Changes 5 | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 4 | AC-5 | One `rg` search of `docs/`, hits recorded in the change report | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-092912 -->
