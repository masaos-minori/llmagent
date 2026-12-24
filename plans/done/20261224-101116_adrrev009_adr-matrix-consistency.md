## Goal
- Fix the three verified consistency defects from the ADR review: the schema-qualified access check missing the `mcp_dedup` and `audit` aliases, the stale "no Unix domain socket" constraint in ADR-018, and the missing ADR-008 INV-21 in the index Pipeline Mapping Summary; and keep the unverified review items as tracked unknowns.

## Priority
Medium

## Scope
- **In-Scope**: the regex extension with tests; one ADR-018 Constraints sentence; one index summary entry.
- **Out-of-Scope**: the agent-reported items that are not verified (ADR-009 query/index token drift, failure-classification authority target, cross-store restore order, ADR-004 Group 7 and INV-09 applicability, ADR-017 threat-model limits, MCP failure_category and registry authority); decision-changing edits; the ADR-004 INV-07/INV-10 rows and ADR-013 INV-04/INV-06 citations (verified as not defective).
- **Dependencies**: N/A: none. Other Plans edit different lines of the same ADR-018 file, the index, and `tools/check_db_separation.py` (see Assumptions).

## Background
- `tools/check_db_separation.py` `_QUALIFIED_RE` matches `FROM|JOIN` followed by `rag|session|workflow|eventbus|mdq` and a table name; `mcp_dedup.` and `audit.` are not covered. `rg -n -i "\b(FROM|JOIN)\s+(mcp_dedup|audit)\.\w+" scripts tools` finds no existing use, so the extension flags nothing today.
- ADR-018 Constraints say "The repository has no Unix domain socket server or client (verified 2026-12-02)"; `scripts/audit_store/socket_writer.py`, `client.py`, and `ipc_protocol.py` now exist.
- The index row for ADR-008 INV-21 reads Partial, but the "CI (pull request), Partial" line of the Pipeline Mapping Summary lists only ADR-008 INV-19, INV-20 and INV-22.
- Verified as not defective: the two ADR-004 rows for INV-07/INV-10 (distinct scopes, consistent Partial summary) and the ADR-013 INV-04/INV-06 citations (the cited tests exist and the Partial wording names the unverified scope).

## Problem
The cross-store access checker cannot see two of the seven store aliases, and two documents state facts that are no longer true or complete.

## Reason for Change
Non-blocking consistency; the checker gap would hide a future violation and the stale constraint can mislead a reader about the audit transport.

## Implementation Intent
Extend the alias group by the two missing store names and cover each with a positive test; correct the ADR-018 sentence to a present-tense statement without a dated verification; add the missing summary entry. ADR-018's Constraints sentence is a statement of fact, not decision text, so no pending form is needed. The unverified items are not touched; any confirmed one becomes its own issue.

