## Goal
Create the shared code-vocabulary module the audit registry derives from, together with the code stage sets and `derive_audit_outcome()`, the single derivation rule both audit writers call (REQ-009, REQ-010, REQ-011).

## Scope
**Release unit**: Outcome vocabulary and mapping
One new `shared` module: the closed code set, the stage sets the derivation reads, and the derivation function. It is the source `scripts/audit_store/events.py` derives `ERROR_CODES` from (procedure 02, Plan row 2). `tests/shared/test_error_codes.py` (Plan row 36) is this row's companion.

## Assumptions
- `shared` is the lowest layer, so it cannot import `audit_store` (`skills/DESIGN.md` Import layer contract; the layer comment at `.importlinter:21` records only `audit_store -> shared`), and contract `audit-store-is-leaf` (`.importlinter:72-81`) forbids `audit_store -> mcp_servers`. Therefore the vocabulary cannot live in a shell module either (Plan UNK-05, resolved 2026-12-08 as amendment row 35).
- The derivation pattern already exists: `WRITE_OUTCOME_VALUES` is derived from the `shared` `Literal` (`scripts/audit_store/events.py:32,58`). The same shape is used here, so `shared -> audit_store` never appears.
- The eleven shell codes REQ-009 adds (Plan row 2) land in this module, because the registry becomes a derived reference and no code list remains in `events.py`. Row 2's procedure keeps only the derived reference.
- `CONTROL_ERROR_CODES` (`scripts/shared/mcp_call_state_contract.py:34`) is closed to the control API and does not carry domain codes, so nothing changes there.
- The audit outcome names `ok`, `error`, and `rejected` are owned by `OUTCOMES` (`scripts/audit_store/events.py:54`), which `shared` cannot read. This module states them as the three values the rule can return, and the companion test pins that every returned value is a member of `OUTCOMES` — the guard against drift that the layer rule makes necessary.
- `denied` (`scripts/audit_store/events.py:73`) is a registry member and is not one of REQ-009's fifteen shell codes, but it is a refusal before execution, so it is a pre-spawn member for the rule. That changes the outcome the Agent-side writer reports for a denied call from `error` to `rejected`; the pin at `tests/agent/test_tool_audit.py:741` is updated by procedure 28 (Plan row 28).
- The rule reads the code first. `is_error` is consulted only when no code is reported, because no code can be derived for an unclassified failure (`scripts/agent/tool_audit.py:485`, `scripts/shared/http_transport.py:114`).

## Design decisions
- The vocabulary is a `frozenset` in `shared` and the registry imports it, rather than the registry being the source and `shared` reading it: the import direction is the constraint, and the derivation pattern is already the established shape.
- Codes are grouped by stage (pre-spawn refusal, post-spawn failure) in named sets, so the derivation rule reads the sets rather than a chain of conditionals over individual names.
- `derive_audit_outcome()` stays with the code-vocabulary owner, not with the shell mapping (Plan rows 4, 35), because the rule reads the stage sets and `agent` already reads `shared` (`scripts/agent/tool_loop_guard.py:26`), so no new import direction is created.
- The field name the exception carries is recorded as `EXCEPTION_CODE_FIELD = "code"` in this module, so the carrier name has one owner and the companion test asserts the domain exceptions expose it.
- No new type alias is created for a code: the existing `error_type` carrier in `scripts/shared/transport_dto.py:63` and `scripts/mcp_servers/models.py` stays a `str` validated against the set, so `shared` does not re-type the carrier.

## Alternatives considered
- Keep `ERROR_CODES` in `audit_store` and validate `error_type` there only: rejected, because the transport parser and the DTO in `shared` must validate the same vocabulary, and `shared` cannot read `audit_store` (Plan rows 13, 14).
- Put the derivation rule in `scripts/shared/write_outcome.py` (the earlier 2026-12-08 decision): rejected, because the rule reads the code stage sets, which belong to the code-vocabulary owner, and that placement makes `write_outcome` import `error_codes` (new) while row 1 runs before row 35 in `seq` order.
- Move `OUTCOMES` from `audit_store` to `shared` so the rule can read it: rejected as out of scope for this Plan; the membership pin in the companion test is the cheaper guard.

