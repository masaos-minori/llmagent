## Goal
Assert that posture and request time read the same path normalization (REQ-002, AC-1), and replace the conditional assertion form this row owns.

## Scope
**Release unit**: normalization set

## Assumptions
- This row is not a companion of the `git_security.py` document because the cross-stage equivalence is a test design decision of its own: it compares two modules, so one code row's document cannot cover it. The `git_security.py` document carries `tests/mcp_servers/git/test_git_security.py` as its single companion (`rules/workflow-lifecycle.md`, `SKILL.md` "One target file = one procedure document").
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency; four sibling plans target test modules, and this row owns only the normalization equivalence and the conditional form it cites.
- The conditional form at `:95-96` is this row's responsibility; the conditional and disjunctive forms in `tests/mcp_servers/git/test_git_security_compliance.py` belong to the tests-and-docs synchronization plan.

## Design decisions
- The test asserts equality of the normalized value between the startup posture stage and the request-time check, so the stages cannot drift without a failing assertion.
- Assertions read the returned code, not message text, so the test does not pin text that REQ-005 removes.

## Alternatives considered
N/A: test-only row.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_security_validation.py`
### Procedure
Add the cross-stage normalization case (an equivalent spelling of a root accepted at posture must also pass at request time), and replace the conditional message assertion at `:95-96` with an unconditional assertion over the same roots.
### Method
Build the case from the same root list the existing failure test uses (a canonical root, an empty entry, a non-canonical root) so the positive and negative stages read one fixture. Assert through the typed result's reason/code, not through a message substring.
### Details
Current shape: `test_failure_reports_the_count_and_not_the_roots` (`:91-96`) asserts the count and the absence of root names in the message inside `if root:` (`:95`), which silently skips the empty entry; no case proves that the same normalization is read at both stages.

## Compatibility considerations
The module's existing self-validation checker names (`server.repo_allowlist_resolvable`) stay; only the assertion form and the added case change.

## Security considerations
No production behaviour changes; the assertions become stricter and no longer skip a root.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_security_validation.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_security_validation.py` | The same normalized value is read at posture and request time; no conditional assertion remains |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The module proves one normalization is read at both stages, and every assertion in this row's scope is unconditional.

## Out of Scope
The implementation in `scripts/mcp_servers/git/git_security.py` (another row of this Plan); the conditional, disjunctive, and fixture-scope cleanup owned by the tests-and-docs synchronization plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the test cases described in Implementation | Completed | 20261211-173500 | 20261211-173500 | Cross-stage cases added: the same normalize_path value is read at posture and request time. The conditional assertion in the count test is now unconditional over the same roots. 20 passed, ruff check/format clean. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-173500 | 20261211-173500 | Normalization set end run: full suite 150 failed / 19130 passed / 1 skipped, every failure a sibling-plan row or the pre-existing memory-surface inventory failures; diff-cover 90% (exit 0). |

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
- **Requirement ID**: `REQ-002` (one path normalization), AC-1
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `tests/mcp_servers/git/test_git_security_validation.py`
