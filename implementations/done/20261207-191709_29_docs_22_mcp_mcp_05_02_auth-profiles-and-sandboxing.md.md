## Goal
State the Firejail argument contract as a policy the code owns: the required isolation elements, the version policy, the read-only root with the CWD-scoped write rule, the isolated host paths, and the startup-validated option set (REQ-001, REQ-002, REQ-012, AC-1, AC-3, AC-10).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the one that owns the shell sandbox policy. It states backend acceptance today and nothing about the contract, so the contract statement is an addition rather than a rewrite. Documentation-only; no generated block in this file (`grep -c AUTO-GENERATED` = 0).

## Assumptions
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- The existing sandbox section is prose; the `none` acceptance statement at `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` is the backend policy the frozen shellmcp001 Plan aligns, so it is not re-decided here (REQ-015).
- The contract is stated as what the code declares in `scripts/mcp_servers/shell/shell_sandbox_contract.py` (plan row 4); the document names the module, not a copy of its constants.
- The version policy is `UNK-01` Needs-Confirmation: no version value exists in the repository, so the document states that the policy is declared by the contract module and records the value as Needs-Confirmation, and the probe host's Firejail 0.9.76 is not written into the document (AC-10).
- The Linux capability settings are `UNK-02` Needs-Confirmation: no `setcap` or `CAP_*` setting exists in the repository, so the privilege requirement is stated as an operator precondition with the marker, not as a repository fact.
- The host-path isolation mechanism is `UNK-06` and depends on `UNK-04`: the document states that the isolated host paths must not be visible inside the sandbox and that the mechanism is Needs-Confirmation, and it does not state `--exclude`, `--bind`, or Landlock as the implemented mechanism.
- Shape decision recorded 2026-12-10: the added prose carries no requirement-code citation, because `tools/check_docs_quality.py` reports a `REQ-<nnn>` citation inside an active document as a traceability marker under the Current-Specification-Only Policy; the requirement mapping stays in this document's Traceability section and each marker carries its NC id instead. The statements name the contract module and the requirement by content, not by copied constant values.
- Finding recorded 2026-12-10: the NC ids this row assigns are NC-016 (version policy), NC-017 (capability settings), and NC-018 (host-path mechanism), because the highest existing Part 2 entry at the current revision is NC-015. Plan row 32's assumption that `NC-012` is the highest is stale, so its entries continue from NC-019.
- Finding recorded 2026-12-10 (pre-existing, out of this row's scope): `tools/detect_stale_references.py` reports `source_missing` for the `/v1/call_tool` reference in this document at the revision before this row's change as well, so the row's own references pass while that finding remains.

## Design decisions
- State the contract as a declaration the code owns and point at the module, so the document cannot drift from the constants it describes.
- Keep the backend-acceptance prose as it is, because the plan assigns only the contract, the version policy, the read-only root, the CWD-scoped write rule, the isolated paths, and the option set to this row.
- Write Needs-Confirmation markers in place rather than asserting a value, so a reader cannot take an unconfirmed deployment setting as a fact (AC-10).

## Alternatives considered
- State the option set as a configuration key list: rejected, because the contract is a code-owned declaration, and a configuration statement would imply an operator can change the required elements.
- Record the probe host's version as the current policy: rejected, because `UNK-01` is unconfirmed and AC-10 forbids copying a deployed version into the design documents.

## Implementation
### Target file
`docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`
### Procedure
1. Add the sandbox contract statement: the required isolation elements, the arguments that implement them for the authorized CWD, and that the contract is declared in `scripts/mcp_servers/shell/shell_sandbox_contract.py` (plan row 4) (REQ-001, AC-1).
2. Add the read-only root statement with the CWD-scoped write rule: the root is read-only and the authorized CWD stays readable and writable inside the sandbox (REQ-001, AC-1).
3. Add the isolated host paths statement, naming the requirement and the fact that the mechanism is Needs-Confirmation (`UNK-06`) (REQ-010).
4. Add the startup-validated option set: the required option and compile-time support set the installed backend is compared with at startup, and a backend that does not satisfy it refuses to bind as a posture failure (REQ-002, AC-3).
5. Add the version policy as Needs-Confirmation (`UNK-01`), with no version value (AC-10).
6. Add the operator privilege precondition for `--noroot` and identity switching as Needs-Confirmation (`UNK-02`), stating that no settings exist in the repository (AC-10).
7. Register each marker this row writes in the inventory at `docs/00_governance/governance_03_issue-and-uncertainty-management.md` under Part 2, with the next sequential NC id, so the inline marker has an inventory entry.

### Method
Source Markdown edits in an existing document; no generated block, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file. Adding a "Needs confirmation" marker makes `tools/check_needs_confirmation_inventory.py` part of this row's validation.

### Details
- Retired behaviors are named without backticked paths so `tools/detect_stale_references.py` does not read them as live references.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The document must match the contract module of the same plan (plan row 4); otherwise it states a contract the code does not declare.
- The evidence pointer for these statements lives in `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` (plan row 34), which points at the contract module and the integration tests.
- The reason-code enumeration stays in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (plan row 31); this document does not restate the vocabulary.

## Security considerations
- The documented contract is the fail-closed statement of what must be isolated; no statement may weaken it (REQ-010).
- No deployed path or version value is written into the document, so no operational detail travels through a design document (AC-10).

## Rollback considerations
N/A: revert the commit; the document and the contract module of the same plan must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_japanese.py`.
- `uv run python tools/check_needs_confirmation_inventory.py`, because this row adds markers.
- `git add -N` for this document, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The document states the contract, the version policy, the read-only root with the CWD-scoped write rule, the isolated host paths, and the validated option set, with Needs-Confirmation markers for the unconfirmed settings and no deployed path or version value (REQ-001, REQ-002, REQ-012, AC-1, AC-3, AC-10).

## Out of Scope
- The contract constants themselves (plan row 4) and the startup validation (plan row 5).
- The backend-acceptance policy owned by the frozen shellmcp001 Plan.
- The reason-code enumeration (plan row 31) and the evidence pointer (plan row 34).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Version policy and capability settings stay Needs-Confirmation until the owner confirms them. Documentation-only row. Added the Sandbox Argument Contract section: the required isolation elements, the read-only root with the CWD-scoped write rule, the isolated host paths, the startup-validated option set, the version policy, and the operator privilege precondition, with the three Needs-Confirmation markers and the Keywords entry. Prose carries no requirement-code citation and no copied constant value, per the recorded shape decision. Version policy and capability settings remain Needs-Confirmation (UNK-01, UNK-02, UNK-06). |
| 2 | Add or update tests per Validation plan | N/A | — | — | Documentation-only row, no test. Documentation-only row, no test. The markers are tracked by tools/check_needs_confirmation_inventory.py, which passes with NC-016, NC-017, NC-018 registered in Part 2 (the highest existing entry was NC-015). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit; awaiting the end-of-batch full suite and diff-cover. This row checkers pass: check_docs_quality, check_docs_structure on the target file, check_docs_content_policy, check_docs_consistency --domain mcp, check_needs_confirmation_inventory, generate_reference_table --check, check_docs_japanese, check_known_deviation_sync, check_workitem_structure, and detect_stale_references for this document. The pre-existing source_missing finding for /v1/call_tool in the target document is recorded as out of scope. End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | This row is the documentation change. This row is the documentation change: the contract statement in the sandbox policy document plus the three Part 2 inventory entries that register the markers it writes. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `UNK-01`, `UNK-02`, `UNK-06` Needs-Confirmation: the version policy value, the capability settings, and the host-path isolation mechanism are not in the repository, so this document can state only the requirement and the marker. Needs-Confirmation. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001, REQ-002, REQ-012
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`
