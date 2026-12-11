## Goal
Keep the live-call compliance assertions aligned with the new attribution by replacing the doubles that default to success with fixtures that give explicit facts (REQ-001, REQ-003; AC-6).

## Scope
**Release unit**: fail-open removal and attribution

## Assumptions
- Lightweight fill: a test-only row.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency; four sibling plans target this module, and this row owns only the outcome-attribution fixtures. The `[DENIED]` message-text conversions and the conditional-assertion forms are the policy-config-contract and tests-docs-sync rows. Verification (20261211): those plans' batches have not landed, so `[DENIED]` message-text assertions still exist at HEAD; this row must not perform those conversions.
- The recorded-payload audit fixture stays as it is; this row changes the facts the snapshot double provides, not the audit plumbing.

## Design decisions
- A double that returns a fixed pass cannot prove an attribution rule, so each live write case supplies the facts the rule reads: author name, staged-entry count, conflict count, and the tracking-ref map.

## Alternatives considered
N/A: test-only row.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_security_compliance.py`
### Procedure
Replace the `MagicMock(spec=RepositoryState)` doubles whose postcondition result is a fixed pass (`:322`, `:346`, `:387`, `:411`, `:516`) with fixtures that carry the captured facts, and assert the outcome the case's evidence supports for the live write cases against `main`.
### Method
Assert the outcome and the condition through the recorded audit payload the fixture already exposes, so the compliance module follows the same recorded-payload pattern the sibling test modules use.
### Details
Current form: 18 postcondition-related assertions read a permissive double, so a landed write in a live case is proven only by the double's default pass.

## Compatibility considerations
The autouse audit fixture and the dispatch fixtures stay; only the fact source changes, so the module's order independence is preserved.

## Security considerations
N/A: test-only row; no production guard is changed.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_security_compliance.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py` | Each live write case asserts the outcome its facts support instead of a default pass |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
No compliance case passes because a double defaulted to success, and each live write case names the fact that proves its outcome.

## Out of Scope
The message-text and conditional-assertion conversions owned by the policy-config-contract and tests-docs-sync plans.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the test cases described in Implementation | Completed | 20261211-163816 | 20261211-163816 | Live-call doubles now carry captured facts and run the real Stage 7 rule; the bypass side_effect doubles that skipped the pipeline were replaced by the real pipeline path. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-163906 | 20261211-163906 | Targeted pytest, ruff, mypy, full suite, coverage xml, diff-cover --fail-under=90 (100% on the git target files), check_module_size. end-of-batch full suite: 19270 passed, 1 skipped (exit 0); coverage xml + diff-cover --fail-under=90: 100 percent, 0 missing lines on the six scripts/ target files; run_validation_gates: every reported gate Pass; repo_scan docs selection recorded in the commit record |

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
- **Requirement ID**: `REQ-001` (evidence-based attribution), `REQ-003` (facts captured at snapshot time)
- **Source issue**: `issues/done/20261207-121306_gitreview002_git-write-outcome-evidence.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-075616_gitreview002_git-write-outcome-evidence.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093707
- **Related target files**: `tests/mcp_servers/git/test_git_security_compliance.py`
