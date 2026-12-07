## Goal
Add the prerequisite disabled reasons to the `disabled_reason` table and restate that a disabled tool is not LLM-visible by default, so the document covers the states the readiness derivation reports, not configuration alone (REQ-008, REQ-012, AC-7, AC-10).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the one that owns runtime availability metadata. Documentation-only; no generated block in this file (`grep -c AUTO-GENERATED` = 0).

## Assumptions
- The `disabled_reason` table is `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md:40-50`; the shell row at `:45` states `"command_allowlist is empty"` and no prerequisite state appears in the table. The plan's cited range 40-49 covers the table; the shell row is line 45 at the current revision.
- The sentence at `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md:52` states that availability is derived from configuration only. After plan rows 2 and 12 a prerequisite state also produces a disabled reason, so that sentence must be amended; otherwise the table and the sentence disagree.
- The default rule is stated twice, at `:74` (`include_disabled=false` omits disabled tools) and `:114` (opt-in). Both stay as they are; this row restates the rule in the disabled-reason section so the prerequisite states are read under the same default.
- `disabled_reason` is a string and no machine-readable enum exists (`docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md:116`), so the prerequisite reasons are stated as the code names plan row 1 declares, read through the derivation, not as a new enum.
- The gate that decides visibility is `scripts/agent/services/mcp_tool_discovery.py` (plan row 12); this row documents the reason a gate decision carries, not the gate algorithm.
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- This row adds no Needs-Confirmation marker, so `tools/check_needs_confirmation_inventory.py` is not triggered by it; the markers for the unconfirmed deployment settings are plan row 32's.

## Design decisions
- Add the prerequisite reasons as table rows pointing at the codes plan row 1 declares, so the document does not become a second definition of the vocabulary (plan row 31 owns the enumeration).
- Amend the scope sentence at `:52` rather than adding a note beside it, because a note beside a contradicting sentence reads as change history and is what `check_docs_quality.py` reports.
- Restate the default LLM-visibility rule as the gate's behavior for a prerequisite state, so a reader cannot conclude that a prerequisite failure makes a tool visible through `include_disabled`.

## Alternatives considered
- Enumerate the codes in this document: rejected, because plan row 31 owns the vocabulary enumeration and two enumerations can disagree.
- Add a separate section for prerequisite disabled reasons: rejected, because the table is the document's own structure for disabled reasons, and a second list splits the same concept.

## Implementation
### Target file
`docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`
### Procedure
1. Add one table row per prerequisite disabled reason, naming the state and the code plan row 1 declares: contract version, option support, version policy, capability support, executable resolution, CWD policy, command-contract coverage, execution identity, and resource limits (REQ-008, AC-7).
2. Amend the sentence at `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md:52` so availability is stated as derived from configuration and from the readiness derivation, and keep `status` as a separate concept (plan row 2).
3. Restate the default rule for a prerequisite state: a tool excluded by the derivation is not returned by `/v1/tools` unless `include_disabled=true` is passed, and `disabled_code` is meaningful only together with `include_disabled=true` (`docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md:116`).
4. Point the code names at `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (plan row 31) for the enumeration, and at `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` (plan row 32) for the recovery action, without restating either.
5. Keep the shell row at `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md:45` unchanged, since `command_allowlist is empty` remains a configuration reason.

### Method
Source Markdown edits in an existing document; no generated block, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file.

### Details
- Retired behaviors are named without backticked paths so `tools/detect_stale_references.py` does not read them as live references.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The documented reasons must match the codes plan row 1 declares and the derivation plan row 2 produces; the agreement is asserted by `tests/agent/services/test_mcp_tool_discovery_posture_gate.py` (plan row 26).
- The default-visibility statement must match `scripts/mcp_servers/server.py:538-575`, which is read unchanged (plan Reference Files).
- `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (plan row 31) owns the enumeration and `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` (plan row 32) owns the recovery action, so this document points at both and restates neither.

## Security considerations
- The document states codes only, so no configured path, user name, or binary location appears in a disabled reason (AC-5, AC-10).
- The default exclusion stays fail-closed: a prerequisite that cannot be proven keeps the tool out of the response.

## Rollback considerations
N/A: revert the commit; the document and the derivation it describes (plan rows 2 and 12) must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_japanese.py`.
- `git add -N` for this document, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The `disabled_reason` table lists the prerequisite states this Plan reports, and the default LLM-visibility rule is stated for them (REQ-008, AC-7, AC-10).
- The table, the scope sentence, and the code names agree with the derivation and the vocabulary document.

## Out of Scope
- The vocabulary enumeration (plan row 31) and the recovery actions (plan row 32).
- The gate implementation (plan row 12) and the evidence pointer (plan row 34).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan rows 1 and 2 landing; the codes the table names do not exist before them. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Documentation-only row, no test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | This row is the documentation change. |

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
- **Requirement ID**: REQ-008, REQ-012
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`