## Implementation
### Target file
`scripts/shared/error_codes.py` (new)
### Procedure
1. Create the module with the vocabulary-module docstring shape used by `scripts/shared/write_outcome.py:1-15`: what the vocabulary names, who derives from it, and the import line consumers use.
2. Move the closed code set here as `ERROR_CODES` (the 33 current members of `scripts/audit_store/events.py:64-102`) and add the eleven shell codes REQ-009 lists that have no entry today: `command_not_allowed`, `argument_shape_not_allowed`, `cwd_not_allowed`, `environment_not_allowed`, `sandbox_unavailable`, `execution_user_unavailable`, `termination_unconfirmed`, `resource_limit_exceeded`, `spawn_failed`, `nonzero_exit`, `audit_persist_failed`. `scripts/audit_store/events.py` imports this set; the values are not restated there.
3. Add the two stage sets: `PRE_SPAWN_REFUSAL_CODES` (new) (the six shell refusal codes, `denied`, and `idempotency_key_required`) and `POST_SPAWN_FAILURE_CODES` (new) (`timeout`, `termination_unconfirmed`, `resource_limit_exceeded`, `spawn_failed`, `nonzero_exit`, `audit_persist_failed`). Sets are subsets of `ERROR_CODES`; every member is asserted by the companion test.
4. Add `EXCEPTION_CODE_FIELD` (new) = `"code"`, the field name the domain exceptions carry (`scripts/mcp_servers/shell/shell_models.py:49-71`), so the carrier name is stated once.
5. Add `derive_audit_outcome()` (new), the rule REQ-011 states, that takes a code and returns the audit outcome: a pre-spawn refusal code returns the `rejected` member, a post-spawn failure code returns `error`, a completed call returns `ok`; the `failed` keyword is read only when `code` is empty.
6. Keep the comment that records which consumers registered `timeout` (`scripts/audit_store/events.py:89-90`) with the set that moves here, so the origin statement is not lost.

### Method
New `shared` vocabulary module: closed sets plus one pure derivation function; no I/O, no state, no validation logic, no import of `audit_store` or `mcp_servers`.

### Details
- `shared` imports nothing from a higher layer, so `uv run lint-imports` stays at 10 kept contracts; `audit_store` importing `shared.error_codes` is the direction contract `audit-store-is-leaf` allows.
- No intra-`shared` import is created in either direction: this module does not import `scripts/shared/write_outcome.py`, and `write_outcome.py` does not import it. The derivation returns an audit outcome name, not a `WriteOutcome`, so the `WriteOutcome` vocabulary is not read here.
- `validate_event()` needs no change: it already validates `error_code` against `ERROR_CODES` (`scripts/audit_store/events.py:263`, check at `:272`), and `DETAILS_ALLOW_LIST` is unaffected (`:116`).
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
- `tests/shared/test_error_codes.py` (new) — Plan row 36: the closed set, the stage sets as subsets, the `code` field name, and the assertion that `scripts/audit_store/events.py` derives `ERROR_CODES` from this module rather than restating it — the comparable pattern is `tests/audit_store/test_events.py:56`. Also the derivation cases (pre-spawn, post-spawn, empty code) and the membership pin that every value the rule returns is a member of `OUTCOMES`.

