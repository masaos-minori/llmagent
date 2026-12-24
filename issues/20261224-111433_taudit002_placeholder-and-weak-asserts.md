# Four placeholder test defs and a population of weak-only assertions need a decision

## Priority
Medium

## Summary
Remove the four defs that assert nothing and decide how far to strengthen the defs whose only
verification is a trivial assertion or an ignored exception.

## Background
A test-suite audit pass measured `tests/` at HEAD `1ccb5881b`: 16,963 `test_*` defs (AST pass; the
looser `rg -c "def test_" tests/ --glob 'test_*.py'` reports 17,032 matching lines). An AST walk
counts a def as verification-weak when its only verification is a single `assert` and the def
contains no `with pytest.raises(...)`, no mock `assert_*` call, and no `call_args` read. Results:
4 defs whose sole assertion is `assert True`, 35 defs whose sole assertion is a bare `x is not
None` with no failure message, and 25 defs containing an `except` handler whose body is only
`pass`. `rg -n -F "assert True" tests/ --glob 'test_*.py' | wc -l` → 42 literal occurrences, which
includes occurrences inside defs that also assert elsewhere.

## Problem
Four defs are mechanically deletable: they exist as comments and execute nothing.
- `tests/db/test_create_schema.py::test_non_contiguous_chunk_index_is_validated_by_ingester`
  (line 956), body `pass  # Placeholder — actual validation is tested in test_ingester.py`
- `tests/db/test_create_schema.py::test_duplicate_chunk_index_is_validated_by_ingester` (line 964)
- `tests/db/test_create_schema.py::test_11_field_mismatch_rejected_by_ingester` (line 970)
- `tests/db/test_db_recovery.py::test_classify_error_health_invariant` (line 684), whose docstring
  names an invariant and whose body is `pass  # No assertion needed`
The three ingester-shaped placeholders are already pinned by real tests in
`tests/rag/ingestion/test_ingester.py` (`rg -n "def test_.*rejects_group" tests/rag/ingestion/test_ingester.py`
→ three defs): `test_mismatched_field_rejects_group` (line 1315), `test_duplicate_chunk_index_rejects_group`
(line 1357), `test_non_contiguous_chunk_index_rejects_group` (line 1394).
`test_classify_error_health_invariant` states an invariant no pin asserts: the classifier's other
mappings are pinned in the same file (`test_classify_error_corruption_generic` at line 689 and its
neighbors under the `# --- _classify_error() direct unit tests ---` header at line 638), but nothing
asserts that `_classify_error` never returns `DbCondition.HEALTHY`.
Weak-only assertions are a different class: they pass for any non-None value and cannot fail a
regression that changes the value's content. Examples:
`tests/agent/test_wal_backup_security.py::test_backup_directory_exists` (line 73),
`tests/mcp_servers/file/test_file_write_mcp_service.py::test_write_inside_allowed_dir_succeeds`
(line 398), `tests/eventbus/test_eventbus_dlq_index.py::test_dlq_index_shape_present` (line 87).

## Reason for Change
Placeholder defs occupy the name space of a pin, report as passing, and hide that the behavior is
pinned only elsewhere; `tools/check_test_taxonomy.py` has no rule that reports them. Weak-only
assertions inflate the pass count without adding failure detection, which is the metric every later
coverage claim in this repository is built on.

## Implementation Intent
Handle the four placeholders first, separately from the weak-assert population:
- Delete the three `test_create_schema.py` placeholders (their behavior is pinned in
  `tests/rag/ingestion/test_ingester.py`).
- Either implement `test_classify_error_health_invariant` as a real assertion over
  `_classify_error`'s mapping, or delete it with the invariant stated where the classifier documents
  it. The first option is preferred because no other pin covers the invariant.
Then decide, as a policy, whether the weak-only population is strengthened file by file or treated
as accepted style. A repeatable count is a prerequisite for that decision: today the number is only
reachable through an ad hoc AST pass.

## Target Files or Areas
- `tests/db/test_create_schema.py`, `tests/db/test_db_recovery.py`
- `scripts/db/recovery_classification.py` (home of `_classify_error`, line 56, whose invariant the
  fourth def names)
