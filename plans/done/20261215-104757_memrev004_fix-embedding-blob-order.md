## Goal
- Make the byte order of the episodic embedding BLOB explicit by packing with `<` in `_floats_to_blob`, so the code matches its docstring and the shared vector validator before the wired layer writes its first production blob, and pin the layout with a test.

## Priority
Medium

## Scope
- **In-Scope**: change the pack format in `scripts/agent/memory/mapper.py` to `<{expected}f`; add a layout test to `tests/agent/memory/test_mapper.py`.
- **Out-of-Scope**: a shared packer in `scripts/shared/vector_validation.py`, `scripts/rag/utils.py`, the embedding validation contract, `memory_embed_dim`, any rewrite of stored blobs, and what byte order `vec0` itself expects.
- **Dependencies**: Sequencing-only: per the owner's decision to wire the layer (`memrev001`, Option A, 2026-12-15) this change should land before the construction site ships, so the first production blob is written with an explicit order; it should also land before the module-merge Issue (`memrev009`) moves `mapper.py`. It is independent of the other memrev Issues and of the SQL-constants Issue (`memrev007`), which edits `write_ops.py`, not `mapper.py`. No blocking dependency.

## Background
`_floats_to_blob` documents a little-endian IEEE-754 BLOB but calls `struct.pack(f"{expected}f", *values)` (`scripts/agent/memory/mapper.py:44`), which uses native byte order. Every other float32 packer in `scripts/` and the shared decoders use `<` (`scripts/rag/utils.py:165`, `scripts/shared/vector_validation.py:117`, `scripts/db/session_consistency.py:158,172`). Its callers are `write_ops.py:129` and `retriever.py:205`.

## Problem
The docstring states a property the code does not enforce. On the deployment platform (x86-64 Linux) native and little-endian are identical, so there is no production defect today; the wired layer now makes the byte order a persisted-format contract of `session.sqlite`. Verification against the tree corrected the Issue in two small ways: the existing test class is `TestFloatsToBlob` (not `TestFloatsToBlobContract`) and it asserts validation behavior only; and `rg -n "struct\.pack\(" scripts tests` confirms `mapper.py:44` is the only float32 packer without a byte-order character (the other hits are `>I` length headers in `tests/audit_store` and `<` test fixtures).

## Reason for Change
Correctness at the contract boundary and truth in the docstring, cheaply, before the first production write.

## Implementation Intent
Change one format string and add one test whose expectation is an explicit `struct.pack("<{n}f", ...)`, written first. Do not restructure `mapper.py`.

## Requirements
- `REQ-001`: `_floats_to_blob` packs with an explicit little-endian format (`<{expected}f`), leaving the validation call, the `ValueError` contract, and the dimension source unchanged.
- `REQ-002`: A test asserts the exact bytes against an independently packed `struct.pack("<Nf", ...)` expectation and that the shared decoder path reads the values back, so removing the `<` is detectable independent of the host.
- `REQ-003`: The change is byte-identical on x86-64: no stored blob needs rewriting, and `tests/db/test_session_consistency.py` (non-finite detection) and the episodic vector tests stay green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/memory/test_mapper.py` | Modify | Add the layout test to `TestFloatsToBlob` before changing the packer | REQ-002, REQ-003; AC-2 | `tests/agent/memory/test_mapper.py:141-170` holds `TestFloatsToBlob`, which asserts validation behavior only; no test pins byte layout (checked in Step 3) | itself | Verified |
| `scripts/agent/memory/mapper.py` | Modify | Change the pack format to `<{expected}f` | REQ-001, REQ-003; AC-1, AC-3 | `scripts/agent/memory/mapper.py:44` is `struct.pack(f"{expected}f", *values)`; the docstring at `:24` claims little-endian (checked in Step 3) | `tests/agent/memory/test_mapper.py`, `tests/agent/memory/test_memory_vec_session.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/vector_validation.py` | `blob_violation` decodes with `<` (`:100-125`), the contract the writer must match | REQ-001 |
| `scripts/db/session_consistency.py` | Decodes `episodic_events_vec` rows with `<` (`:158,172`) | REQ-003 |
| `scripts/rag/utils.py` | The existing explicit `<` packer (`:165`) that sets the convention | REQ-001 |
| `scripts/agent/memory/write_ops.py` | Call site at `:129`, no change expected | REQ-003 |
| `scripts/agent/memory/retriever.py` | Call site at `:205`, no change expected | REQ-003 |
| `tests/db/test_session_consistency.py` | `NON_FINITE_EMBEDDING` (`:90`) must still be detected after the change | REQ-003 |

## Acceptance Criteria
- AC-1: `rg -n "struct\.pack\(" scripts` shows every float32 vector packer with an explicit byte-order character, and `mapper.py`'s docstring and format character state the same order (REQ-001).
- AC-2: the new layout test passes before the source change and still passes after it, and fails if the `<` is removed on a big-endian expectation check (REQ-002).
- AC-3: `uv run pytest tests/agent/memory tests/shared tests/db/test_session_consistency.py tests/db/test_session_vector_mode.py -q`, `uv run ruff check scripts tests`, `uv run mypy scripts`, and `uv run python tools/check_docstrings.py` pass with no new finding (REQ-003).

## Tests
- Write first: `_floats_to_blob([1.0, 2.0], expected_dim=2) == struct.pack("<2f", 1.0, 2.0)` and `struct.unpack("<2f", blob) == (1.0, 2.0)`; confirm it passes on the current host (x86-64, native equals little-endian) (REQ-002).
- Because native equals `<` on this host, the test cannot fail on x86 when the `<` is removed; its value is the explicit expectation, and the Plan records that limitation rather than claiming a host-independent failure (REQ-002).
- Regression: `tests/agent/memory/test_memory_vec_session.py`, `tests/db/test_session_vector_mode.py`, and `tests/db/test_session_consistency.py` run unchanged (REQ-003).

## Documentation Impact
N/A: no document names a byte order for the vector index; the helper stays in `mapper.py`, so no module-reference line changes (REQ-001).

## Assumptions
- On the x86-64 Linux deployment the change is byte-identical; no data migration or blob rewrite is needed and none is in scope.
- A shared packer is not introduced: the Issue's instruction is one line and one test, and `memory` must not import from `rag`.
- Overlap: none with another Frozen Plan on these files at planning time; the module-merge Issue (`memrev009`) later moves `mapper.py`, so this lands first.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | What byte order `vec0` expects for its serialized vector argument | The repository only produces blobs for `vec0` and never decodes its output; no test pins the extension's expectation | Out of scope; the writer matches the repository's own validators (`<`), which is the stated contract | False |
| UNK-02 | Whether production `session.sqlite` files should be re-validated after the change | The change is byte-identical on x86-64 | Optional operational step; not part of this Plan | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/memory/test_mapper.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/mapper.py` | Modify | Medium | 3 | High (92% single author) | not applicable (rsynced) |

