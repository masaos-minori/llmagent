## Goal

Make the `check_docs_content_policy` gate run the tool with `--strict`, the flag the CI workflow uses (`REQ-001`).

## Scope
**Release unit**: strict-gate-and-rules-row

- In scope: the `command` tuple of the `check_docs_content_policy` `Gate` (lines 156-162).
- Out of scope: other gates, the gate's name, mode, and patterns.

## Assumptions

- Plan govdocs001 landed first, so the repository has no docs warning and the strict gate passes on the unchanged tree.
- Owner questions of the Issue are taken as the recommended options recorded in the Plan Assumptions (no governance-workflow parity test).
- The checker id derives from the argv, so the id becomes `check_docs_content_policy:--strict`; the `rules/tool-gates.md` `Run` cell changes in the same unit (document 3).

## Design decisions

- Append the flag to the single argv tuple; do not add a second gate, so fast mode runs the tool once.

## Alternatives considered

- A separate strict gate beside the lenient one: rejected, it runs the same scan twice. Leaving the gate lenient: rejected, it is the gap the Issue reports.

## Implementation
### Target file
`tools/_validation_gate_defs.py`

### Procedure
1. In the `check_docs_content_policy` `Gate`, add `"--strict"` to the command tuple.
2. Do the same unit's other two documents before running the drift check.

### Method
Current:
```
command=(("uv", "run", "python", "tools/check_docs_content_policy.py"),),
```
New:
```
command=(("uv", "run", "python", "tools/check_docs_content_policy.py", "--strict"),),
```

### Details
- Only that tuple changes; the line may need re-wrapping by `uv run ruff format`.

## Compatibility considerations

The gate keeps its `name`, `source`, `mode`, and `patterns`; only the exit rule of the command changes. Until `rules/tool-gates.md` changes too, the drift check reports a mismatch, hence one release unit.

## Security considerations

N/A: no external input; a one-token command change, a test, and a table row.

## Rollback considerations

Revert the commit; the three documents of this Plan are reverted together so the drift check stays consistent.

## Validation plan

- `uv run pytest tests/tools/test_run_validation_gates.py -v` (after documents 2 and 3).
- `uv run ruff format` and `uv run ruff check` on the file; `uv run mypy tools/_validation_gate_defs.py`.
- `uv run python tools/run_validation_gates.py` reports `Pass` for `check_docs_content_policy` on the clean tree.

## Completion criteria

- AC-1 and AC-2 of the Plan hold for this file.

## Out of Scope

- Extending the CI parity test to the governance workflow; a pre-commit hook; the detector; fixing the current docs warning (Plan govdocs001, already implemented first).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-160106 | 20261218-160106 | Gate runs --strict; test pinned; rules row updated within the size baseline |
| 2 | Add or update tests per Validation plan | Completed | 20261218-160106 | 20261218-160106 | Gate runs --strict; test pinned; rules row updated within the size baseline |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-160106 | 20261218-160106 | Gate runs --strict; test pinned; rules row updated within the size baseline |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261218-160106 | 20261218-160106 | Gate runs --strict; test pinned; rules row updated within the size baseline |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261218-094122_govdocs002_strict-docs-policy-gate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-152232_govdocs002_strict-docs-policy-gate.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-153031
- **Related target files**: `tools/_validation_gate_defs.py`
