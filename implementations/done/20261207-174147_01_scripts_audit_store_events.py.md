## Goal
Make the audit-persistence failure a member of the closed `error_code` registry, so the shell's audit-failure code is a registry name rather than a local spelling (REQ-009).

## Scope
**Release unit**: N/A: not part of a release unit

One added member of an existing frozen union. No schema, no migration, no new vocabulary module.

## Assumptions
- `ERROR_CODES` is the closed union at `scripts/shared/error_codes.py:40-90`. The contract module carries it as the derived reference at `scripts/audit_store/events.py:64-67` and states no code itself, which `tests/shared/test_error_codes.py:41` asserts (`audit_events.ERROR_CODES is error_codes.ERROR_CODES`), so the member is added in `shared` and not restated in the contract module. `validate_event()` refuses a code outside the union at `scripts/audit_store/events.py:242`. Recorded at revision `f2606be795e4` as a literal union in the contract module; the union moved to `shared` through plan shellmcp002 row 35 (re-verified against HEAD on 2026-12-09).
- `error_code` is a contract vocabulary, not a persisted CHECK constraint (`scripts/audit_store/ddl.py`), so adding a member needs no schema work (plan Assumptions).
- The shell module must not define a local code set (REQ-009), so the shell document keeps its own subset only for the codes it can report and reads the registry for membership. Extending that subset with the member is Plan row 13 and runs as its own procedure (`implementations/20261209-101901_13_scripts_mcp_servers_shell_shell_error_codes.py.md`); this document adds the member to the union only.
- The stage sets `PRE_SPAWN_REFUSAL_CODES` (`scripts/shared/error_codes.py:92-106`) and `POST_SPAWN_FAILURE_CODES` (`:108-117`) are not extended: `derive_audit_outcome()` reads a code that names no stage through its `failed` argument (`scripts/shared/error_codes.py:160-176`), which is the value the call boundary passes for a refusal, and a stage-set member would change `tests/shared/test_error_codes.py:59-62`.
- The plan's other Shell plans in this batch already add members to the same union: `plans/done/20261207-072139_shellmcp002_shell-typed-outcome-contract.md` row 2 adds the execution codes. Both rows are additive on the same frozen union, which is why the Step 8b overlap judgment recorded them as compatible.

