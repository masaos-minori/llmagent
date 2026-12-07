## Goal
Move the shell special-case risk assertions to the normalized vector, so the risk classification is pinned through the same input form the plan defines (REQ-011).

## Scope
**Release unit**: normalized input form
One test file, reached through row 9's `_special_case_risk`. This row is generated as its own document because the plan lists two test rows for row 9 and this one carries its own design decisions: the fail-closed cases that currently depend on string splitting.

## Assumptions
- The module has no `pytestmark` and is listed in `tools/test_taxonomy_baseline.txt:159` as an unclassified entry in the classified area `tests/agent`; the taxonomy gate classifies through markers, so this row does not change the classification and the baseline entry stays with its owning issue (`issues/done/20261119-145310_cliplc012_characterization-test-split.md`).
- `_special_case_risk` returns HIGH for an absent or non-list `argv` after row 9 (`scripts/agent/tool_policy.py:397-412`), so the fail-closed outcomes asserted here do not change; only the input form does.
- Metacharacter rejection remains a decision on the vector: a token containing a metacharacter is still HIGH, so those cases keep their outcomes in vector form.
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- Convert the string cases to vector form by tokenizing the literal the test already uses (`"ls -la"` → `["ls", "-la"]`), so each assertion pins the same decision it pinned before.
- The four cases that existed only because `shlex.split` can fail were re-expressed as vector-form fail-closed cases, three in total: `test_non_list_vector_fails_closed` (`tests/agent/test_tool_policy_comprehensive.py:563`), `test_absent_vector_fails_closed` (`:568`), and `test_empty_vector_fails_closed` (`:573`), all HIGH. The pre-execution case that asserted an empty result after a successful split merged into the empty-vector case, because a case that asserts a split failure has no meaning once the model produces the vector.

## Alternatives considered
- Keep the string-based cases as characterization tests of the removed parsing path: rejected, because the parsing path is removed in row 3 and row 9, so the tests would assert behavior that no longer exists.

## Implementation
### Target file
`tests/agent/test_tool_policy_comprehensive.py`
### Procedure
1. Change the safe-prefix cases to pass `{"argv": [...]}` (`tests/agent/test_tool_policy_comprehensive.py:224`, `:524-556`) and keep the risk outcome for each.
2. Keep the basename-matching case as `["/bin/ls", "-la"]` with prefix `ls`, which pins identity matching on the first token (`tests/agent/test_tool_policy_comprehensive.py:527-530`).
3. Keep the multi-word prefix cases (`git log` matching, `git log` versus `git pull`, `category_dump_secrets` collision, empty prefix list) with the same outcomes in vector form (`tests/agent/test_tool_policy_comprehensive.py:532-556`).
4. Replace the four split-failure cases with the vector-form fail-closed cases described in Design decisions.
5. Convert the metacharacter cases to vector form so a token carrying a metacharacter still returns HIGH (`tests/agent/test_tool_policy_comprehensive.py:577-600`).

### Method
Test-only change in one file; the `_cfg` helper and class structure are unchanged. The file is 36,425 B, so the change is line-level, not structural.

### Details
- 53 `shell_run` occurrences are in this file; the 178 occurrences in `tests/agent/test_tool_policy.py` are row 22's scope, not this document's.
- `classify_operation_type("shell_run", reg)` and the registry cases (`tests/agent/test_tool_policy_comprehensive.py:326`) are unaffected: they assert the tool name, not the argument form.
- Executed 2026-12-08. 137 lines changed; the safe-prefix, basename-matching, and multi-word-prefix cases read `{"argv": [...]}` with the same outcomes, and the four split-failure cases became the vector-form fail-closed cases (`test_non_list_vector_fails_closed`, `test_absent_vector_fails_closed`, `test_empty_vector_fails_closed`). The metacharacter cases are per-token and keep HIGH. The file passes (137 tests) and stays the unclassified baseline entry recorded in Assumptions; `tools/check_test_taxonomy.py` reports no finding.
- If a `patch()` is added, `tools/check_mock_patch_targets.py` must pass for it.

### Companion test files
N/A: this row is itself a test-only row with no companion.

## Compatibility considerations
- Callers that pass `{"command": ...}` to `_special_case_risk` stop being accepted by the function after row 9, which is the divergence AC-14 closes; this file is the assertion of that change for the special-case path.
- `tests/agent/test_tool_result_formatter.py` (row 24) reads the preview path, not this function, so it is a separate row.

## Security considerations
- A classification that reads a raw string can be shaped by quoting; reading the validated vector removes that path, which is why the split-failure cases must become vector-form fail-closed cases rather than disappear.

## Rollback considerations
N/A: revert the commit together with row 9, which defines the input source these tests assert.

## Validation plan
- `uv run pytest tests/agent/test_tool_policy_comprehensive.py -q`.
- `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_mock_patch_targets.py` for any new patch, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Every shell case in this file passes the normalized vector, the fail-closed outcomes are unchanged, and no case asserts a string-splitting failure (REQ-011, AC-1, AC-14).

## Out of Scope
- The input-source change in `_special_case_risk` (row 9).
- The risk-tier documentation (`docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`, row 27).
- The preview assertion in `tests/agent/test_tool_result_formatter.py` (row 24).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: 137 lines converted, the four split-failure cases became three vector-form fail-closed cases; 137 tests pass; full suite and diff-cover pass. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; this row is itself a test row. Executed 2026-12-08: 137 lines converted, the four split-failure cases became three vector-form fail-closed cases; 137 tests pass; full suite and diff-cover pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: 137 lines converted, the four split-failure cases became three vector-form fail-closed cases; 137 tests pass; full suite and diff-cover pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - documentation is out of scope for this row (rows 25-29 own it). |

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
- **Requirement ID**: REQ-011 (the Agent consumers read the normalized vector)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `tests/agent/test_tool_policy_comprehensive.py`
