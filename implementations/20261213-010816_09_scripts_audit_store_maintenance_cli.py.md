## Goal
- Give the operator the `resolve` command: its typed named option, and its own reply line before the release default
  (REQ-004; AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `_ARGUMENT_FIELDS` (lines 58-68), the parser block (lines 95-143), and `print_reply` (lines 229-272) in
  `scripts/audit_store/maintenance_cli.py`.
- Out of scope: the exit-code mapping, the socket connection, `restore`, and the argument rules, which stay in
  `scripts/audit_store/maintenance_protocol.py`.

## Assumptions
- The CLI does not match the command against a list: `parse_maintenance_request` is the one rule that knows the kind
  set and the required arguments, so adding the option here is enough for `resolve` to parse.
- The default branch of `print_reply` prints the release line, so `resolve` needs its own branch before it; without
  one the reply is printed as a release.
- Cross-plan overlap (`scripts/audit_store/maintenance_cli.py`, `plans/20261212-142431_audout002_audit-backed-reconciler.md`):
  that Plan uses `run_command` as a client from a server process but changes no CLI surface here. Compatible.

## Design decisions
- The option name follows the existing style: `--operation-id` mapping to the argument name `operation_id` in
  `_ARGUMENT_FIELDS`, so the argument stays a typed named field rather than a positional value.
- The reply line reports the count, like the hold and release lines, and does not interpret the record.

## Alternatives considered
- Reusing `--filter-column`/`--filter-value` for the link: rejected, `resolve` takes one named argument by the
  contract, and the CLI's typed-field rule is what keeps the value out of statement text.

## Implementation
### Target file
`scripts/audit_store/maintenance_cli.py`

### Procedure
- Add `operation_id` to `_ARGUMENT_FIELDS` (lines 58-68), after `scope`.
- Add `parser.add_argument("--operation-id", default="", help="the operation being resolved")` in the parser block,
  and update the `command` help text at line 100 to list `resolve` with the other commands.
- Add the branch in `print_reply` before the default release branch:

  ```python
  elif request.kind == mp.KIND_RESOLVE:
      print(f"resolve: {request.operation_id} resolved={reply.get('resolved')}")
  ```

- Keep the default branch unchanged.

### Method
- `arguments` is built from `_ARGUMENT_FIELDS` by the existing comprehension, so the new name flows into the request
  without a new mapping; `parse_maintenance_request` refuses a missing `operation_id`.

### Details
- Module size 12455 B plus a few lines: no size-gate risk.
- `print_reply` is already complexity C (14); the new branch is one `print` call, as the mitigation states.

## Compatibility considerations
- Row 5 must define `operation_id` as a required argument for `resolve` and add `resolved` to the reply fields; the
  exit code for a refusal stays `1` because the refusal comes from `ProtocolError`.
- `tests/audit_store/test_maintenance_cli.py` (row 10) covers the command and the printed line.

## Security considerations
- No new boundary: the command runs on the maintenance socket behind the uid allow-list, and the option value is a
  bound parameter in the store, never statement text.

## Rollback considerations
- Revert the commit; the command surface has no persisted state.

## Validation plan
- `uv run pytest tests/audit_store/test_maintenance_cli.py -v` with the tests from row 10
- `uv run pytest tests/integration/test_audit_maintenance_roundtrip.py -q`
- `uv run ruff format --check scripts/audit_store/maintenance_cli.py`, `uv run ruff check scripts/audit_store/maintenance_cli.py`,
  `uv run mypy --no-namespace-packages scripts/`, `PYTHONPATH=scripts uv run lint-imports`,
  `uv run bandit -r scripts/ -c pyproject.toml -ll`
- `uv run radon cc -s -n C scripts/audit_store/maintenance_cli.py` (`print_reply` stays at C)

## Completion criteria
- `resolve` parses with `operation_id` only, and the CLI prints `resolve: <operation_id> resolved=<count>` rather
  than a release line; the exit code for a refused request is still `1`.

## Out of Scope
- A verdict or free-text option on the command.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `operation_id` to the argument fields and the parser option | Pending | — | — | |
| 2 | Add the `resolve` reply line before the release default | Pending | — | — | |
| 3 | Add or update tests per Validation plan (row 10) | Pending | — | — | |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-004` (the CLI command and its own reply line)
- **Source issue**: issues/20261211-102350_audout003_operator-resolution-audit-event.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-180559_audout003_operator-resolution-audit-event.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-010816
- **Related target files**: `scripts/audit_store/maintenance_cli.py`