## Design
Path A (2 files, no public interface or schema change). Evidence from Step 3: `_floats_to_blob` has two production callers (`write_ops.py:129`, `retriever.py:205`) and one re-export (`memory/__init__.py:30`); both callers use the same packer, so writer and query stay consistent. The import contract is untouched.

Validation quality baseline (HEAD `24eb0ee2f`, 2026-12-15): `radon cc -s` `_floats_to_blob` A (4); `vulture --min-confidence 80` exit 0 with the target scanned; `bandit` reports no issue for the target. diff-cover: one changed executable line covered by `TestFloatsToBlob`; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Pin the layout**
   - [ ] Add the layout test and run it green on the current packer (REQ-002; `tests/agent/memory/test_mapper.py`)
2. **Phase 2: Make the byte order explicit**
   - [ ] Change the format string to `<{expected}f` and re-run the memory, shared, and consistency tests (REQ-001, REQ-003; `scripts/agent/memory/mapper.py`)
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the validation plan; the change is rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-003; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/mapper.py` | Unit | `uv run pytest tests/agent/memory/test_mapper.py tests/agent/memory/test_memory_vec_session.py` | Pass before and after |
| `scripts/` | Cross-package | `uv run pytest tests/shared tests/db/test_session_consistency.py tests/db/test_session_vector_mode.py` | Pass; non-finite detection unchanged |
| `scripts/` | Static | `uv run ruff check scripts tests`; `uv run mypy scripts`; `uv run python tools/check_docstrings.py` | No new finding |
| repository | Claim sweep | `rg -n "struct\.pack\(" scripts` | Every float32 packer has an explicit order |

## Risks
- **Risk**: the test cannot fail on x86 when `<` is removed → **Mitigation**: stated limitation; the assertion is against an explicit `<` expectation and the shared decoder, which is what a future big-endian port would break.
- **Risk**: stored blobs differ → **Mitigation**: identical bytes on x86-64 (native little-endian); no rewrite needed.
- **Risk**: the layer's wiring lands first and writes native-order blobs → **Mitigation**: sequencing note in Dependencies.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: add the layout test (row 1) | Completed | — | 20261215-123019 |  |
| 2 | Phase 2: pack with `<` (row 2) | Completed | — | 20261215-123019 |  |
| 3 | Phase 3: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-111949_02_scripts_agent_memory_mapper.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-192204_memrev004_fix-embedding-blob-order.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-104757
- **Evidence revision**: 24eb0ee2fb90f9d7fd0da9dc815989fc9815bf6c
- **Related target files**: `tests/agent/memory/test_mapper.py`, `scripts/agent/memory/mapper.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Required Changes and Testing Expectations | `tests/agent/memory/test_mapper.py` | 1 | AC-2 | `tests/agent/memory/test_mapper.py` | Explicit in issue |
| REQ-003 | Issue Constraints | `tests/agent/memory/test_mapper.py` | 1 | AC-2 | `tests/agent/memory/test_mapper.py` | Explicit in issue |
| REQ-001 | Issue Implementation Intent; `mapper.py:44` | `scripts/agent/memory/mapper.py` | 2 | AC-1, AC-3 | `tests/agent/memory/test_mapper.py`, `tests/agent/memory/test_memory_vec_session.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints | `scripts/agent/memory/mapper.py` | 2 | AC-1, AC-3 | `tests/agent/memory/test_mapper.py`, `tests/agent/memory/test_memory_vec_session.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-111949 -->