## Compatibility considerations
- `tests/audit_store/test_events.py:56` pins `WRITE_OUTCOME_VALUES` against the live `WriteOutcome`; the companion test adds the comparable pin for `ERROR_CODES`, so no existing assertion is changed.
- `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py:66-78` is the comparable vocabulary pin for a per-server subset; it keeps passing because the subset relation is unchanged.
- The shell suite baseline is 197 passed (the Plan's recorded 147 is stale); this row changes no shell file, so it must stay at 197 until the shell vocabulary lands.

## Security considerations
- A code must never carry raw exception text or secrets (`docs/91_security/security_01_architecture-and-trust-boundaries.md`); the closed set is what keeps a reported value inside the vocabulary, and the derivation reads a code rather than a message (REQ-009, AC-5).
- A code outside the set is refused by `validate_event()`, so the module never accepts an arbitrary string as a code.

## Rollback considerations
N/A: delete the new module; procedure 02 (row 2), procedures 03, 04, 13, 14, 15 read it, so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/shared/error_codes.py`, `uv run mypy scripts/shared/error_codes.py`.
- `uv run pytest tests/shared/test_error_codes.py -q`.
- `uv run lint-imports` (10 kept contracts, `shared` remains the lowest layer).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The closed code set lives in `shared`, `ERROR_CODES` in `audit_store` is the same object imported from it, the eleven shell codes are members, the stage sets are subsets, and the derivation rule returns a member of `OUTCOMES` for every case (REQ-009, REQ-010, REQ-011, AC-4, AC-5, AC-12).

## Out of Scope
- The per-server subset module and the reason-code-to-domain-code mapping (Plan row 3, procedure 03).
- The `WriteOutcome` extension and the no-auto-retry members (Plan row 1, procedure 01).
- The transport parser and DTO validation of a reported code (Plan rows 13, 14).
- `OUTCOMES` ownership, which stays in `scripts/audit_store/events.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-140000 | 20261208-143500 | Step 3b: structure check clean, three new symbols marked (error_codes, PRE_SPAWN_REFUSAL_CODES, POST_SPAWN_FAILURE_CODES), stale-reference check clean before execution. Count corrected from Step 3b: the closed set has 33 members at scripts/audit_store/events.py:64-102, not 43, so the module holds 44 after the eleven shell codes. Rows 35 and 36 are the plan amendment approved by the owner; row 35 runs before row 2 because row 2 derives from the module this row creates, so the plan's seq order does not hold for row 35 (recorded in the plan's Execution Status step 1 and in Notes). Implemented as scripts/shared/error_codes.py: ERROR_CODES with the 33 existing members plus the eleven shell codes, the two stage sets, EXCEPTION_CODE_FIELD, the three outcome name constants, and derive_audit_outcome(code, *, failed=False); scripts/audit_store/events.py now imports the set as SHARED_ERROR_CODES and keeps only the derived reference, and its module docstring names the shared source for error_code values. No value changed for the existing 33 members, so no consumer is affected. After execution the stale check reports new_target_exists for this document, which is the post-execution state of a document that declared its target (new), not a finding. Post-execution amendment (2026-12-08, plan Design): REASON_CODE_TO_DOMAIN_CODE and code_for_reason_code() are added to this module so the boundary that records a failed call reads the mapping through shared instead of a per-server module, and the module docstring states the placement reason; tests/shared/test_error_codes.py gained two cases (every table value is a set member, and a reason code the table does not name returns unexpected_error), and 12 tests pass. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-155826 | 20261208-155826 | Companion test is Plan row 36. Written as tests/shared/test_error_codes.py with pytestmark contract and the REQ-009/010/11/15 citation; 10 tests pass. Pins: the registry derives the set (audit_events.ERROR_CODES is error_codes.ERROR_CODES), the eleven shell codes are members, the stage sets are subsets and disjoint, the code field name is carried by the domain exceptions, one case per stage plus the empty-code case, and every value the rule returns is an OUTCOMES member. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-155826 | 20261208-155826 | ruff format --check and ruff check pass on both new files; mypy with the CI invocation (--no-namespace-packages scripts/ tests/eventbus tools) reports 719 files clean; lint-imports 10 kept 0 broken; bandit on the new module reports 0 findings; check_docstrings and check_test_taxonomy pass; run_validation_gates passes with the new files staged. The module docstring first line was shortened to the 88-char limit and a prose em-dash removed, because the checker splits the docstring on the separator and requires exactly one. Full-suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 30 of the Plan (procedure 30 owns the vocabulary statement and names this module as the source); this row writes no document. |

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
- **Requirement ID**: REQ-009, REQ-010, REQ-011
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-133106
- **Related target files**: `scripts/shared/error_codes.py`, `tests/shared/test_error_codes.py`
