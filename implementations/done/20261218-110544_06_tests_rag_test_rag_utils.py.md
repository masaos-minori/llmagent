## Goal

Pin the local-file URL rule with parametrized unit tests beside `TestValidateUrl` in `tests/rag/test_rag_utils.py` (REQ-001, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; `TestValidateUrl` sits at `:130` and exercises `file:///etc/passwd` at `:146` (validate_url must stay false for it) — all its cases run unmodified.
- Landing order: same phase as seq 01 (plan Phase 1); the tests import `is_local_file_url` (new) from `rag.utils`, so seq 01 lands first within the phase boundary.
- `tests/rag/test_removed_utils_names.py` (its kept/removed name lists, `:31`/`:36`/`:52`) stays unedited: the kept-name check is a subset assertion, so a new public name needs no registration (plan Step 2 correction, re-verified).

## Design decisions
- One new test class `TestIsLocalFileUrl` (new) with a single parametrized test `test_is_local_file_url_decision_table` (new) over the seven inputs from REQ-001: `file:///abs/path` True, `file://host/path` True, `file://` False, `http://host/path` False, `https://host/path` False, a relative path (`relative/doc.md`) False, and `""` False — the plan's Tests design, taken.
- Assertions call the function directly (no fixtures, no tmp files): the rule is a pure string predicate.

## Alternatives considered
- Extending `TestValidateUrl` with the new cases: rejected — that class pins validate_url semantics; mixing rules into it invites misreading which function a case tests.

## Implementation
### Target file
`tests/rag/test_rag_utils.py`

### Procedure
- Add `TestIsLocalFileUrl` (new) directly after `TestValidateUrl`, with `test_is_local_file_url_decision_table` (new) parametrized over the seven (url, expected) pairs.
- Import `is_local_file_url` (new) the same way the existing tests import `validate_url` from `rag.utils`.

### Method
- Plan Phase 1; run `uv run pytest tests/rag/test_rag_utils.py tests/rag/test_removed_utils_names.py -q` after seq 01 lands.

### Details
- The empty-path case (`file://` False) is the behavior the grouping test (seq 07) re-pins at the pipeline level; here it is pinned at the rule level.

## Compatibility considerations
- New test names are unique in the file (no existing `is_local_file_url` references anywhere — re-verified).
- Coverage: `tests/rag/test_rag_utils.py` is a plain test module; the coverage config's omit list (`pyproject.toml`) does not cover test files, no config change needed.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/test_rag_utils.py` | unit, parametrized | `uv run pytest tests/rag/test_rag_utils.py tests/rag/test_removed_utils_names.py -q` | Green; seven inputs pinned (AC-1) |
| Suite delta | directory run | `uv run pytest tests/rag -q` | Green with the recorded count delta (1 parametrized test, 7 cases) |

## Completion criteria
- `TestIsLocalFileUrl` (new) pins all seven decision-table rows and `TestValidateUrl` is untouched (AC-1).

## Out of Scope
- The rule itself (seq 01); the grouping test (seq 07); the source_type tests (seq 05 companion); `tests/rag/test_removed_utils_names.py` (unchanged).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 |
| 2 | Add/update tests per Validation plan (this file is a test owner) | Completed | — | — | tests landed 20261218 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 |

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
- **Requirement ID**: `REQ-001` (rule unit tests); `REQ-005` (seven-input decision table)
- **Source issue**: issues/20261214-215048_ingestrev004_file-url-predicate-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175949_ingestrev004_file-url-predicate-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-110544
- **Related target files**: `tests/rag/test_rag_utils.py`
