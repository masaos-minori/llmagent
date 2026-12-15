## Goal
Pack the episodic embedding BLOB with an explicit little-endian format (`REQ-001`), pinned by a layout test written first (`REQ-002`), with no data change on x86-64 (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the format string at the end of `_floats_to_blob` and the companion layout test. Not in scope: the validation call, the dimension source, a shared packer, `rag/utils.py`.

## Assumptions
- Owner decision of 2026-12-15 wires the layer, so this lands before the construction site ships; byte-identical on x86-64, no migration (Plan Assumptions).
- Native and little-endian are identical on this host, so the new test cannot fail on x86 when the `<` is removed; its value is the explicit expectation and the shared decoder round trip (Plan Tests).

## Design decisions
- One format change only; keep the docstring, which already claims little-endian.
- The test expectation is an independent `struct.pack("<2f", ...)`, not a call to the packer.

## Alternatives considered
A shared helper in `shared/vector_validation.py` was rejected: the Issue asks for one line and one test, and `memory` must not import from `rag`.

## Implementation
### Target file
`scripts/agent/memory/mapper.py`

### Procedure
1. In the companion test class `TestFloatsToBlob`, add a test asserting `_floats_to_blob([1.0, 2.0], expected_dim=2) == struct.pack("<2f", 1.0, 2.0)` and that `struct.unpack("<2f", blob)` returns the input; run it green. 2. In `mapper.py` change `struct.pack(f"{expected}f", *values)` to `struct.pack(f"<{expected}f", *values)`. 3. Re-run the memory, shared, and consistency tests.

### Method
Do not restructure `mapper.py`; leave `first_element_violation` and the `ValueError` contract unchanged.

### Details
After the edit `rg -n "struct\.pack\(" scripts` must show every float32 packer with an explicit byte-order character. Callers `write_ops.py:129` and `retriever.py:205` need no change.

### Companion test files
- `tests/agent/memory/test_mapper.py`
  - Procedure: Add the explicit-layout test to `TestFloatsToBlob`.
  - Validation: `uv run pytest tests/agent/memory/test_mapper.py` passes before and after the source change.

## Compatibility considerations
N/A: byte-identical on the deployment platform; stored blobs are unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory/test_mapper.py tests/agent/memory/test_memory_vec_session.py`
- `uv run pytest tests/shared tests/db/test_session_consistency.py tests/db/test_session_vector_mode.py`
- `uv run ruff check scripts tests`, `uv run mypy scripts`, `uv run python tools/check_docstrings.py`

## Completion criteria
- The packer uses `<` and every float32 packer in `scripts/` has an explicit order (`REQ-001`).
- The layout test passes before and after the change (`REQ-002`).
- The consistency and vector tests pass unchanged (`REQ-003`).

## Out of Scope
- A shared packer, `vec0` byte-order verification, and any blob rewrite.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the layout test to `TestFloatsToBlob` and run it green (companion test file) | Completed | 20261215-122252 | 20261215-122301 | Step2 stale check clean; Files: tests/agent/memory/test_mapper.py, scripts/agent/memory/mapper.py |
| 2 | Change the format string in `scripts/agent/memory/mapper.py` | Completed | — | 20261215-122301 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-122301 | 20261215-123008 | ruff, mypy, lint-imports, bandit, check_docstrings, gates clean; targeted 2121 passed; full suite 19717 passed, diff-cover 100% |
| 4 | Update documentation: N/A | Completed | 20261215-123008 | 20261215-123008 | N/A: no docs/00_index.md task-scope mapping for the changed files |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003` (explicit byte order)
- **Source issue**: issues/20261214-192204_memrev004_fix-embedding-blob-order.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-104757_memrev004_fix-embedding-blob-order.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-111949
- **Related target files**: `scripts/agent/memory/mapper.py`, `tests/agent/memory/test_mapper.py`