## Requirements
- `REQ-001`: `_QUALIFIED_RE` also matches `FROM|JOIN mcp_dedup.<table>` and `FROM|JOIN audit.<table>` in SQL string constants, and existing detections are unchanged.
- `REQ-002`: ADR-018's constraint no longer claims the repository has no Unix domain socket server or client and carries no dated verification.
- `REQ-003`: The Pipeline Mapping Summary Partial line lists ADR-008 INV-21.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_db_separation.py` | Modify `_QUALIFIED_RE` to add the `mcp_dedup` and `audit` aliases. | The checker must cover every store alias of INV-19. | `REQ-001`, `AC-1` | `_QUALIFIED_RE` alternation lists five names; used once at the schema-qualified finding; file is 26750 B, under the 32768 B gate (checked in Step 3) | `tests/tools/test_check_db_separation.py` | Verified |
| `tests/tools/test_check_db_separation.py` | Modify by adding positive tests for the two aliases and a negative test for a docstring and a similarly named identifier. | Pins the new coverage and the false-positive boundary. | `REQ-001`, `AC-1` | `test_detects_qualified_mdq_table_access` is the model (a `FROM mdq.chunks` string constant under a temporary `scripts` directory) (checked in Step 3) | itself | Verified |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Modify the Constraints sentence about the Unix domain socket. | The sentence is stale. | `REQ-002`, `AC-2` | Constraints line 70 states the claim with "verified 2026-12-02"; `scripts/audit_store/socket_writer.py`, `client.py`, `ipc_protocol.py` exist (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_01_index.md` | Modify the "CI (pull request), Partial" line of the Pipeline Mapping Summary. | ADR-008 INV-21 is Partial in its row but missing here. | `REQ-003`, `AC-3` | Row 232 reads Partial; summary line 268 lists INV-19, INV-20, INV-22 (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/socket_writer.py` | Evidence for the audit transport sentence. | `REQ-002` |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | INV-19 defines the prohibition the checker enforces. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the new tests detect `FROM mcp_dedup.x` and `JOIN audit.y` in a string constant and ignore the same text in a docstring; the existing tests and `uv run python tools/check_db_separation.py` on the repository report no violation.
- `AC-2` (`REQ-002`): `rg -n "no Unix domain socket" docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` returns no match and the sentence states the current transport facts without a date.
- `AC-3` (`REQ-003`): the Partial summary line contains ADR-008 INV-21; `uv run python tools/check_adr_structure.py` and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`: three tests in `tests/tools/test_check_db_separation.py` (mcp_dedup alias, audit alias, docstring ignored); run `uv run pytest tests/tools/test_check_db_separation.py -q`.

## Documentation Impact
- ADR-018 Constraints and the ADR index summary only. ADR-008 INV-19 already prohibits schema-qualified cross-store access, so its text does not change.

## Assumptions
- Compatible overlaps: ADR-018 with the ADR-008 store-count Plan (that Plan edits the "seventh SQLite store" sentence, this Plan edits the Constraints sentence); the ADR index with the approvals Plan and the store-count Plan (different rows and lines); `tools/check_db_separation.py` with the store-count Plan (docstring versus regex).
- Alias names `mcp_dedup` and `audit` are the schema aliases used for the two stores (consistent with the existing `mdq` alias pattern).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The agent-reported items listed under Out-of-Scope. | Not verified; reported by review agents only. | A separate verification pass; file a new issue for each confirmed item. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_db_separation.py` | Modify | Low | 11 | High | none |
| `tests/tools/test_check_db_separation.py` | Modify | Low | 4 | High | none |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_01_index.md` | Modify | Medium | 34 | High | none |

## Design
- Decision: extend the existing alternation (one regex, one finding type). Rejected: a table-driven alias list derived from the Recovery Policy Matrix (a larger change for two aliases).
- Consumer scan (`_QUALIFIED_RE` is module-private): the single use is the schema-qualified finding in the same file; not affected: other tools and tests.
- Predictable fallout: `tools/check_db_separation.py` stays under the 32768 B module gate; no tool added; no generated block; no pinned count.
- Persisted schema: not affected. Operational dependency inspection: not applicable (a static checker, no MCP server or DB process is touched; `fuser` check not run).
- Import graph: the change adds no import; `uv run lint-imports` reports 10 contracts kept at plan time.

## Implementation steps
1. **Phase 1: Checker**
   - [ ] Extend the alias alternation (`REQ-001`; `tools/check_db_separation.py`).
   - [ ] Add the positive and negative tests (`REQ-001`; `tests/tools/test_check_db_separation.py`).
2. **Phase 2: Documents**
   - [ ] Reword the Constraints sentence (`REQ-002`; `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`).
   - [ ] Add ADR-008 INV-21 to the Partial summary line (`REQ-003`; `docs/10_adr/adr_01_index.md`).
3. **Phase 3: Verification**
   - [ ] Run `uv run pytest tests/tools/test_check_db_separation.py -q`, `uv run python tools/check_db_separation.py`, and `uv run python tools/run_validation_gates.py`; no deploy step (`tools/` and `docs/` are not deployed).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/check_db_separation.py` | Unit | `uv run pytest tests/tools/test_check_db_separation.py -q` | passes with the new tests | Not run on host: the new tests do not exist at plan time; hand off to code-implementation |
| Repository scan | Static check | `uv run python tools/check_db_separation.py` | no violations | Not run on host: no change exists at plan time; hand off to code-implementation |
| Existing use of the new aliases | Search | `rg -n -i "\b(FROM|JOIN)\s+(mcp_dedup|audit)\.\w+" scripts tools` | no match | Run at plan time: no match |
| ADR and docs | Gates | `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the alias `audit.` flags a legitimate string such as a log field → **Mitigation**: the pattern requires `FROM|JOIN` before the alias, only SQL-like string constants are scanned, and docstrings are ignored; the plan-time search found no hit.
- **Risk**: the new summary entry mislabels the status → **Mitigation**: copied from the row's own status (Partial).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Checker regex and tests | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | ADR-018 sentence and index summary entry | Completed | 2026-12-24 | 2026-12-24 |  |
| 3 | Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-103417_01_tools_check_db_separation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-103417_03_docs_10_adr_adr_02_01_018_platform-audit-writer-process-boundary.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-103417_04_docs_10_adr_adr_01_index.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-095257_adrrev009_adr-matrix-consistency.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-101116
- **Evidence revision**: 89741823f58c0e5b20ce0c93aadfa747bdd0e957
- **Related target files**: `tools/check_db_separation.py`, `tests/tools/test_check_db_separation.py`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/10_adr/adr_01_index.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (regex), Background | `tools/check_db_separation.py` | 1 | AC-1 | `tests/tools/test_check_db_separation.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (regex), Background | `tests/tools/test_check_db_separation.py` | 1 | AC-1 | `tests/tools/test_check_db_separation.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (ADR-018) | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 2 | AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (summary entry), verification result | `docs/10_adr/adr_01_index.md` | 2 | AC-3 | N/A: documentation only | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-103417 -->
