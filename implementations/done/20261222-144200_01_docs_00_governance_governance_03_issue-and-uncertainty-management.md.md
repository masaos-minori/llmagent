## Goal
- Remove the resolved AGENT-001 entry and narrow SHARED-003 and SHARED-004 to the unverified INV-21 memory-model scope in the Known Issue ledger (`REQ-001`: remove AGENT-001; `REQ-002`: narrow SHARED-003; `REQ-003`: narrow SHARED-004; `REQ-006`: NC-013, NC-014, AAL-044 unchanged).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `#### AGENT-001`, `#### SHARED-003`, and `#### SHARED-004` entries of `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.
- Out of scope: see the Out of Scope section.

## Assumptions
- `UNK-01` (Plan): the read-only presence check under `/opt/llm/` is accepted as the deployment evidence for AGENT-001. Recommendation adopted: remove the entry (Step 3a re-check: `/opt/llm/scripts/agent/startup_validation.py` defines and runs `_check_embedding_dimensions`; `/opt/llm/config/agent.toml` has `memory_embed_dim = 1024`). If the owner declines, narrow AGENT-001 to deployment verification instead of removing it.
- `UNK-02` (Plan): the INV-21 memory-model scope stays open; SHARED-003 and SHARED-004 keep `Status: open`.
- Overlap judgment (Step 2): the overview001 Plan does not edit this file; the overview002 ADR-008 procedure (seq 03) runs after the overview001 ADR-008 procedure. No conflict.
- Step 3a correction recorded in the Plan: the SHARED-003 `Observed Implementation` field also carries the stale `scripts/db/helper.py:137` claim and is rewritten here.
- Line facts at generation time: AGENT-001 `:94` to `:113` (20 lines), SHARED-003 `:154`, its Recommended Action `:171`, SHARED-004 `:174`. Every SHARED-003 and SHARED-004 edit below replaces text inside one physical line, so no line is added or removed there.

## Design decisions
- Delete the AGENT-001 block (heading line through the blank line before `#### MCP-003`); every resolution condition is evidenced in the Plan Design table.
- Keep the sentence about `tests/tools/test_legacy_memory_surface_inventory.py` inside the SHARED-003 `Recommended Action` line unchanged: the pinned `_PROTECTED_DOCS_LINES` entry reads that line as historical record, and after the AGENT-001 deletion the line is `:151`.

## Alternatives considered
- Narrow AGENT-001 to deployment verification: rejected because the deployed tree already holds the check and the key; kept as the fallback if the owner declines (`UNK-01`).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
1. Re-read the file. Delete from `#### AGENT-001` up to, not including, `#### MCP-003` (20 lines). Do not touch the ordering-convention sentence at `:92`.
2. SHARED-003, one Edit per field, all inside single lines:
   - `Title`: `The retired memory layers are removed; the `session` `vec0` enablement condition is not implemented` becomes `The retired memory layers are removed; the memory-model scope of INV-21 is not verified`.
   - `Summary`: replace `What this item keeps open is the Episodic Vector enablement condition for `session.sqlite` (Decision Details 9 and 24) and the memory-model scope of INV-21 recorded under `SHARED-004`.` with `The `session` `vec0` enablement switch (Decision Details 9 and 24) is implemented by `DbConfig.session_vector_enabled`. What this item keeps open is the memory-model scope of INV-21 recorded under `SHARED-004`.`
   - `Observed Implementation`: replace the last sentence, from `Only the enablement condition is unimplemented:` to `(ADR-008 Decision Details 9 and 24).`, with `The `session` `vec0` enablement switch is implemented: `DbConfig.session_vector_enabled` (`scripts/db/config.py`) selects the vector-mode schema in `scripts/db/schema_sql.py`, and `SQLiteHelper` skips the default `sqlite-vec` load for `session` when it is false (`scripts/db/helper.py`); `tests/db/test_session_vector_mode.py` pins the enabled and disabled modes.`
   - `Impact`: replace `and `session.sqlite` carries `sqlite-vec` even when the optional Episodic Vector feature is off, so the store's behavior does not match Decision Detail 24's enablement condition.` with `and the memory-model scope of INV-21 (Episodic Memory tables only in `session.sqlite`, recovery only from a verified SQLite backup) has no verifying test or record.`
   - `Recommended Action`: replace the opening `Implement the `session` `vec0` enablement switch Decision Details 9 and 24 require.` with `Verify the memory-model scope of INV-21 (Episodic Memory tables only in `session.sqlite`, recovery only from a verified SQLite backup).`; replace the closing `this entry is removed once the enablement switch and that scope are verified.` with `this entry is removed once that scope is verified.` Leave the text between them unchanged.
   - `Resolution Target`: `the `session` `vec0` enablement condition is implemented and INV-20 to INV-22 are verified` becomes `INV-20 to INV-22 are verified`.
