## Goal
- Unit tests of `tests/tools/test_check_workitem_structure.py` no longer read live `plans/`, `implementations/`, or `issues/` (REQ-001), while the same rules stay enforced by the hook, the gate, and CI (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: delete three test functions of the target file.
- Out of scope: `tools/run_validation_gates.py`, `.pre-commit-config.yaml`, `tools/check_workitem_structure.py`, and the fixture-based tests of the same file (wfflow001 adds tests there; compatible).

## Assumptions
- `collect_single_file_findings` in `tools/check_workitem_structure.py` holds the same leftover, Status value, and missing-section rules; the `workitem-structure` hook (`.pre-commit-config.yaml`, `files: ^(issues|plans|implementations)/[^/]+\.md$`) runs it on changed documents, and CI runs `pre-commit run --all-files` (Plan Reference Files).
- The hook is not installed in this clone, so the local check before a commit is the Phase 4 gate run of `git-commit-and-sync` (Plan Assumptions).
- Evidence freshness: `check_evidence_freshness.py check` exited 0 on 2026-12-23.

## Design decisions
- Remove, do not narrow: the live assertions duplicate the hook and gate (Plan Design).
- Keep `test_the_committed_archived_value_baseline_covers_the_live_archive` (marked `repo_scan`, outside the plan's three) and `test_execution_status_template_options_equal_the_shared_vocabulary`: they read templates or the archive, not active work items.

## Alternatives considered
N/A: narrowing the live scope was rejected by the Plan Design (same rules are enforced elsewhere).

## Implementation
### Target file
`tests/tools/test_check_workitem_structure.py`

### Procedure
1. Delete `test_the_live_active_documents_hold_no_status_value_violation` (with its signature and body, up to the next blank-line-separated block).
2. Delete `test_the_live_active_documents_hold_no_template_leftover`.
3. Delete `test_live_repository_companion_documents_have_no_missing_section`.
4. If a name or import (`_SRC_ROOT`, `monkeypatch`, `pytest`, `cwis`) becomes unused, remove only that; `ruff` reports it. `_SRC_ROOT` is still used by `test_execution_status_template_options_equal_the_shared_vocabulary`.

### Method
`Edit` each function exactly as it stands, keeping two blank lines between the neighbouring top-level definitions. Locate by name with `rg -n "def test_the_live_|def test_live_repository_" tests/tools/test_check_workitem_structure.py` (expected 3 hits before, 0 after).

### Details
- Each of the three functions sets `monkeypatch.setattr(cwis, "ROOT_DIR", _SRC_ROOT)` and calls `cwis.collect_findings(...)` on the live tree; nothing else in the file depends on them.
- The comment header `# --- live repository state and template equality (REQ-005) ---` stays, since one template test remains under it; adjust it only if it becomes misleading ("live repository state" no longer applies): change it to `# --- template equality (REQ-005) ---`.

## Compatibility considerations
N/A: test removal only; no public contract changes.

## Security considerations
N/A: test code, no secrets, no runtime behavior.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_workitem_structure.py`: all pass (REQ-001).
- Integration for REQ-002 / AC-2: copy an active plan to a temporary file under `plans/` with a leftover scaffold, run `uv run python tools/check_workitem_structure.py --file <copy>`, expect a reported finding, then remove the copy.
- `uv run ruff check tests/tools/test_check_workitem_structure.py` and `uv run ruff format --check` on the file.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1` (`REQ-001`): an unfinished plan does not fail the unit test suite (the three live tests are gone; `rg` shows 0 hits).
- `AC-2` (`REQ-002`): the structure checker still reports a leftover with `--file`.
- Tests, lint, and gates pass.

## Out of Scope
- Changes to checker rules, the hook, the gate definitions, or CI.
## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — | Removal only; run the target test file |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261222-225614_wfflow004_isolate-parallel-sessions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231237_wfflow004_isolate-parallel-sessions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093004
- **Related target files**: `tests/tools/test_check_workitem_structure.py`