## Design decisions
- The registry keeps one member per distinct condition. The owner decision of 2026-12-09 (resolving this document's Blocker Log) states which question each name answers: `audit_unavailable` (new) answers whether the Writer could be reached at append time, and `audit_persist_failed` answers whether the call's work landed while its record did not, which is the code the outcome mapping carries to `applied_audit_failed` (`scripts/mcp_servers/shell/shell_outcome_mapping.py:69`). Both names stay members of the same union.
- The member is added to the existing union in place, keeping the comment style that records which consumer registered each name. The union is grouped by registering plan, not sorted alphabetically, so the shell block keeps its grouping and the new name goes next to the shell block's other audit code.

## Alternatives considered
- Let the shell module define `audit_unavailable` (new) locally: rejected, because REQ-009 states no shell module defines a code set and `validate_event()` would refuse the value at append.
- Reuse `unexpected_error` for a refused append: rejected, because AC-8 requires the caller to see the audit failure as its own code, and AC-9 requires the name to be a registry member.

## Implementation
### Target file
`scripts/shared/error_codes.py` (Plan row 1, corrected against HEAD on 2026-12-09: the union is the vocabulary source, and the contract module reads it as the derived reference)

### Procedure
1. Add `audit_unavailable` (new) to `ERROR_CODES` (`scripts/shared/error_codes.py:40-90`) inside the shell block, next to `audit_persist_failed`, keeping the existing grouping and the comment shape that names the consumer that registered the value (REQ-009). Do not restate the value in `scripts/audit_store/events.py`.
2. Do not add a persisted constraint or a CHECK clause: the contract module is the validator, and the store keeps `error_code` as a text column (plan Assumptions).
3. Keep the comment that names the consumer: the shell call boundary is the emitter for this member, so the comment states that the shell document's subset reads it.
4. Do not add the member to either stage set (Assumptions): the boundary passes `failed=True` to `derive_audit_outcome()`, which is the value the plan states for a refusal.

### Method
One additive member of an existing frozenset; no signature, no call-site, and no storage change.

### Details
- `validate_event()` needs no change: it checks membership in the live set, so the new member is accepted as soon as it is in the union.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
- `tests/audit_store/test_events.py` (Plan row 8)
  - Procedure: `test_error_codes_accept_every_enumerated_value` (`tests/audit_store/test_events.py:49-51`) iterates the live set, so the new member is covered by the existing test; add one explicit assertion that `audit_unavailable` (new) is a member of `ERROR_CODES` and that `validate_event()` accepts it, because a dynamic iteration alone cannot show the member was added on purpose (REQ-009, AC-9). The assertion reads the contract module's derived reference, so it also proves the value is not restated in the contract module.
  - Validation: `uv run pytest tests/audit_store/test_events.py -q`.

## Compatibility considerations
- The consumer scan found no test pinning the contents of the shared `ERROR_CODES` union other than the dynamic iteration test, which keeps passing with the added member, and the new explicit assertion is added in the companion. The shell subset's closed-set assertion (`tests/mcp_servers/shell/test_shell_error_codes.py:70-91`) pins the shell subset, and it is updated by procedure 13, which is why this document does not change it.
- `tests/mcp_servers/test_audit_redaction.py` must keep passing unchanged (REQ-012, Tests section), so the change stays additive.
- The two Shell plans that add members to the same union must not rename each other's values; the naming condition is recorded in the Blocker Log.

## Security considerations
- A registry code is what keeps raw exception text and secrets out of a persisted record and out of the response (AC-8, AC-9); the trust boundary statement is in `docs/91_security/security_01_architecture-and-trust-boundaries.md`.

## Rollback considerations
N/A: remove the added member; the shell call boundary and the companion assertion both read it, so the rollback is the whole unit.

## Validation plan
- `uv run ruff check scripts/shared/error_codes.py`, `uv run mypy --no-namespace-packages scripts/` (the CI invocation; the scoped run reports `scripts/shared/error_codes.py`).
- `uv run pytest tests/audit_store/test_events.py -q`.
- `uv run lint-imports` (10 kept contracts): the module gains no new import direction.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `audit_unavailable` (new) is a member of the closed union, `validate_event()` accepts it, and the explicit assertion names the requirement ID (REQ-009, AC-9).

## Out of Scope
- The shell subset member and the constant the handler reads (Plan row 13, procedure `implementations/20261209-101901_13_scripts_mcp_servers_shell_shell_error_codes.py.md`).
- The response contract that carries the code to the caller (plan row 3, REQ-008).
- The documentation statement of the vocabulary, which is plan row 12.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Union member added to the shell block in the vocabulary source. The shell subset member and the named constant are Plan row 13 and run as procedure 13. Plan row 1 file path corrected against HEAD on 2026-12-09 per the owner decision recorded in the plan Blocker Log. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Explicit membership assertion added in tests/audit_store/test_events.py. The shell closed-set assertion change is procedure 13 companion work. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | ruff, mypy, lint-imports, bandit and the validation gates pass. Targeted run 58 passed over tests/audit_store/test_events.py, tests/mcp_servers/shell/test_shell_error_codes.py and tests/shared/test_error_codes.py. The full-suite run for the batch was executed in this cycle - 18470 passed 4 skipped, 1 failed, and the failure is tests/mcp_servers/cicd/test_mcp_server_health_status.py TestRagPipelineServerHealth test_degraded_when_embed_url_not_configured, reproduced at HEAD without these changes and tracked by issues/20261208-172433_raghealth001_health-test-ambient-config.md; it is not registered in tools/known_test_failures_baseline.txt so it is not a baselined failure. Diff coverage 100 percent on the changed source lines. A second run at batch close is a deviation from the once-per-run-unit rule and is reported to the owner. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | N/A - no docs/00_index.md task-scope row for the shared vocabulary source module. The documentation of the code list is Plan row 12 and runs as its own procedure. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The same condition has two names across this batch: this Plan registers `audit_unavailable` (new) for a Writer that cannot be reached, while the typed outcome contract Plan registers audit_persist_failed for a refused persist. Both are additive members, and the plan Assumptions judge them compatible, but the documentation row that lists the codes must state which condition each name answers before the vocabulary is read as one. Needs owner confirmation. | Yes | 2026-12-09 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-009
- **Source issue**: `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-091718_shellmcp003_shell-audit-writer-events.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-174147
- **Related target files**: `scripts/shared/error_codes.py`, `tests/audit_store/test_events.py`
