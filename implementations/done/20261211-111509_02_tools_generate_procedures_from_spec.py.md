## Goal
Create the spec-driven generator: validate a whole spec against the Plan, then write the procedures (`REQ-001`, `REQ-002`, `REQ-003`).

## Scope
**Release unit**: spec-generator

## Assumptions
- `generate_issue_batch.py` is the style precedent (spec parsing, whole-spec validation, one clock read, `--dry-run`, post-write checker run).
- Reusable helpers: `tools.generate_workitem` provides `GenerationError`, `check_collision`, `find_or_record_pass_timestamp`, `implementation_procedure_output_path`, `extract_target_file_rows`; `tools._workitem_fields` provides `source_issue`; `tools._atomic_write` provides `atomic_write_text` and `add_dry_run_argument`; `tools._inprocess_checks.run_checker` runs the two checkers (all verified in Step 3a).
- Spec block delimiter: `<!-- procedure: {seq} {target_file_path} -->` followed by the document until the next delimiter.
- Companion test rows have no document; the generator checks seq and path of each block against the Plan rows and reports rows with no block as a note, leaving completeness to `finalize_procedures.py` (UNK-02 resolved: the companion rule is not reimplemented).
- `implementation_procedure_output_path` joins the module constant `IMPLEMENTATIONS_DIR`, not `--root` (verified in Step 3a; `generate_repeated_procedures.py` has the same property and its tests monkeypatch the constant). This tool therefore builds each output path as `root / "implementations" / <that path>.name`, so `--root` is honored without a monkeypatch.
- `find_or_record_pass_timestamp(plan, stamp, dry_run)` appends a marker to the Plan; a refused spec must not leave one, so the tool calls it once with `dry_run=True` to read the timestamp for validation and again with the real `--dry-run` value only after validation and collision checks pass (the order `generate_repeated_procedures.py` uses).
- A Plan without a usable `Source issue` (`source_issue` returns `None`) is a validation error (exit 2).
- Sequencing: the toolwf001 procedures 05 and 06 edit `tests/tools/test_finalize_procedures.py` and `tools/finalize_procedures.py` (a different function).

## Design decisions
- Module layout mirrors `generate_issue_batch.py`: `parse_spec`, `validate_blocks` (new), `render_document`, `main`.
- Rewrite only the four Traceability bullets; the body stays verbatim.
- Exit codes: 0 success; 1 a checker reported findings; 2 usage, validation, collision, or write error.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tools/generate_procedures_from_spec.py` (new)

### Procedure
1. Create the module with the docstring (spec format, usage, exit codes) and the imports above.
2. Implement `parse_spec(text)` returning blocks of (seq, path, body); a text before the first delimiter or an empty body is an error.
3. Implement `validate_blocks(blocks, rows)` checking each block's seq and path against `extract_target_file_rows` order (1-indexed, zero-padded) and rejecting duplicates; print a note for rows without a block.
4. Implement `render_document(block, plan_path, source_issue, timestamp)` replacing the four bullets.
5. In `main(argv)`: parse `SPEC`, `--plan`, `--root`, and the dry-run argument; read the Plan; validate; read the pass timestamp with `find_or_record_pass_timestamp(plan, stamp, True)`; build every output path under `root / "implementations"` and check collisions (`check_collision`, which also covers `done/`) for all of them before any write; only then call `find_or_record_pass_timestamp(plan, stamp, args.dry_run)`; on `--dry-run` print the paths and write nothing; write atomically; run `check_workitem_structure.py --file` and `detect_stale_references.py` through `run_checker(root, ...)` over the created files (repository-relative paths) and print their output; return the exit code (1 when a checker exits non-zero).
6. Add the `__main__` guard.

### Method
- Keep functions under 25 lines; no shell, no network.

### Details
- New module and symbols: `parse_spec` (new), `validate_blocks` (new), `render_document` (new), `main` (new). Size target under 12 KB.
- Follow `routing.md` "Adding a new tool": ruff format and check, mypy on the file, bandit, a smoke run on a copy of a live Plan's spec.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_generate_procedures_from_spec.py -q`; mutation check: remove the whole-spec validation and confirm the refusal test fails; `uv run ruff format`, `uv run ruff check`, `uv run mypy tools/generate_procedures_from_spec.py`, `uv run bandit tools/generate_procedures_from_spec.py`; smoke run on a spec for a copy of a frozen Plan; `uv run python tools/check_tool_descriptions_sync.py` after seq 05.

## Completion criteria
- The tool writes N valid documents from one spec, refuses invalid input without writing, supports `--dry-run`, and runs the two checkers (`REQ-001`, `REQ-002`, `REQ-003`).

## Out of Scope
- Writing procedure content; changing `generate_workitem.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module skeleton, `parse_spec`, and `validate_blocks` (new) | Completed | 20261211-125521 | 20261211-125521 | Implemented and validated in batch; full suite 19137 passed, 1 unrelated failure (tests/audit_store test_maintenance_cli, outside scope) |
| 2 | Implement `render_document` and `main` with the pass timestamp and collision preflight | Completed | 20261211-125521 | 20261211-125521 |  |
| 3 | Run the tests and the mutation check | Completed | 20261211-125521 | 20261211-125521 |  |
| 4 | Run ruff, mypy, bandit, and the smoke run | Completed | 20261211-125521 | 20261211-125521 |  |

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
- **Related target files**: `tools/generate_procedures_from_spec.py`