- The weak-only population, led by `tests/agent/test_wal_backup_security.py`,
  `tests/agent/services/test_config_reload.py`, `tests/rag/test_stage_lifecycle.py`,
  `tests/mcp_servers/file/test_file_write_mcp_service.py`,
  `tests/mcp_servers/file/test_file_delete_mcp_service.py`,
  `tests/eventbus/test_eventbus_dlq_index.py`

## Required Changes
- Remove the three `tests/db/test_create_schema.py` placeholder defs.
- Implement or remove `tests/db/test_db_recovery.py::test_classify_error_health_invariant`.
- Decide the weak-assert policy: name the files to strengthen now, or record the population as
  accepted with a reason.
- Strengthen the defs the decision selects: assert the value or shape, not merely that it exists.
- Convert a pass-only `except` handler into `with pytest.raises(...)` where the intent is that the
  error must surface, or keep it and state in the docstring that no raise is the expectation.

## Constraints
- Deleting a def is only safe when the same production behavior is pinned elsewhere; re-verify each
  counterpart pin by running it, not by reading its name.
- A strengthened assertion must be the assertion the production contract actually promises; do not
  invent a value that only the current implementation happens to produce.
- The suite-wide counts come from a one-off AST pass, so re-measure before reporting progress.
- No production-code behavior change in this issue, except if the fourth placeholder def is
  implemented and exposes a real defect, which then becomes a separate finding.

## Acceptance Criteria
- `rg -n -F "pass  # Placeholder" tests/db | wc -l` reports 0.
- `tests/db/test_db_recovery.py` contains no def whose body is only a comment and `pass`.
- The chosen weak-assert policy is recorded in writing, and each strengthened def has an assertion
  that a wrong value would fail.
- `uv run python tools/check_test_taxonomy.py` reports no findings, and the full filtered run passes.

## Testing Expectations
- Targeted: `uv run pytest tests/db/test_create_schema.py tests/db/test_db_recovery.py
  tests/rag/ingestion/test_ingester.py -q`.
- For each strengthened def: run it alone and confirm it still passes; then mutate the value it
  asserts (locally, not committed) and confirm it fails.
- Full: `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and
  not repo_scan"`.
- Lint: `uv run ruff check tests/` and `uv run ruff format --check tests/`.

## Documentation Impact
No production documentation change. If the weak-assert policy is adopted, record it where the
repository's test rules live (`rules/toolchain.md` or the test-and-fix skill's rules) as one
sentence with the reason; that is a `rules/` edit, not a `docs/` edit.

## Out of Scope
- Any change to production code behavior.
- Adding a new checker for weak assertions, unless the owner decides the policy needs one.
- Strengthening assertions in files the decision does not select.

## Dependencies
None. Independent of the other issues in this batch.

## Unresolved Questions
- Is `test_classify_error_health_invariant` implemented as a real pin or deleted? No counterpart
  pin exists today, so deletion loses coverage.
- Is the weak-assert population a debt to be paid down, or accepted style? The 4 / 35 / 25 counts
  must be re-measured by the Plan before they are quoted in any report.
- Whether a repeatable weak-assert checker belongs in `tools/`, which would require registering it
  in `tools/TOOL_DESCRIPTIONS.md`.

## AI Implementation Instruction
Re-verify each named def and each claimed counterpart pin by reading the def at HEAD before
deleting anything. Keep deletions and strengthenings in separate commits so a regression is
attributable. Never replace a weak assertion with a mock call that asserts only that a mock was
called.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111433
- **Related target files**: `tests/db/test_create_schema.py`, `tests/db/test_db_recovery.py`, `scripts/db/recovery_classification.py`, `tests/agent/test_wal_backup_security.py`, `tests/agent/services/test_config_reload.py`, `tests/rag/test_stage_lifecycle.py`, `tests/mcp_servers/file/test_file_write_mcp_service.py`, `tests/mcp_servers/file/test_file_delete_mcp_service.py`, `tests/eventbus/test_eventbus_dlq_index.py`
