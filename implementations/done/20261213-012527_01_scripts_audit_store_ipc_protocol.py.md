## Goal
- Add the unknown-append reply code to the closed reply set and name the persisted success field, so the Writer and
  the client share one spelling of the third append state (REQ-001; AC-1).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `ERR_*` constants and `REPLY_ERRORS` (lines 33-51) and the success-field name in
  `scripts/audit_store/ipc_protocol.py`.
- Out of scope: `error_reply` itself (it already accepts any member of the set), the request kinds, the frame
  grammar, the maintenance protocol module.

## Assumptions
- Names: `append_unknown` (new) for the code and `persisted` for the field, chosen to avoid the write-outcome value
  `outcome_unknown` (Plan Assumptions, falsifiable by a reviewer). Only the meaning is fixed by the decision.
- `ok_reply` takes any keyword fields, so the field needs a named constant rather than a new reply function; the
  constant is what stops the two sides from spelling it differently.
- The change is additive: a client without the change reads an `ok` reply with an extra field, and reads an unknown
  code as an ordinary refusal (Plan Assumptions).
- Cross-plan overlap: no other Plan targets this module. `scripts/audit_store/maintenance_cli.py` prints codes from
  `REPLY_ERRORS` and keeps working with an added member; it is a reference file, not a target.

## Design decisions
- Add one code, not reuse `store_refused`, so an unknown outcome stays distinguishable from a refusal (Plan D-1).
- Keep `REPLY_ERRORS` a literal `frozenset` in the same order style, so the pin in row 2 reads as a contract check.

## Alternatives considered
- Listing the field in a `REPLY_FIELDS` set for success replies: rejected, success replies are open by design and the
  plan requires no new closed set, only a name.

## Implementation
### Target file
`scripts/audit_store/ipc_protocol.py`

### Procedure
- Add `ERR_APPEND_UNKNOWN = "append_unknown"` (new) with the other `ERR_*` constants (lines 36-43) and add it to
  `REPLY_ERRORS` (lines 44-51).
- Add `FIELD_PERSISTED = "persisted"` (new) after the code constants, as the name of the success field that marks a
  resend of a committed event.
- Extend the module docstring's reply sentence so it names the three append states the code distinguishes: persisted,
  refused, unknown.

- Step 3b correction (adversarial verification, 20261213): the module docstring has no reply sentence — its three
  paragraphs cover the shared definition, the frame grammar, and the closed request set. A reply sentence is added as
  a new paragraph rather than extended, which still satisfies REQ-006's three states at the module level.

### Method
- No change to `error_reply` or `ok_reply`; the closed-set check and the open success reply already accept the new
  members.

### Details
- Module size 5196 B plus two lines: no size-gate risk.

## Compatibility considerations
- `tests/audit_store/test_ipc_protocol.py` (row 2) pins the set exactly, so both land in the same commit.
- The parametrized refusal tests in `tests/audit_store/test_socket_writer.py` and
  `tests/audit_store/test_maintenance_cli.py` pass for the new code without change.

## Security considerations
- No boundary change; the code is a reply vocabulary addition on the same authenticated socket.

## Rollback considerations
- Revert the commit. A running Writer that has already answered `append_unknown` (new) is not affected by the rollback
  itself, but rows 5 and 8 must be reverted with it.

## Validation plan
- `uv run pytest tests/audit_store/test_ipc_protocol.py tests/audit_store/test_store.py -v` with the pin updated by row 2
- `uv run ruff format --check scripts/audit_store/ipc_protocol.py`, `uv run ruff check scripts/audit_store/ipc_protocol.py`,
  `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`

## Completion criteria
- `REPLY_ERRORS` contains `append_unknown` (new), `error_reply("append_unknown")` builds a reply, no other code or field is
  added, and the pinned set test is updated.

## Out of Scope
- Mapping the code to caller-facing response codes, which the Plan lists as a follow-up.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `ERR_APPEND_UNKNOWN` (new), the set entry, and `FIELD_PERSISTED` (new) | Completed | — | 20261213-122815 | Files: scripts/audit_store/ipc_protocol.py; stale check clean; freshness re-verified maintenance_cli.py line 314 (prints any member of REPLY_ERRORS) and test_maintenance_cli.py line 413 (parametrized refusal over the set, still passes with the added code); the docstring has no reply sentence, so one is added as a new paragraph (Step 3b correction) |
| 2 | Add or update tests per Validation plan (row 2 owns the pin) | Completed | 20261213-122815 | 20261213-122959 | pin landed in cycle 02; 26 passed in this module (41 with test_store) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-122815 | 20261213-130243 | closed at end of batch — full suite 5 failed (all in tools/known_test_failures_baseline.txt, compared with compare_test_baseline.py) / 19648 passed / 10 skipped; diff-cover 95% over the changed lines, above the 90% threshold |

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
- **Requirement ID**: `REQ-001` (the closed reply set and the named success field)
- **Source issue**: issues/20261211-103015_auditack001_audit-append-uncertainty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-182918_auditack001_audit-append-uncertainty.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-012527
- **Related target files**: `scripts/audit_store/ipc_protocol.py`
