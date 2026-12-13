## Goal

Make the shared-registry unit tests independent of whether `git_push` also carries a registered request
model, and pin the order in which a handwritten validator and a registered model run for the same tool
name (REQ-005, REQ-006).

## Scope
**Release unit**: N/A: no release unit

- Commit grouping: rows 1-5 and 14 land as one commit (the Plan's commit grouping, not a declared release unit).

- One existing argument set, plus one new test class for the handwritten-then-model order; no
  production file is changed by this document.

## Assumptions

- `validate_tool_args()` runs the handwritten validator first and the registered model second
  (`scripts/mcp_servers/tool_validators.py:69-85`), so a call that fails the handwritten check keeps
  its handwritten message after row 1 registers `GitCommitRequest` and `GitPushRequest`.
- `GitPushRequest` requires `branch` (`scripts/mcp_servers/git/git_models.py:354-362`), so the current
  `{"repo_path": "/repo", "remote": "origin"}` set becomes invalid once the model is registered —
  measured at HEAD by injecting the ten registrations with a pytest plugin:
  `TestGitPushValidator::test_valid_args_pass` (`tests/mcp_servers/test_mcp_tool_validators.py:157`)
  fails with `model GitPushRequest: invalid fields: branch`. It was outside the original probe's
  `tests/mcp_servers/git/` scope, which is why the Issue did not list it.
- `GitCommitRequest` (`scripts/mcp_servers/git/git_models.py:326-333`) declares `message` and a
  defaulted `dry_run`, so `TestGitCommitValidator::test_valid_args_pass` (`:142`) already sends a
  complete argument set and needs no change.
- The module's stated policy for the model path is to use module-scoped synthetic names, clean them up,
  and not import per-server model modules (`tests/mcp_servers/test_mcp_tool_validators.py:71-90`).

## Design decisions

- Send a complete argument set rather than assert the model is absent: the test then passes both before
  and after row 1 lands, which is what `REQ-006` (currently green tests stay green) requires under any
  test order.
- Pin the handwritten/model order through a synthetic tool name that carries both a handwritten
  validator and a registered model, following the existing `_ThrowawayModel` pattern
  (`tests/mcp_servers/test_mcp_tool_validators.py:75-90`), instead of importing the Git models into this
  shared unit-test module.

## Alternatives considered

- Importing `GitCommitRequest`/`GitPushRequest` and registering them under the real names here:
  rejected, it contradicts this module's own policy ("the test does not import per-server model
  modules", `:73-74`) and leaves real tool names in the process-wide registry; the real-name pairing is
  covered on the wire by `tests/mcp_servers/git/test_call_tool_validation.py` (row 4).
- Adding an `unregister` helper to `scripts/mcp_servers/tool_validators.py` for test cleanup: rejected,
  it is a production API change for a test convenience and is not a row of this Plan.

## Implementation
### Target file
`tests/mcp_servers/test_mcp_tool_validators.py`

### Procedure

- `TestGitPushValidator::test_valid_args_pass` (`:157`): pass `{"repo_path": "/repo", "remote":
  "origin", "branch": "main"}`, the set `GitPushRequest` accepts with its defaults
  (`dry_run=False`).
- Add one test class that pins the order for a name carrying both validators: register a handwritten
  validator and a model under two synthetic names (the `__test_*__` convention this module already
  uses), then assert (a) a call that fails the handwritten check raises the handwritten message
  (`"message must not be blank"` form), not the `model ...: invalid fields:` text, (b) a call that the
  handwritten validator accepts but the model rejects raises `model ...: invalid fields: <field>`, and
  (c) an unknown field on such a name reports the field name without echoing its value.
- Extend the existing cleanup fixture pattern (`:87-90`) so every synthetic name the new class
  registers in `_VALIDATORS` and `_MODEL_VALIDATORS` is popped in teardown.

### Method

- Argument-set change only for `:157`; the new class is additive and uses only the public helpers
  already imported at `tests/mcp_servers/test_mcp_tool_validators.py:11-17` plus `_VALIDATORS` and
  `_MODEL_VALIDATORS`, which this module already imports for its cleanup fixture.
- Keep each `pytest.raises(..., match=...)` pinned to the message the producing path writes, so a
  future change of order is visible as a failure rather than a passing test with the wrong text.

### Details

- `TestGitPushValidator::test_relative_repo_path_raises` (`:147`) and `test_blank_remote_raises`
  (`:153`) stay green without change because the handwritten validator raises before the model runs:
  the first sends `{"repo_path": "relative", "remote": "origin"}` (no `branch`) and the model would
  also reject it, so the pinned handwritten message must come from the handwritten path.
- `TestGitCommitValidator::test_blank_message_raises` (`:132`) stays green for the same reason.
- `TestModelValidatorRegistry` (`:71`) and `TestCallToolRequestValidateArgs` (`:58`) are untouched.

## Compatibility considerations

- This row is what keeps the shared-registry suite green when row 1 lands; landing row 1 without it
  leaves one red test outside `tests/mcp_servers/git/`.
- No production behavior changes: this document touches only test arguments and new test coverage.

## Security considerations

- N/A: test-only. The new class also pins that the rejection text names fields without echoing values
  (`scripts/mcp_servers/tool_validators.py:83-85`).

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_mcp_tool_validators.py -q` ordered and shuffled, before and
  after row 1 lands: green in both states (AC-4).
- `uv run pytest tests/mcp_servers/test_mcp_tool_validators.py tests/mcp_servers/git tests/mcp_servers/web_search -n logical -m "not repo_scan"`
  for the commit as a whole (Plan Validation plan).
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/ tools`.

## Completion criteria

- `TestGitPushValidator::test_valid_args_pass` passes whether or not `git_push` carries a registered
  model, and a name with both a handwritten validator and a registered model is shown to run the
  handwritten check first and the model check second.

## Out of Scope

- The Git registration (row 1), the git-mcp rejection text (row 2), the three `git_pull` test
  corrections (row 3), the web-search rows (6-9), and the documentation rows (10-13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `branch` to the `git_push` valid-args set | Completed | 20261213-233447 | 20261213-233447 | Files: `tests/mcp_servers/test_mcp_tool_validators.py`. Added `branch` to the `git_push` valid-args set, the value the registered `GitPushRequest` requires. |
| 2 | Add the handwritten-then-model order test class with registry cleanup | Completed | 20261213-233447 | 20261213-233447 | Files: `tests/mcp_servers/test_mcp_tool_validators.py`. Added `TestHandwrittenValidatorRunsBeforeModel` with registry cleanup, pinning that the handwritten `git_commit` and `git_push` validators still run and that the model does not get the call first. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-233447 | 20261213-233447 | Module green in the default random order and with `-p no:randomly`. Gates green. Full suite 19636 passed / 1 skipped, diff-cover 100 percent on the changed scripts lines. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | docs are rows 10-13 |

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
- **Requirement ID**: `REQ-005` (handwritten validators keep their behavior when a model is registered), `REQ-006`, `AC-4`
- **Source issue**: `issues/done/20261212-172109_gitreq001_request-model-registration-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-144240_gitreq001_request-model-registration-gap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-193355
- **Related target files**: `tests/mcp_servers/test_mcp_tool_validators.py`
