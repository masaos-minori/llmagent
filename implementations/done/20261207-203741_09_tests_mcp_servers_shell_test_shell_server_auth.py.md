## Goal
State the authentication and fail-closed startup contract in `tests/mcp_servers/shell/test_shell_server_auth.py` without the requirement ids, and keep the manifest reference that names this file (REQ-003, REQ-004).

## Scope
**Release unit**: runner constructor state

Phase 3 belongs to this unit, so the plan assigns this row to it; the row's own responsibility is wording inside one test module and shares no line with the parameter removal.

Wording only, inside one test module, plus the rule that a generated mention of this file comes from its manifest and not from a hand edit.

## Assumptions
- Inventory re-run at the recorded revision (`f2606be795e4`) confirms one marker: the requirement ids in the module docstring at line 3. The docstring already names the real repository path, so REQ-003 is satisfied by the wording change alone.
- Inventory re-run at execution HEAD (`9639ff0d6`): the recorded inventory holds, one line with three requirement ids, unchanged by the five landed rows. No grammar repair was needed, and no citation remains after the strip, which the gate accepts because the module is not marker-carrying.
- The module carries no taxonomy marker: the `pytestmark` at line 24 is `usefixtures("firejail_on_path")`, which is not one of `tools/check_test_taxonomy.py`'s taxonomy markers (`tools/check_test_taxonomy.py`), and the file is outside the classified areas, so no citation is required after the ids are removed.
- `registry/manifests/invariant_coverage.yaml:317` names this file, and that manifest is the source of any generated mention, so a generated region is never hand-edited here (REQ-010). The reference stays.
- This is the only shell test module no earlier plan owns, so nothing in this row overlaps another plan's responsibility.
- Baseline measured at the recorded revision: `uv run pytest tests/mcp_servers/shell -q` 147 passed, `uv run python tools/check_test_taxonomy.py` no findings, `uv run python tools/generate_reference_table.py --check` no drift.

## Design decisions
- The docstring states two behaviors: the bearer token is required, and the server refuses to start when the configuration cannot be proven safe. Both are what the module asserts, so no identifier is needed.

## Alternatives considered
- Keep one requirement id as the citation: rejected, because the module is not marker-carrying, so the taxonomy gate requires no citation.
- Edit the generated region that lists this file: rejected, because REQ-010 permits a change only through its source manifest, and the manifest reference already resolves.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_server_auth.py`
### Procedure
1. Rewrite the module docstring at line 3 to state bearer authentication and fail-closed startup for shell-mcp, without requirement ids.
2. Leave the fixture use and every assertion unchanged.
3. Do not edit a generated region; confirm the drift check reports no change for the manifest reference.
### Method
Docstring rewrite inside one test module; no marker, no assertion change, no generated-region edit.
### Details
- The docstring must not state an authentication rule the server does not enforce; the refuse-at-startup statement is the behavior the module pins.
### Companion test files
N/A: this row is the test row and the plan lists no companion for it.

## Compatibility considerations
- Module-local for assertions; the path is referenced by `registry/manifests/invariant_coverage.yaml`, so the manifest is the source of any generated mention (REQ-010).

## Security considerations
- The module pins fail-closed startup and bearer authentication; the wording must keep a refusal as a refusal.

## Rollback considerations
N/A: comment-only change; revert the file.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_server_auth.py`, `uv run mypy tests/mcp_servers/shell/test_shell_server_auth.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_server_auth.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `uv run python tools/check_test_taxonomy.py` — no finding.
- `uv run python tools/generate_reference_table.py --check` — no drift; the manifest reference still resolves.

## Completion criteria
- No requirement id remains in the docstring, the docstring states the authentication and startup contract, and the manifest reference is unchanged (REQ-003, REQ-004, AC-1, AC-5).

## Out of Scope
- The manifest content and the generated ADR index region, which this plan reads but does not edit.
- `docs/*.md`: this plan has no documentation target row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261210-140000 | Runs after plans shellmcp001 to shellmcp005 land (Phase 1 stop condition). Executed at execution HEAD: the three requirement ids in the module docstring are gone; the manifest reference is unchanged, and the generated region was not hand-edited. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261210-140000 | This row is the test row; no test is added or deleted. This row is the test row; no test is added or deleted and no assertion is weakened. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261210-140000 | The drift check must report no change for the manifest reference. Per-file gates clean: ruff, ruff format, mypy, `check_test_taxonomy.py` no findings, `generate_reference_table.py --check` no drift; 8 passed for the module, 362 passed for `tests/mcp_servers/shell` against the recorded 147. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261210-140000 | No `docs/*.md` row in this plan; a generated region is corrected only at its manifest. No `docs/*.md` row. |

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
- **Requirement ID**: REQ-003, REQ-004
- **Source issue**: `issues/20261202-145120_shellmcp006_shell-test-docs-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-122723_shellmcp006_shell-test-docs-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-203741
- **Related target files**: `tests/mcp_servers/shell/test_shell_server_auth.py`