3. SHARED-004: in `Recommended Action`, replace `Verify the memory-model scope of INV-21 under SHARED-003;` with `Verify the memory-model scope of INV-21, which `SHARED-003` also tracks;`. Leave Title, Summary, and Resolution Target unchanged.

### Method
- Use `Edit` with the quoted old text, which is unique inside its entry (include the field label to disambiguate). Verify with `git diff` that only the intended lines changed.
- After the edit, confirm the line of the SHARED-003 `Recommended Action` with `grep -n "^- \*\*Recommended Action:\*\* Verify the memory-model scope" <file>` (expect `:151`) and hand that number to the companion procedure for `tests/tools/test_check_docs_consistency_checks.py` (seq 02).

### Details
- Do not edit NC-013, NC-014, AAL-044, or any other entry; `git diff` MUST show them byte-identical (`REQ-006`).
- Do not edit ADR-008 Known Deviation bullets or the operations document (already correct).

## Compatibility considerations
- `tools/check_issue_inventory_conformance.py`, `tools/check_known_deviation_sync.py`, and the Needs Confirmation checks read this file; run them after the edit. The Known Deviation bullet of ADR-008 for SHARED-003 already says the entry stays until INV-20 to INV-22 are verified, which matches the narrowed entry.
- One test pins a line of this file (seq 02): the pin moves from 171 to 151.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit (together with the seq 02 pin change).

## Validation plan
- `uv run pytest tests/agent/test_startup_memory_failures.py tests/db/test_session_vector_mode.py tests/tools/test_removed_memory_surface_scan.py -q` (evidence).
- `uv run python tools/check_issue_inventory_conformance.py` and `uv run python tools/check_known_deviation_sync.py`: no new finding.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `AGENT-001` no longer appears in the ledger (`REQ-001`).
- SHARED-003 and SHARED-004 name only the INV-21 memory-model scope as open and cite the enablement switch as implemented (`REQ-002`, `REQ-003`).
- NC-013, NC-014, and AAL-044 are byte-identical in `git diff`; the checks report no new finding (`REQ-006`).

## Out of Scope
- Verifying INV-21 itself; NC-013, NC-014, AAL-044; the ADR-008 Known Deviation bullets; the operations document; any production code or `/opt/llm/` deployment.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the AGENT-001 entry | Completed | 20261222-151825 | 20261222-151825 | Caveat: `UNK-01` resolved by recommendation; see Assumptions Files: docs/00_governance/governance_03_issue-and-uncertainty-management.md |
| 2 | Narrow SHARED-003 (six fields) and SHARED-004 (Recommended Action) | Completed | 20261222-151825 | 20261222-151825 |  |
| 3 | Run the evidence tests, the conformance and sync checks, and the validation gates | Completed | 20261222-151825 | 20261222-151825 | evidence tests 23 pass; gates pass; check_known_deviation_sync pass; check_issue_inventory_conformance: 3 pre-existing AAL-021/022/023 errors identical at HEAD, unrelated; documentation-only for this file |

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
- **Requirement ID**: `REQ-001` (remove AGENT-001), `REQ-002` (narrow SHARED-003), `REQ-003` (narrow SHARED-004), `REQ-006` (untouched entries and checks)
- **Source issue**: issues/20261222-113437_overview002_stale-memory-known-issues.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-125548_overview002_stale-memory-known-issues.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-144200
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
