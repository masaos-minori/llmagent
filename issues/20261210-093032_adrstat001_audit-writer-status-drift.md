# Correct the stale Audit Writer implementation status in ADR-001, ADR-012, and ADR-018

## Priority
Medium

## Summary
ADR-018 contradicts itself about whether the Audit Writer is implemented, and ADR-001 and ADR-012 still describe it as not implemented, while the Writer process, its IPC surface, the client call sites, the query interface, and the launch from Agent startup exist in the repository. Correct the implementation-status statements so every ADR agrees with the code, without touching decisions, invariants, approval records, or pending amendments.

## Background
- `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` states in its context that the Writer process, its IPC surface, and the client call sites "are implemented in `scripts/audit_store/`" and are current behavior, including the launch by Agent startup (approved 2026-12-09); the same sentence ends with "the audit query interface is not implemented" (line 50). Its `## Implementation References` section says the Writer process, the IPC surface, and the client call sites "are not implemented" and that "the later implementation issues own" them (lines 373-376) (Explicit in docs; the two passages contradict each other).
- The code exists: `scripts/audit_store/writer_main.py`, `writer_server.py`, `writer_config.py`, `socket_writer.py`, `client.py`, `ipc_protocol.py`, and `maintenance_query.py` (`run_query`) (Explicit in code). `deploy/start_agent.sh:210` carries an `audit-writer` block and `deploy/deploy.sh:171` deploys `config/audit_writer.toml` (Explicit in code).
- `docs/41_db/db_10_audit_store.md:27` states that the read path of the audit query interface is current behavior, and `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (NC-011) calls the read path existing (Explicit in docs).
- Related ADRs carry the old status: `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` lines 225 and 273 and `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` line 213 call ADR-018 "`Accepted`, not implemented", and line 225 of ADR-001 calls it "a future Audit Writer boundary" (Explicit in docs).
- History: the Writer was implemented by `b6761166f` (2026-12-07), the query, export, backup, and restore surface by `e31ce577a` (2026-12-08), and the Agent startup launch by `2b3db809b` (2026-12-09); ADR-018 was last edited by the last of these (git history).
- Remaining true statement kept: ADR-018 Decision 10 says the registry row that records the Writer's component-mandatoriness classification is later work. `registry/component_mandatoriness.yaml` has no audit entry today, so that sentence is still accurate and is not part of this issue (Operationally observed).
- Checked and excluded: ADR Index INV-20/21/22 verification cells are covered by the memc006 Plan (REQ-004, now archived; the procedure is `implementations/20261210-085517_06_docs_10_adr_adr_01_index.md.md`); `session_vector_enabled` propagation was delivered by `c1c915979` with `tests/db/test_session_vector_mode.py`, and ADR-008's body already records INV-20 as Verified with tests; the ADR checkers (`check_adr_structure.py`, `check_adr_authority.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`) exit 0, so the two stale passages are not detected by any gate (Operationally observed).

## Problem
An implementer or reviewer who reads ADR-001 or ADR-012 concludes that audit evidence has no process boundary yet, and one who reads ADR-018's Implementation References concludes the Writer must still be built. Both are wrong, and the ADR checkers do not detect the mismatch.

## Reason for Change
The implementation landed on 2026-12-07 to 2026-12-09 and the ADR text was only partly updated. Leaving the contradiction can lead an AI implementer to rebuild or bypass the Writer. Nothing fails today, so timing is moderate; the mismatch only misleads understanding, which is Medium by the priority criteria.

## Implementation Intent
Make the implementation-status text of the three ADRs state the current behavior: the Writer process, IPC surface, clients, query interface, and Agent startup launch are implemented, and only the component-mandatoriness registry row remains later work. Express status through a reference to `scripts/audit_store/` and `docs/41_db/db_10_audit_store.md` rather than a file inventory. Do not alter any Decision, Invariant, Approval, Known Deviation, or pending `Current Decision Approval` text.

## Target Files or Areas
- `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`
- `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`
- `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`

## Required Changes
- Remove the trailing "the audit query interface is not implemented" from the ADR-018 context and align it with `db_10_audit_store.md`.
- Rewrite the ADR-018 `## Implementation References` paragraph to the current state and keep the registry-row statement of Decision 10 consistent with it.
- Update the status mentions in ADR-001 (lines 225 and 273) and ADR-012 (line 213) from "not implemented" and "future" to the current state, keeping the sentence that INV-11's content rule stays as stated.
- Re-trace `scripts/audit_store/`, the deploy scripts, and the `db_10` text once before editing, because the statements above are line-anchored.
- Search the rest of `docs/` once for the phrases "not implemented" near "Audit Writer" or "ADR-018" and list each hit as fixed or intentionally kept.

