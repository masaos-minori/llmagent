## Goal

Add a test that pins the `check_docs_content_policy` gate command including `--strict` and its match with the `rules/tool-gates.md` `Run` cell (`REQ-003`).

## Scope
**Release unit**: strict-gate-and-rules-row

- In scope: one new test function next to `test_manage_frontmatter_gate_command_is_valid_subcommand` (line 128 region).
- Out of scope: existing tests, the CI parity test.

## Assumptions

- Plan govdocs001 landed first, so the repository has no docs warning and the strict gate passes on the unchanged tree.
- Owner questions of the Issue are taken as the recommended options recorded in the Plan Assumptions (no governance-workflow parity test).
- The test module already imports `ROUTING_GATES` and defines `REPO_ROOT`; the new test uses both. Tests-first: run it before document 1 to see it fail.

## Design decisions

- Assert the exact argv tuple, so dropping the flag fails the test, and assert the gate's `display_command` appears in the rules file, so a rules/gate mismatch is named by this test as well as by the drift tests.

## Alternatives considered

- Calling `run_gate` on a temporary docs tree: rejected, it needs a repository fixture for no extra pinning; the manual run in the Validation plan covers behavior.

## Implementation
### Target file
`tests/tools/test_run_validation_gates.py`

### Procedure
1. Add the test below the `manage_frontmatter` test.
2. Run it before document 1 (expect failure), then after documents 1 and 3 (expect pass).

### Method
```python
def test_docs_content_policy_gate_runs_strict_like_ci() -> None:
    """CI runs this checker with --strict; a lenient local gate lets a warning reach master."""
    gate = next(g for g in ROUTING_GATES if g.name == "check_docs_content_policy")
    assert gate.command == (
        ("uv", "run", "python", "tools/check_docs_content_policy.py", "--strict"),
    )
    rules = (REPO_ROOT / "rules" / "tool-gates.md").read_text(encoding="utf-8")
    assert f"`{gate.display_command}`" in rules
```

### Details
- `REPO_ROOT` is defined at module level (line 50), so the test needs no new import.

## Compatibility considerations

Test only; no production code touched.

## Security considerations

N/A: no external input; a one-token command change, a test, and a table row.

## Rollback considerations

Revert the commit; the three documents of this Plan are reverted together so the drift check stays consistent.

## Validation plan

- `uv run pytest tests/tools/test_run_validation_gates.py -v`: the new test fails before document 1 and passes after documents 1 and 3.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy tests/tools/test_run_validation_gates.py`.

## Completion criteria

- AC-3 of the Plan holds.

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261218-094122_govdocs002_strict-docs-policy-gate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-152232_govdocs002_strict-docs-policy-gate.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-153031
- **Related target files**: `tests/tools/test_run_validation_gates.py`
