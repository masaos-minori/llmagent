## Goal

Render the git-mcp argument-validation rejection through `_rejection_text()` so the response text
carries the registered `validation_error` code token that `reported_codes()` reads, instead of the
prose prefix `Validation error: ` that carries no registered code (REQ-004, AC-2).

## Scope
**Release unit**: N/A: no release unit

- Commit grouping: rows 1-5 and 14 land as one commit (the Plan's commit grouping, not a declared release unit).

- Two `return` statements inside `call_tool()`: the rendered text changes, the outcome/error_code
  assignment and the single audit emission do not.

## Assumptions

- Row 1 (`scripts/mcp_servers/git/git_tools.py`) lands in the same commit, so a model rejection is
  what these branches now render; today no Git request model is registered
  (`scripts/mcp_servers/tool_validators.py:52-59`), only the handwritten `git_commit` and `git_push`
  validators (`scripts/mcp_servers/tool_validators.py:113,121`).
- `_rejection_text()` is the shape every other git-mcp rejection already uses
  (`scripts/mcp_servers/git/git_server.py:198-204`, used at `:444,456,469,531`), so the helper needs
  no change (REQ-005 in `docs/22_mcp/mcp_04_05_git.md`: the code is the contract field the client
  reads).
- `validate_tool_args()` reports field names only, so the detail text cannot echo an argument value.

## Design decisions

- Reuse the existing helper instead of a new one, so all git-mcp rejections — disabled tool,
  registered validator, execution-context, policy denial — report one `<code>: <detail>` form.
- Keep the exception message as the detail unchanged: the Plan records the text change as the code
  token, not as new prose (Plan Risks mitigation).

## Alternatives considered

- Returning HTTP 422 for a model rejection: rejected, the delivered contract for a rejected call is
  `is_error: true` with HTTP 200 (`CallToolResponse`), which is what the compliance suite and
  `tests/mcp_servers/git/test_mcp_git.py` read.
- Making `reported_codes()` also accept the `Validation error:` prose: rejected, that would widen the
  contract to accommodate a text the shared registry does not define.

## Implementation
### Target file
`scripts/mcp_servers/git/git_server.py`

### Procedure

- In the `req.validate_args()` guard, replace `CallToolResponse(result=f"Validation error: {exc}", is_error=True)`
  with `CallToolResponse(result=_rejection_text("validation_error", str(exc)), is_error=True)`.
- Apply the same rendering to the `ExecutionContextError` branch, which reports the same
  `validation_error` code today and is the other argument-validation rejection in this handler.

### Method

- Keep the surrounding `outcome, error_code = "rejected", "validation_error"` assignments and the
  single `finally` emission untouched, so the audit record keeps its shape and still fires exactly
  once (AC-2).
- No new import: `_rejection_text` is defined in this module.

### Details

- Before the change the model-rejection text is `Validation error: model GitPullRequest: invalid
  fields: dry_run`, whose whole-token scan finds no registered code
  (`tests/mcp_servers/git/test_git_security_compliance.py:100-111`); after it the text is
  `validation_error: model GitPullRequest: invalid fields: dry_run`.
- `test_pull_implicit_target_denied` (`tests/mcp_servers/git/test_git_security_compliance.py:2096`)
  reads `validation_error` today from the empty-branch rejection in the ref-validation stage
  (`scripts/mcp_servers/git/git_ref_validation.py:125`). With row 1 alone the call is refused at the
  boundary and the assertion reads a text carrying no registered code, which is the measured failure;
  row 3 is what returns the assertion to the stage it was written for, and this row is what makes a
  boundary rejection itself carry the `validation_error` token the new rejection-shape module asserts.

## Compatibility considerations

- `grep -rn "Validation error" tests/mcp_servers/git/` reports no match at HEAD, so no test pins the
  old prose prefix. With rows 1 and 2 landed and row 3 not yet applied,
  `test_pull_implicit_target_denied` passes on a boundary rejection instead of on the ref-validation
  stage its name describes, which is why row 3 corrects its arguments in the same commit.
- The Agent-side reader treats the result as text with code tokens (Plan Design), and every other
  git-mcp rejection already renders in this form, so no client sees a shape this handler does not
  already use.
- The rejection stays `rejected`/`validation_error` in the audit record: `docs/22_mcp/mcp_04_05_git.md`
  already documents that record path (row 10 restates the input contract, not the audit identity).

## Security considerations

- Fail-closed: the rejection is reported with a machine-readable code so a caller can branch on the
  code rather than parse prose, and the detail carries no argument value.

## Rollback considerations

- N/A: revert the commit; nothing stored depends on the rendered text.

## Validation plan

- `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py tests/mcp_servers/git/test_mcp_git.py -q`
  — the rejection text carries `validation_error` and exactly one audit record per rejected call
  (Plan Validation plan).
- `uv run pytest tests/mcp_servers/git/test_call_tool_validation.py -q` (row 1's companion).
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/ tools`.
- `radon cc` is unchanged by this row (one argument swap, no new branch), so the recorded complexity
  baseline stays valid.

## Completion criteria

- `test_pull_implicit_target_denied` reads `{"validation_error"}` from a model rejection, and a
  rejected `git_pull` call writes exactly one audit record with `outcome="rejected"` and
  `error_code="validation_error"` (AC-2).

## Out of Scope

- The registration itself (row 1), the three `git_pull` live-call test corrections (row 3), and the
  audit documentation (row 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Render both validation rejections through `_rejection_text("validation_error", ...)` | Completed | 20261213-233447 | 20261213-233447 | Files: `scripts/mcp_servers/git/git_server.py`. Both `call_tool` validation branches now render `_rejection_text` with `validation_error` and the exception text; the detail text is unchanged. Step 3a confirmed `_rejection_text` is defined in the module and used by the audit path, so the code token reaches the response text that `reported_codes()` reads. |
| 2 | Add or update tests per Validation plan | N/A | — | — | rows 3, 4, and 14 own the tests |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-233447 | 20261213-233447 | ruff format and check, mypy, lint-imports, bandit, ast-grep, check_module_size, pre-commit green. Full suite 19636 passed / 1 skipped, diff-cover 100 percent on the changed scripts lines. |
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
- **Requirement ID**: `REQ-004` (rejection renders the registered code), `AC-2`
- **Source issue**: `issues/done/20261212-172109_gitreq001_request-model-registration-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-144240_gitreq001_request-model-registration-gap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-193355
- **Related target files**: `scripts/mcp_servers/git/git_server.py`
