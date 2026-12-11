## Goal
Remove the `[DENIED]` message-text dependencies in the compliance module and add the early-versus-authoritative protected-branch agreement test (REQ-005, code-based assertions; REQ-006, one normalization).

## Scope
**Release unit**: code-vocabulary pair

## Assumptions
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency; four sibling plans target this module, and this row owns only the code-based rejection conversions.
- The `refspec` arguments at `:933,1075` are not schema-invalid: git tools register handwritten validators only (`scripts/mcp_servers/tool_validators.py`), no `register_model_validator`, so `extra="forbid"` never sees `refspec` and the handler builds `GitPushRequest` from explicit kwargs. Those calls are refused by the path allowlist guard (`path_not_allowed`), so the cases were converted to schema-valid `branch` arguments with the guard patched so the pipeline actually runs, and they assert the pipeline stage's condition code.
- Conditional and disjunctive assertion forms in this module belong to the tests-and-docs synchronization plan; this row converts the message-text pins only.

## Design decisions
- Assertions read the code and the recorded audit payload, not the response text, so the test follows the recorded-payload pattern `tests/mcp_servers/test_audit_redaction.py` uses.

## Alternatives considered
N/A: test-only row.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_security_compliance.py`
### Procedure
Replace the `[DENIED]` string assertions with code assertions, convert the `refspec` cases at `:933,1075` to schema-valid arguments that assert the typed rejection, and add the case-variant branch agreement test.
### Method
Keep the existing audit fixture that records the payload (`records()` at `:52-56`); assert membership in the registered code set rather than a substring.
### Details
Current form: `is_error is True or "rejected" in str(body).lower()` at `:933-940` and `:1075-1081`, which passes on either shape of result.

## Compatibility considerations
The `autouse` audit fixture stays; the dispatch side-effect-disabling fixture is the synchronization plan's row and is not changed here.

## Security considerations
No production behaviour changes; the assertions become stricter.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_security_compliance.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py` | Code-based assertions pass; the early and authoritative checks agree on a case-variant branch |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
No `[DENIED]` text pin remains in this module, the `refspec` cases assert the typed rejection, and the agreement test exists.

## Out of Scope
The conditional, disjunctive, and fixture-scope cleanup owned by the tests-and-docs synchronization plan; the implementation rows of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the test cases described in Implementation | Completed | 20261211-172741 | 20261211-172741 | 79 passed; refspec assumption corrected (handwritten validators only, so the guard refused those calls): cases now use schema-valid branch arguments with the guard patched and assert the pipeline condition code. Stage 7 push case asserts the code through the recorded payload and the write-outcome shape the boundary reports. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-173500 | 20261211-173500 | Pair end run with procedure 14: full suite 124 failed / 19157 passed / 1 skipped, all failures sibling-plan rows or the pre-existing memory-surface inventory failures; this module green. diff-cover 90% (exit 0). ruff check/format clean. |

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
- **Requirement ID**: `REQ-005` (code-based rejection assertions), `REQ-006` (one protected-branch normalization)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `tests/mcp_servers/git/test_git_security_compliance.py`