## Constraints
- `tools/check_adr_preservation.py` must report no ERROR: front matter, H2 sequence, invariants, Known Deviations, `## Approval`, related-ADR items, and test citations stay unchanged.
- Pending `Current Decision Approval (pending)` items are not settled, approved, or reworded.
- `docs/` text is English and follows `skills/DESIGN.md` Docs content policy (no code or config inventories, no change history).
- No file under `scripts/`, `config/`, or `deploy/` changes.

## Acceptance Criteria
- ADR-018 no longer contains a statement that the Writer process, IPC surface, client call sites, or query interface is not implemented, and its context and Implementation References agree.
- ADR-001 and ADR-012 describe ADR-018 as implemented, with no "future boundary" wording.
- `uv run python tools/check_adr_preservation.py` reports no ERROR for the changed files; `check_adr_structure.py`, `check_adr_authority.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`, `check_docs_content_policy.py --strict`, and `generate_adr_authority.py --check` exit 0.
- `uv run python tools/run_validation_gates.py` passes for the changed files.

## Testing Expectations
- Documentation consistency checks only (no behavior change): the ADR checkers and `check_adr_preservation.py` against `HEAD`, recorded with commands and exit codes.
- Manual read of the three changed passages against `scripts/audit_store/` and `db_10_audit_store.md`.

## Documentation Impact
The three ADRs are the only documents changed. They state current implementation status and the remaining registry-row work only; the status of INV-20/21/22 in the ADR Index is handled by the memc006 Plan.

## Out of Scope
- ADR Index verification cells (memc006) and any regeneration of `AUTO-GENERATED` blocks.
- Approving or changing NC-011, NC-012, AAL-021 to AAL-023, AAL-044, or NC-015.
- Adding the component-mandatoriness registry row for the Writer.
- Behavior of the Writer, tests, or `session_vector_enabled`.
- The stale "not implemented yet (SHARED-009)" sentence in `docs/91_security/security_01_architecture-and-trust-boundaries.md` and the ADR-008 Known Deviations bullets that cite SHARED-009 (`issues/20261210-095717_adrdev001_adr008-known-deviation-drift.md`); keep the wording of the Writer status identical in both.
- Other ADR cleanup (mechanical inventories, history narratives) and the retired `db.py` reference in ADR-006 (already tracked by `issues/20261209-110032_evbc005_docs-adr-reconcile-reference.md`).

## Dependencies
- Coordination only, no required order: `issues/20261207-121311_gitreview007_git-tests-docs-sync.md` also lists `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` as a target. Re-read that file before editing and keep the two edits to different passages.
- Re-verify the line numbers above against current source before editing if either ADR changes first.

## Unresolved Questions
- Whether ADR-012 line 213 and ADR-001 line 273 belong to a generated or guarded block (`Needs confirmation`; the passages look hand-written, the guards were not checked).
- Whether any other document outside `docs/10_adr/` still says the Writer is not implemented (`不明`; the required search covers `docs/` once).
- Whether the maintainer wants the registry-row work recorded as a Known Issue instead of a sentence in Decision 10 (`不明`; no decision was found).

## AI Implementation Instruction
Edit only the three ADR files and only the implementation-status passages named above. Do not change a Decision, Invariant, Approval, Known Deviation, or pending approval item, and do not describe unapproved decisions as approved. Verify each claim against `scripts/audit_store/` before writing it, and cite the module or `db_10_audit_store.md` instead of listing files. Run `uv run python tools/check_adr_preservation.py` and the ADR checkers, and report commands and exit codes. Stop and report if a fix requires changing protected ADR content.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-093032
- **Related target files**: `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`, `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`
