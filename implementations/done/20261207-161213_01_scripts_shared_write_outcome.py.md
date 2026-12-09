## Goal
Extend the single write-outcome vocabulary with the three shell members and make two of them no-auto-retry members, so the mapping in row 4 can return values that exist only here (REQ-005, REQ-007).

## Scope
**Release unit**: Outcome vocabulary and mapping
One shared vocabulary module. No parallel vocabulary is created and no other server's vocabulary is touched.

## Assumptions
- `confirmed_not_applied` stays a member and stays retryable (`tests/shared/test_write_outcome.py:28-31`); this row only adds members.
- `applied` is added as a shared member because the Plan records it as a decision (UNK-02, not blocking): whether non-shell servers may emit it stays open, and no other server emits it in this Plan.
- `partially_applied` (new) and `termination_unconfirmed` (new) supersede the closed decision of 2026-12-04 recorded by `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md` for these two members only (Plan Assumptions).
- Overlap with that Plan on this file is judged compatible: its procedures are complete and this row adds values to the vocabulary it established, without restating its statements.

## Design decisions
- The vocabulary stays a `Literal` with one constant per member, so `get_args(WriteOutcome)` and `WRITE_OUTCOME_VALUES` continue to read the live definition (`tests/audit_store/test_events.py:53-56`).
- The no-auto-retry rule is stated once, in the comment above the set (`scripts/shared/write_outcome.py:29-32`), and the comment is updated with the reason for each new member rather than adding a second rule elsewhere.
- `applied` is not a no-auto-retry member: a completed applied write is the normal terminal state; only the uncertain outcomes are added to the set (REQ-007).

## Alternatives considered
- Keep `applied` as a shell-only mapping value: rejected, because the mapping's return type is `WriteOutcome` and a value outside the vocabulary is refused by the transport parser (`scripts/shared/http_transport.py:153-156`).
- Add all three new members to `NO_AUTO_RETRY_OUTCOMES`: rejected, because `applied` describes an executed write and the set is the rule for outcomes that must never be replayed.

## Implementation
### Target file
`scripts/shared/write_outcome.py`
### Procedure
1. Add `applied`, `partially_applied` (new), and `termination_unconfirmed` (new) to the `Literal` (`scripts/shared/write_outcome.py:21-23`).
2. Add one constant per new member next to the existing three (`scripts/shared/write_outcome.py:25-27`).
3. Add `PARTIALLY_APPLIED` (new) and `TERMINATION_UNCONFIRMED` (new) to `NO_AUTO_RETRY_OUTCOMES` (`scripts/shared/write_outcome.py:33-35`).
4. Update the rule comment (`scripts/shared/write_outcome.py:29-32`) to state why each member is in the set: a partially applied command cannot be replayed safely, and an unconfirmed termination is not evidence that the process stopped.

### Method
Constant extension in the single vocabulary module; no new type, no new module, no status mapping.

### Details
- `WRITE_OUTCOME_VALUES` in `scripts/audit_store/events.py` is derived from this module, so row 2 and the audit validator follow without a change here.
- The audit-outcome derivation rule (REQ-011) is not added here: it reads the code stage sets, so it stays with the code-vocabulary owner in `scripts/shared/error_codes.py` (Plan amendment row 35, procedure 02), which imports `WriteOutcome` from this module. This module does not import `error_codes.py`, so no intra-`shared` cycle is created.
- The consumers that read the set as data (`scripts/agent/tool_loop_guard.py:26,330`, `scripts/agent/workflow/tool_call_state_ops.py:21,152`, `scripts/agent/workflow/workflow_engine.py:19`) need no code change; `tool_call_state_ops` intersects with `TOOL_CALL_STATES`, so the intersection stays `outcome_unknown` because the new members are not state names.

### Companion test files
- `tests/shared/test_write_outcome.py` (Plan row 17)
  - Procedure: extend `test_constants_match_the_vocabulary` (`tests/shared/test_write_outcome.py:22-25`) with the three new constants, and change the pinned set equality at `:34` to the four members; add the membership assertion for the two new no-auto-retry members (`tests/shared/test_write_outcome.py:28-31` style).
  - Validation: `uv run pytest tests/shared/test_write_outcome.py -q`.

## Compatibility considerations
- The file is in the `tests/shared` classified area; `tests/shared/test_write_outcome.py` is a baseline unclassified entry (`tools/test_taxonomy_baseline.txt:246`, reason `issues/done/20261119-145310_cliplc012_characterization-test-split.md`), so no marker change is claimed.
- `tests/agent/workflow/test_workflow_state_store.py:1288,1322,1329` computes the representable no-auto-retry states from the live set and must keep passing unchanged.
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` is unaffected: no tool, field, or dispatch key changes.

## Security considerations
- A result that may have been partially applied must not become eligible for automatic replay; that is the safety reason for the two new set members (Plan Reason for Change).

## Rollback considerations
N/A: revert the commit; the vocabulary is read only through this module and no persisted state stores a new value.

## Validation plan
- `uv run ruff check scripts/shared/write_outcome.py`, `uv run mypy scripts/shared/write_outcome.py`.
- `uv run pytest tests/shared/test_write_outcome.py -q`.
- `uv run python tools/check_docstrings.py` for the rule comment, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The vocabulary has six members, the no-auto-retry set has four, and the pinned test asserts both (REQ-005, REQ-007, AC-4, AC-9).

## Out of Scope
- The mapping from a process result to an outcome (row 4).
- Any other server emitting a new member (UNK-02).
- The registry code list (row 2).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-144000 | 20261208-150500 | Step 3b: the derivation rule is not implemented in this module, which keeps the vocabulary only (WriteOutcome :21-23, NO_AUTO_RETRY_OUTCOMES :33-35); the rule is row 35 (scripts/shared/error_codes.py). Source plan keeps the pre-archive path convention. Implemented: the Literal has six members in the plan's order, one constant per member, and the no-auto-retry set has the four uncertain members. The rule comment names the reason for each member, and the module docstring's sentence that read 'the first two' now reads 'the uncertain outcomes', because with six members the ordinal no longer identifies the set members. No value changed for the existing three members, so the consumers that read the set as data are unaffected; the WriteOutcome vocabulary is not read by error_codes.py, so no intra-shared cycle. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-160300 | 20261208-150500 | tests/shared/test_write_outcome.py (Plan row 17, no standalone procedure): test_constants_match_the_vocabulary extended with the three new constants; the pinned set equality now asserts the four members; added test_new_uncertain_members_are_no_auto_retry_members asserting the two new members are vocabulary members and set members and that APPLIED is not. The existing test name 'contains both outcomes' was renamed to the four-member wording because the pin it holds changed. No marker change: the file is a baseline unclassified entry (tools/test_taxonomy_baseline.txt:246). 6 tests pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-160300 | 20261208-150500 | ruff format --check and ruff check pass on both files; mypy with the CI invocation (--no-namespace-packages scripts/ tests/eventbus tools) reports 719 files clean; check_docstrings passes with the docstring sentence reworded. Impact-selected tests for the consumers named in Compatibility: tests/shared/test_write_outcome.py, tests/audit_store/test_events.py, tests/shared/test_http_transport.py, tests/agent/workflow/test_workflow_state_store.py, tests/mcp_servers/cicd/test_tool_server_layer_consistency.py - 214 passed. run_validation_gates and check_test_taxonomy pass. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 30 of the Plan, not this row. |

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
- **Requirement ID**: REQ-005, REQ-007
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/shared/write_outcome.py`, `tests/shared/test_write_outcome.py`
