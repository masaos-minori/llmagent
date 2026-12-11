## Goal
Create the fixtures that pin the spec generator before it exists (`REQ-001`, `REQ-002`, `REQ-003`).

## Scope
**Release unit**: spec-generator

## Assumptions
- The precedent `tests/tools/test_generate_issue_batch.py` shows the style: build a spec string, call the module's `main`, and assert on written files and exit codes.
- The generator is imported as `tools.generate_procedures_from_spec`; the fixtures fail (import error) before seq 02.
- Fixtures build a throwaway repository root under `tmp_path` with a frozen Plan of two rows and the template; the tool is invoked with explicit `--plan` and a `--root` override (the tool accepts `--root`, default the repository; the tool builds output paths under `<root>/implementations`, so the fixture needs no monkeypatch of `generate_workitem`; the Plan text carries a `Source issue` line).

## Design decisions
- One fixture builds the Plan text with `## Implementation Target Files` (Frozen) and a Traceability section; helpers build a spec of N blocks.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tests/tools/test_generate_procedures_from_spec.py` (new)

### Procedure
1. Create the module with the imports and the Plan/spec helpers.
2. Add the tests below.
3. Run it; before seq 02 it fails on import.

### Method
- Writes N documents named `{timestamp}_{seq}_{slug}.md` with the Plan's pass timestamp.
- Fills `Source plan`, `Source issue`, `Generated at`, `Related target files`; body text unchanged.
- Refuses: unknown seq, path not equal to the row, duplicate seq, existing output path; nothing is written.
- `--dry-run` prints paths and writes nothing.
- Runs the structure and stale checkers over the created files and exits 1 on a finding.

### Details
- New helpers and tests are all new: `_plan_text` (new), `_spec` (new), `test_writes_one_document_per_block_with_the_pass_timestamp` (new), `test_traceability_fields_come_from_the_plan` (new), `test_unknown_seq_or_path_is_refused_and_nothing_is_written` (new), `test_existing_output_path_is_refused` (new), `test_dry_run_writes_nothing` (new), `test_checker_findings_give_exit_1` (new).

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_generate_procedures_from_spec.py -q`; fails before seq 02, passes after; `uv run ruff format` and `uv run ruff check` on the file.

## Completion criteria
- The module has the six tests and passes after seq 02 (`REQ-001`, `REQ-002`, `REQ-003`).

## Out of Scope
- Editing other tests or the tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module with the helpers and the six tests | Completed | 20261211-125521 | 20261211-125521 | Implemented and validated in batch; full suite 19137 passed, 1 unrelated failure (tests/audit_store test_maintenance_cli, outside scope) |
| 2 | Run it before seq 02 and confirm the import failure | Completed | 20261211-125521 | 20261211-125521 |  |
| 3 | Run ruff format and ruff check | Completed | 20261211-125521 | 20261211-125521 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261211-104224_procspec001_spec-driven-procedures.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105649_procspec001_spec-driven-procedures.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-111509
- **Related target files**: `tests/tools/test_generate_procedures_from_spec.py`
