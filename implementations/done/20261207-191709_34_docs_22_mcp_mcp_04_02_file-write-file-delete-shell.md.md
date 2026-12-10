## Goal
Point the shell sandbox statement at the contract module and the integration tests as its executing evidence, without copying deployed paths or versions (REQ-004, REQ-012, AC-1, AC-10, AC-11).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document. The enforcement statement here is prose with no evidence pointer, so this row adds the pointer only. Documentation-only; no generated block in this file (`grep -c AUTO-GENERATED` = 0).

## Assumptions
- The enforcement paragraph is `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, which names `validate_shell_security()` in `scripts/mcp_servers/shell/shell_service_static_helpers.py` and states that a failed posture makes shell-mcp refuse to bind. The plan's citation is accurate at the current revision.
- Six Plans target this file; this Plan adds only the evidence pointer, per the plan Post-freeze overlap judgment. The audit statements at lines 92, 101, and 108 belong to the frozen shellmcp003 Plan and are not touched here (its procedure document is `implementations/20261207-174147_10_docs_22_mcp_mcp_04_02_file-write-file-delete-shell.md.md`).
- The pointer names the contract module plan row 4 creates (`scripts/mcp_servers/shell/shell_sandbox_contract.py`) and the integration tests plan row 16 creates (`tests/integration/test_shell_firejail_isolation.py`); both are new, so the pointer cannot be written before those rows land.
- The path statement at `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` reports `dependencies.shell` for `sh` in `/health`. This row does not change it, because the plan's scope for this row is the evidence pointer; whether that statement must be removed with the readiness input AC-4 removes is a scope question for the owner. Needs-Confirmation.
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- No deployed path, service unit, or host version value is written into the document (AC-10), so the pointer names modules and tests, not values.
- Decision recorded 2026-12-10 (recommended option applied, blocker resolved): the `/health` bullet is aligned with the implementation. `scripts/mcp_servers/shell/shell_server.py` (`health()`) writes no `dependencies` entry and reports `sh` nowhere, so the bullet's `dependencies.shell` claim was already false when the scope question was raised, and leaving it would make this document disagree with the statement plan row 30 wrote in the readiness document, which this row's Compatibility section forbids. The recommended option is the minimal alignment: the bullet states that readiness is the single derivation's result for the prerequisite names, reported through the shared health contract, and keeps the `details.sandbox_backend` part unchanged.
- Shape decision recorded 2026-12-10: the pointer is one sentence placed after the Enforcement block, not inside it, because Procedure step 3 keeps that paragraph unchanged. It names the contract module, the integration test file, and the skip-with-stated-reason behavior (AC-9), and points at the policy document without restating it.
- Finding recorded 2026-12-10 (pre-existing, out of this row's scope): `tools/detect_stale_references.py` reports `source_missing` for the `/health` reference in this document at the revision before this row's change as well. `tests/integration/test_shell_firejail_isolation.py` exists and all its cases pass or skip with a stated reason, so AC-9 holds.

## Design decisions
- Add a pointer rather than restating the contract, so the document keeps one statement of the policy (plan row 29) and one statement of the enforcement (this paragraph), and the evidence lives in the code and tests.
- Keep the enforcement prose unchanged, because shellmcp001 owns the backend acceptance and the startup refusal statement this paragraph records.

## Alternatives considered
- Copy the contract constants into this document: rejected, because the plan forbids copying deployed paths or versions (AC-10) and a copied list is a second definition that can drift from the module.
- Point at the unit test file only: rejected, because AC-11 requires executing evidence, and the isolation claims are evidenced by the integration tests, not by the unit assertions.

## Implementation
### Target file
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
### Procedure
1. Add an evidence pointer in the sandbox section that names `scripts/mcp_servers/shell/shell_sandbox_contract.py` (plan row 4) as the module that declares the contract.
2. Add the integration tests as the executing evidence: `tests/integration/test_shell_firejail_isolation.py` (plan row 16), and state that the tests skip with a stated reason on a host that cannot run the contract, which is what keeps the evidence honest (AC-9).
3. Keep the enforcement paragraph at `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:98` unchanged, including the startup-refusal statement.
4. Do not copy a path, a version value, or a service unit name into the pointer (AC-10).
5. Do not change the audit statements owned by the frozen shellmcp003 Plan.

### Method
Source Markdown edits in an existing document; no generated block, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file.

### Details
- Retired behaviors are named without backticked paths so `tools/detect_stale_references.py` does not read them as live references.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The pointer must name files that exist after plan rows 4 and 16 land; otherwise `tools/detect_stale_references.py` reports a reference to a file that does not exist.
- `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` (plan row 29) owns the contract statement, so this document points at the module and at that document rather than restating the policy.
- The `/health` statement at `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` must not disagree with the readiness statement plan row 30 writes in `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`.
- The audit statements this row leaves alone are another Plan's responsibility, so the file is edited by two procedures in row order.

## Security considerations
- The pointer is the control that keeps the documented fail-closed claims verifiable: a policy statement with no executing evidence is what AC-11 removes (AC-1).
- No deployed path or version value travels through the document (AC-10).

## Rollback considerations
N/A: revert the commit; the pointer and the modules it names (plan rows 4 and 16) must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_japanese.py`.
- `git add -N` for this document, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The sandbox section points at the contract module and the integration tests as its executing evidence, with no deployed path or version value (REQ-004, REQ-012, AC-1, AC-10, AC-11).

## Out of Scope
- The contract statement (plan row 29) and the readiness statement (plan row 30).
- The audit statements owned by the frozen shellmcp003 Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Depends on plan rows 4 and 16 landing; the pointer cannot name files that do not exist yet. Added the evidence pointer sentence after the Enforcement block: the contract module, the integration test file as executing evidence, and the skip-with-stated-reason behavior, plus a pointer to the policy document without restating it (per the recorded shape decision). The Enforcement paragraph itself is unchanged. The /health bullet is aligned with the implementation per the recorded decision: no dependencies entry and sh is not a readiness input reported anywhere; details.sandbox_backend kept. No deployed path, service unit, or host version value is written. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Documentation-only row, no test. Documentation-only row, no test. AC-9 holds: tests/integration/test_shell_firejail_isolation.py reports 4 passed and 6 skipped with a stated reason on this host, so the evidence reports only what was observed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit; awaiting the end-of-batch full suite and diff-cover. Row checkers pass: check_docs_quality, check_docs_structure on the target file, check_docs_content_policy, check_docs_consistency --domain mcp, check_needs_confirmation_inventory, generate_reference_table --check, check_docs_japanese, check_workitem_structure, and detect_stale_references for this document; the pre-existing source_missing finding for /health is recorded as out of scope. End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | This row is the documentation change. This row is the documentation change; the statement agrees with the health-consumer documentation plan row 30 wrote, the pointer names the modules and tests that execute the contract, and the alignment decision resolved the scope question. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Scope question: the `/health` statement at `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` reports `dependencies.shell` for `sh`, while AC-4 removes `sh` as a readiness input in plan row 30's document; this row's stated scope is the evidence pointer only. Needs owner confirmation whether the statement here changes too. Needs-Confirmation. | Yes | 2026-12-10 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-004, REQ-012
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
