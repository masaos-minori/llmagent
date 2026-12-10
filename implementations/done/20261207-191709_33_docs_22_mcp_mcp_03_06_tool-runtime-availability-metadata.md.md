## Goal
Add the prerequisite disabled reasons to the `disabled_reason` table and restate that a disabled tool is not LLM-visible by default, so the document covers the states the readiness derivation reports, not configuration alone (REQ-008, REQ-012, AC-7, AC-10).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the one that owns runtime availability metadata. Documentation-only; no generated block in this file (`grep -c AUTO-GENERATED` = 0).

## Assumptions
- The `disabled_reason` table is `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`; the shell row at `:45` states `"command_allowlist is empty"` and no prerequisite state appears in the table. The plan's cited range 40-49 covers the table; the shell row is line 45 at the current revision.
- The sentence at `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md:52` states that availability is derived from configuration only. After plan rows 2 and 12 a prerequisite state also produces a disabled reason, so that sentence must be amended; otherwise the table and the sentence disagree.
- The default rule is stated twice, at `:74` (`include_disabled=false` omits disabled tools) and `:114` (opt-in). Both stay as they are; this row restates the rule in the disabled-reason section so the prerequisite states are read under the same default.
- `disabled_reason` is a string and no machine-readable enum exists (`docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`), so the prerequisite reasons are stated as the code names plan row 1 declares, read through the derivation, not as a new enum.
- The gate that decides visibility is `scripts/agent/services/mcp_tool_discovery.py` (plan row 12); this row documents the reason a gate decision carries, not the gate algorithm.
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- This row adds no Needs-Confirmation marker, so `tools/check_needs_confirmation_inventory.py` is not triggered by it; the markers for the unconfirmed deployment settings are plan row 32's.
- Shape decision recorded 2026-12-10: the table gains one row per code plan row 1 declares, with the prerequisite state each code names. The Procedure's nine names map to the codes as: contract version, option support, version policy to `sandbox_contract`; capability support and `audit_writer_readiness` share `capability_unavailable`; the remaining names map one to one; `readiness_scope_mismatch` names `dedup_readiness` and is included as a row. `executable_resolution` has no state code of its own in plan row 1, so this row states its reason as the rule code the resolution rule decided and points at the vocabulary document for the enumeration rather than copying the rule codes into the table. The row is implemented as nine code rows plus one sentence for `executable_resolution`.
- Verified against the implementation: `scripts/mcp_servers/shell/shell_server.py` (`_shell_tool_availability()`) reports the derivation code as the `disabled_reason` string for a prerequisite state; the published wording table is read first only for a rule the derivation does not read, so `"command_allowlist is empty"` stays a configuration reason (decision recorded 2026-12-09, pinned by `tests/mcp_servers/shell/test_shell_server_endpoints.py`). A prerequisite code is therefore filterable through `disabled_code` exactly as section 3 states.
- Finding recorded 2026-12-10 (pre-existing, out of this row's scope): `tools/detect_stale_references.py` reports `source_missing` for the `/v1/tools` reference in this document at the revision before this row's change as well.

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
2. Amend the sentence at `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` so availability is stated as derived from configuration and from the readiness derivation, and keep `status` as a separate concept (plan row 2).
3. Restate the default rule for a prerequisite state: a tool excluded by the derivation is not returned by `/v1/tools` unless `include_disabled=true` is passed, and `disabled_code` is meaningful only together with `include_disabled=true` (`docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`).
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Depends on plan rows 1 and 2 landing; the codes the table names do not exist before them. Nine code rows added to the disabled_reason table, one per code plan row 1 declares with the state it names, plus one sentence for executable_resolution stating its reason as the rule code through the vocabulary document, per the recorded shape decision. The scope sentence was amended so availability is derived from configuration and from the readiness derivation. The default rule was restated for prerequisite states in the include_disabled section. The shell configuration row is unchanged. Pointers to the vocabulary document and the checklist, no restatement. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Documentation-only row, no test. Documentation-only row, no test. Agreement with the derivation is pinned by tests/agent/services/test_mcp_tool_discovery_posture_gate.py, which passes. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit; awaiting the end-of-batch full suite and diff-cover. Row checkers pass: check_docs_quality, check_docs_structure on the target file, check_docs_content_policy, check_docs_consistency --domain mcp, check_needs_confirmation_inventory, generate_reference_table --check, check_docs_japanese, check_workitem_structure, and detect_stale_references for this document; the pre-existing source_missing finding for /v1/tools is recorded as out of scope. End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | This row is the documentation change. This row is the documentation change; the table agrees with the codes plan row 1 declares and the derivation plan row 2 produces as implemented, and the shell handler reports the derivation code as the disabled_reason string. |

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
