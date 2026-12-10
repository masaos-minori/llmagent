## Goal
Make `tests/mcp_servers/shell/test_shell_mcp_service.py` name the module it documents, state the behavior each section pins instead of a plan row, and keep the one citation the taxonomy gate requires for a `contract`-marked module (REQ-003, REQ-004, REQ-005).

## Scope
**Release unit**: runner constructor state

Phase 3 belongs to this unit, so the plan assigns this row to it; the row's own responsibility is wording inside one test module and shares no line with the parameter removal.

Wording only, inside one test module. No assertion, fixture, or marker changes.

## Assumptions
- Inventory re-run at the recorded revision (`f2606be795e4`) confirms the citations at lines 49, 264, 342, 350 and the wrong module path at line 2, which reads tests/test_shell_mcp_service.py and is not this file's path.
- Inventory re-run at execution HEAD (`9639ff0d6`): 26 lines carry the four kinds, so the five recorded markers are a subset of the scope and the recorded citation positions are stale. The strip left exactly one citation, the requirement-number line at the top of the module docstring, which is what the gate requires for the `contract` marker; no other accepted form appears in this module. Grammar repair is part of the cycle: docstring openings that read as clauses after the strip were capitalized, and two lines whose subject was a plan row were rewritten to name the behavior.
- `pytestmark = pytest.mark.contract` at line 39 makes the citation a gate requirement: `tools/check_test_taxonomy.py` reads the whole module text and accepts a requirement number, an Accepted ADR path, an archived backlog issue path, or a path registered in the Canonical Source Registry (`tools/check_test_taxonomy.py:156-164`). The rewrite keeps exactly one citation, in the docstring, which is the plan's Design decision; AC-2's ban on ids applies to the other three markers.
- `test_no_filters_returns_env_unchanged` is defined at line 119, with its characterization marker at line 118 where the plan cites it. It stays characterization while `UNK-02` is unresolved, because no frozen plan has changed the environment-filter semantics it pins; replacing it would require a behavior change the issue forbids.
- Baseline measured at the recorded revision: `uv run pytest tests/mcp_servers/shell -q` 147 passed, `uv run python tools/check_test_taxonomy.py` no findings, and the module is not in `tools/check_test_taxonomy.py`'s baseline.

## Design decisions
- The retained citation is the requirement number rather than an ADR or issue path, because the module's contract content is the requirement the gate maps, and the requirement-number form is one of the four accepted forms.
- Each section comment states the behavior it pins: the environment pass-through, the argument construction, the audit record, and the guard decision, so a reader sees the contract rather than a plan history.

## Alternatives considered
- Remove every id and add a `contract`-marker exception to the baseline: rejected, because the baseline is the grandfathered-violation record, and adding an entry for a module that can satisfy the rule with an accepted citation would hide the requirement mapping the gate exists to preserve.
- Replace `test_no_filters_returns_env_unchanged` with a contract test: blocked by `UNK-02` and by the rule that a characterization test is replaced only when a frozen plan has already changed the behavior it pins.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_mcp_service.py`
### Procedure
1. Rewrite the module docstring so its first line names `tests/mcp_servers/shell/test_shell_mcp_service.py` and the body states the guard behaviors the module asserts, keeping one accepted requirement citation.
2. Rewrite the audit-fixture docstring at line 49 to state the wiring: the shared audit-client fixture bound to this module's call boundary, with the module's server key as its `service`.
3. Rewrite the comment at line 264 to state that the service is no longer constructed with a disabled backend, so the non-sandbox branch is reached by injecting the backend directly.
4. Rewrite the comment at line 342 to state the approval-correlation identity as the record's `tool_name`, without the row reference.
5. Rewrite the section heading at line 350 so it names the audit record the call produces.
6. Leave `test_no_filters_returns_env_unchanged` characterization and unchanged; its replacement is plan shellmcp001's row.
7. Change no assertion, no fixture, and no marker.
### Method
Docstring and comment rewrite inside one test module; one accepted citation retained, no assertion change.
### Details
- The gate's citation check reads the module text, so the retained citation must survive the rewrite in a form `tools/check_test_taxonomy.py` recognizes; a bare number outside the four accepted forms does not satisfy it.
- The retired path tests/test_shell_mcp_service.py is named here as prose and is not a repository path, so `tools/detect_stale_references.py` must not read it as a reference.
### Companion test files
N/A: this row is the test row and the plan lists no companion for it.

## Compatibility considerations
- Module-local, but it is `contract`-marked, so the citation rule applies to its text.
- The audit-record assertions depend on plan shellmcp003's rows landing first; this row changes wording only, so it does not depend on the record fields beyond what the tests already assert.

## Security considerations
- The module pins the environment filter, the argument construction, and the audit record; the wording must describe what the code enforces, not a policy that the code does not enforce.

## Rollback considerations
N/A: comment-only change; revert the file.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_mcp_service.py`, `uv run mypy tests/mcp_servers/shell/test_shell_mcp_service.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline, with no assertion weakened.
- `uv run python tools/check_test_taxonomy.py` — no finding, and the module still carries an accepted citation.

## Completion criteria
- The docstring names the real module path, the four markers state the behavior they pin, the module keeps one accepted citation, and `test_no_filters_returns_env_unchanged` is still present as characterization (REQ-003, REQ-004, REQ-005, AC-1, AC-5, AC-6).

## Out of Scope
- The environment pass-through replacement and the `PATH`-override assertion, which plan shellmcp001 owns.
- The audit-record field decisions, which plan shellmcp003 owns.
- The dry-run and schema-parity assertions, which plan shellmcp004 owns.
- `docs/*.md`: this plan has no documentation target row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261210-140000 | Runs after plans shellmcp001 to shellmcp005 land; the retained citation is the gate requirement. Executed at execution HEAD: 26 marked lines rewritten, the docstring first line names the real module path, and one citation retained, the requirement-number line that the gate requires for the `contract` marker. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261210-140000 | This row is the test row; no test is added, deleted, or replaced. This row is the test row; no test is added, deleted, or replaced, and `test_no_filters_returns_env_unchanged` is still characterization. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261210-140000 | The taxonomy gate must still find an accepted citation after the rewrite. Per-file gates clean: ruff, ruff format, mypy; `check_test_taxonomy.py` no findings with the retained citation; 57 passed for the module, 362 passed for `tests/mcp_servers/shell` against the recorded 147. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261210-140000 | No `docs/*.md` row in this plan. No `docs/*.md` row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `UNK-02`: no frozen plan has changed the environment-filter semantics `test_no_filters_returns_env_unchanged` pins, so its replacement is blocked and the characterization test stays; the wording change is not blocked. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-003, REQ-004, REQ-005
- **Source issue**: `issues/20261202-145120_shellmcp006_shell-test-docs-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-122723_shellmcp006_shell-test-docs-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-203741
- **Related target files**: `tests/mcp_servers/shell/test_shell_mcp_service.py`
