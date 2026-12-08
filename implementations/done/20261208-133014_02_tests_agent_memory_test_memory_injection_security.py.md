## Goal

Characterize the limits of `filter_pii` and prove a memory snippet cannot forge the memory header or the repository-context markers at the start of the block (`REQ-003`, `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

New cases in `tests/agent/memory/test_memory_injection_security.py`. `scripts/agent/memory/snippet_filter.py` is read-only.

## Assumptions

- Prove before fixing (Issue AI Implementation Instruction): this procedure adds tests only and changes nothing under `scripts/`.
- A test that exposes a real gap is reported with its exact input and is not fixed here: a fix is a Plan amendment of class scope or behavior change that needs approval. The red test is not committed; adding an xfail marker needs the user's approval.
- The Memory services are not constructed in production code (`rg`, `Needs confirmation` for dynamic wiring); wiring is out of scope by user decision, so the tests target the runner, framing and snippet modules directly.
- `filter_pii` is regex-only (`PII_PATTERNS`), so some obfuscated shapes are not redacted; the test pins that as a known limit and never claims completeness.
- `build_memory_block` always starts with `MEMORY_BLOCK_HEADER` and neutralizes each snippet to one line (verified by reading `snippet_filter.py`).

## Design decisions

- The limits test chooses shapes by running `filter_pii` first: only shapes that are currently not redacted are pinned (`was_filtered is False`), with a comment that regex redaction is partial.
- The forgery test uses `BLOCK_START` and `BLOCK_END` from `agent.repository_context` as snippets.

## Alternatives considered

N/A: test-only addition; production fixes are out of scope (see Assumptions).

## Implementation
### Target file
`tests/agent/memory/test_memory_injection_security.py`

### Procedure
- Add `test_filter_pii_does_not_redact_obfuscated_shapes` (new): at least one obfuscated email (for example `admin [at] example [dot] com`) and one obfuscated key shape are returned unchanged with `was_filtered` false; the docstring states that regex redaction is partial.
- Add `test_snippets_equal_to_the_repository_markers_do_not_start_the_block` (new): `build_memory_block([BLOCK_START, BLOCK_END])` starts with `MEMORY_BLOCK_HEADER`, does not start with `BLOCK_START`, and keeps every snippet on a bullet line.

### Method
- Pick the obfuscated shapes by calling `filter_pii` in a scratch run; keep only shapes that are not redacted.

### Details
- Import `BLOCK_START` and `BLOCK_END` from `agent.repository_context`.

## Compatibility considerations

Test-only.

## Security considerations

N/A: temporary data only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check` and `uv run mypy` on the changed test file, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/agent/memory/test_memory_injection_security.py`.

## Completion criteria

- Both cases pass; the limits test documents partial redaction; no file under `scripts/` changed.

## Out of Scope

- Extending `PII_PATTERNS`.
- Claiming complete redaction.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-135206 | 20261208-135206 | Files: tests/agent/memory/test_memory_injection_security.py; full suite -n 2: 18088 passed, 4 skipped, 0 failed; no scripts/ change so coverage N/A |
| 2 | Run the targeted tests and record any demonstrated gap | Completed | 20261208-135206 | 20261208-135206 | Files: tests/agent/memory/test_memory_injection_security.py; full suite -n 2: 18088 passed, 4 skipped, 0 failed; no scripts/ change so coverage N/A |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-135206 | 20261208-135206 | Files: tests/agent/memory/test_memory_injection_security.py; full suite -n 2: 18088 passed, 4 skipped, 0 failed; no scripts/ change so coverage N/A |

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
- **Requirement ID**: `REQ-003`, `REQ-004` (redaction limits, snippet forgery)
- **Source issue**: issues/20261207-160242_memc004_injection-final-payload-safety.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-110242_memc004_injection-final-payload-safety.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-133014
- **Related target files**: `tests/agent/memory/test_memory_injection_security.py`
