## Goal
Make the four cited comments in `scripts/mcp_servers/shell/shell_server.py` state the behavior they govern instead of naming a plan row, a requirement id, or an acceptance id (REQ-001, REQ-012).

## Scope
**Release unit**: docstring baseline

Wording only. No endpoint, no bind gate, and no audit decision changes. The module docstring header is rewritten together with the comments so the module conforms to the docstring checker format.

## Assumptions
- Identifier inventory re-run at the recorded revision (`f2606be795e4`) confirms the four markers the plan cites: `plan auditsql003 row 33` at line 12, `Plan row 32` at 203, `Plan row 24, REQ-009` at 256, `AC-003` at 274. No other plan name, requirement id, or acceptance id is present in the file.
- The module docstring header is `scripts/mcp_servers/shell/shell_server.py` without the separator, recorded as `missing separator` at `tools/check_docstrings_baseline.txt`. A rewrite that conforms makes that entry stale, so the baseline moves with this row through the tool's update path (row 12, REQ-008).
- `INV-04` at line 203 is an invariant reference, not a plan row, requirement, or acceptance id, so it stays; AC-2 lists those four kinds only. Whether invariant references are also in scope is Needs-Confirmation. Resolved at execution: kept, because the gate lists the four kinds only.
- Inventory re-run at execution HEAD (`9639ff0d6`): the four recorded markers are all still present, and the five landed rows added 13 more lines carrying requirement ids or acceptance ids, for 17 marked lines in total, so the recorded inventory is stale and the full strip is this row's scope. Grammar repair is part of the cycle: the docstring header takes the accepted separator form, two clauses whose subject was a plan row were rewritten to name the rule they state, and the recorded decision dates inside comments are removed per REQ-001.
- `tools/check_test_taxonomy.py` reads test modules only, so no citation rule applies to a source module; the accepted citation forms matter only for `tests/mcp_servers/shell/test_shell_mcp_service.py` (plan row 6).
- The unused `tool_name` parameter is plan shellmcp001's row and is not removed here.
- Baseline measured at the recorded revision: `uv run python tools/check_docstrings.py` reports no new violations with 260 grandfathered entries, `uv run lint-imports` 10 kept 0 broken, `uv run pytest tests/mcp_servers/shell -q` 147 passed, `uv run python tools/check_test_taxonomy.py` no findings.

## Design decisions
- Each comment names the rule it enforces and the boundary that produces it, so a reader can verify the statement against the code without knowing any plan history.
- The bind-gate comment keeps the statement that the gate reads only `validated` and that the module invents no readiness rule of its own; that is the behavior AC-003 recorded, restated without the acceptance id.

## Alternatives considered
- Delete the four comments instead of rewriting them: rejected, because they carry the rules a reader needs (single emission point, server key, bind gate), and removal loses the statement rather than the provenance.
- Keep the acceptance id at line 274 as a citation: rejected, because this module is not taxonomy-marked, so the checker requires no citation, and AC-2 forbids an acceptance id here.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_server.py`
### Procedure
1. Rewrite the module docstring header as `scripts/mcp_servers/shell/shell_server.py` followed by the separator and a one-line statement of the module responsibility, the form `tools/check_docstrings.py` accepts.
2. Line 12: state that one audit record is appended through the audit client and that no dedicated shell audit log file exists, without the plan-row citation.
3. Line 203: state that the record is appended from the single `finally` through the client bound with the server key, so the disabled-tool and malformed-context paths share the same emission, without the plan-row citation.
4. Line 256: state that the server key is the value the audit client stamps as its `service` for this process, without the plan-row and requirement citation.
5. Line 274: state the bind refusal as the behavior — the gate reads only `validated` and the response derives `ready` from dependencies plus `validated` — without the acceptance id.
### Method
Comment rewrite in four places plus the docstring header format; no symbol, signature, or control-flow change.
### Details
- The rewrite must not restate a readiness rule; the module derives `ready` only from `validated` plus the dependency checks, which is the statement the comment already carries.
- No retired name is introduced, so `tools/detect_stale_references.py` sees only live paths in this document.
### Companion test files
N/A: this row is a production row and the plan names no companion for it; the modules that read this file are plan rows 7 and 10, each with its own document.

## Compatibility considerations
- Importers are unchanged: `tests/mcp_servers/shell/test_shell_health_posture.py`, `tests/mcp_servers/shell/test_shell_server_endpoints.py`, and the server base class through `app_module`. The FastAPI app and the bind gate read no changed line.
- `scripts/mcp_servers/shell/shell_server.py` is in `pyproject.toml`'s coverage omit list, so diff coverage for this row comes from the docstring checker and the two test modules, not from a coverage delta.
- `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` states the `sh` dependency for this module; that statement is another plan's row, and this plan reports any finding to its owner instead of editing it (REQ-011). Resolved at execution: the doc's shell section reads that `sh` is not a readiness input reported anywhere, which matches this module at execution HEAD, so no finding remains to report.

## Security considerations
- The authentication and bind-gate statements describe fail-closed behavior already implemented; the rewrite must not turn a refusal into a permissive statement.

## Rollback considerations
N/A: comment-only change; revert the file. It has no caller and no persisted effect.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_server.py`, `uv run mypy scripts/mcp_servers/shell/shell_server.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py tests/mcp_servers/shell/test_shell_server_endpoints.py -q`.
- `uv run python tools/check_docstrings.py` — no new violation, and the entry for this file is removed through the update path when the header becomes conforming.
- `uv run lint-imports` — 10 contracts kept, 0 broken.
- Full `rules/toolchain.md` sequence, including `uv run diff-cover` against the shell scope.

## Completion criteria
- The four comments state behavior with no plan row, requirement id, or acceptance id, the module docstring names only files that exist today, and the checker passes with the baseline entry resolved through its update path (REQ-001, REQ-012, AC-1, AC-2, AC-6).

## Out of Scope
- The unused `tool_name` parameter, which plan shellmcp001 owns.
- The audit-record field decisions, which plan shellmcp003 owns.
- The readiness derivation, which plan shellmcp005 owns.
- `docs/*.md`: this plan has no documentation target row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261210-140000 | Comment-only; the docstring header format change is part of the same rewrite. Executed at execution HEAD: 17 marked lines rewritten, `INV-04` kept, two clauses whose subject was a plan row rewritten to name the rule, the recorded decision dates removed per REQ-001, and the header rewritten to the accepted separator form. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261210-140000 | No test change; the gates read the module text. No test change; the gates read the module text, and the two test modules that import it pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261210-140000 | Coverage is omitted for this file, so diff coverage comes from the test modules that import it. Per-file gates clean: ruff, ruff format, mypy, `check_test_taxonomy.py` no findings, `lint-imports` 10 kept 0 broken, `bandit -r scripts/mcp_servers/shell/` unchanged, `check_docstrings.py` reports no new violation and this file's entry is gone; 362 passed for `tests/mcp_servers/shell` against the recorded 147. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261210-140000 | No `docs/*.md` row in this plan; a documentation finding is reported to its owning plan. No `docs/*.md` row; `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` was read for verification only and its finding is reported to the owner. Resolved at execution: the doc's shell section reads that `sh` is not a readiness input reported anywhere, which matches the source, so no finding remains. |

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
- **Requirement ID**: REQ-001, REQ-012
- **Source issue**: `issues/20261202-145120_shellmcp006_shell-test-docs-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-122723_shellmcp006_shell-test-docs-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-203741
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`
