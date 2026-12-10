## Goal

- Pin the CLI contract that `main(["--check", "--type", "rag"])` exits 2 and names `rag` in stderr, with no traceback (REQ-001), by a test that fails without the guard (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one added test in `tests/tools/test_tool_cli_convention.py`.
- Out of scope: the guard itself, which is `implementations/20261210-191817_01_tools_generate_reference_table.py.md`; the existing `--help` and unknown-flag tests of the module.

## Assumptions

- Re-verified in this cycle (Step 3a): `test_generate_reference_table_requires_type` at `:78-85` is the pattern to follow (`pytest.raises(SystemExit)` plus `capsys`), and `generate_reference_table` is already imported at the top of the module, so no new import is needed.
- The test asserts exit 2 through `SystemExit` because `parser.error` is the mechanism the guard uses; argparse's usage error is the same exit code the module already pins for `main([])`.

## Design decisions

- Assert both the exit code and that stderr names the domain, so a generic "no contract manifests" message without the domain name fails the pin (REQ-001 names the domain in the message).

## Alternatives considered

- `N/A: single test, no design decision of its own.`

## Implementation
### Target file
`tests/tools/test_tool_cli_convention.py`

### Procedure

1. Add a test that calls `generate_reference_table.main(["--check", "--type", "rag"])` inside `pytest.raises(SystemExit)`, asserts `excinfo.value.code == 2`, and asserts `"rag"` appears in `capsys.readouterr().err`.

### Method

- One test method with the `capsys: pytest.CaptureFixture[str]` argument, placed next to `test_generate_reference_table_requires_type` so the tool's CLI pins stay together.

### Details

- Name the test for the combination it pins (`--check` with an unmanifested domain).
- No fixture or synthetic repo is needed: the guard runs before `_run_check`, so the test never touches `docs/` or `registry/manifests/`.

## Compatibility considerations

- The module's existing pins are unchanged; `main([])` still exits 2 for the missing `--type`.

## Security considerations

- `N/A: test-only change.`

## Rollback considerations

- `N/A: revert the commit.`

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Targeted module | `uv run pytest tests/tools/test_tool_cli_convention.py -q` | all pass, the new test included |
| Mutation | remove the guard in `main`, run the new test | fails with `KeyError: 'rag'` and exit 1, then restore |
| Gates | `uv run python tools/run_validation_gates.py --full` | pass |

## Completion criteria

- The test fails before the guard exists and passes after it (AC-5), and `--check --type rag` exits 2 with `rag` named in stderr (AC-1).

## Out of Scope

- `tools/generate_reference_table.py` is not modified by this document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the CLI exit-2 pin for `--check --type rag` | Pending | — | — | |
| 2 | Run the module tests, the mutation check, and the gates | Pending | — | — | |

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
- **Requirement ID**: `REQ-001` (parser rejection names the domain and exits 2), `REQ-004` (behavior pinned by a test that fails without the fix)
- **Source issue**: issues/20261210-070304_ci002_reference-table-check-type-rag-keyerror.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-092043_ci002_reference-table-check-type-rag-keyerror.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-191817
- **Related target files**: `tests/tools/test_tool_cli_convention.py`
