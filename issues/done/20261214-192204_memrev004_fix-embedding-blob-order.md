# The memory embedding packer omits the byte order its own docstring claims and the shared vector contract reads

## Priority
Medium

## Summary
`_floats_to_blob` in `scripts/agent/memory/mapper.py` documents that it packs a "little-endian IEEE-754 BLOB" but calls `struct.pack(f"{expected}f", ...)`, which uses the machine's native byte order because no byte-order character is given. Every other float32 vector writer and reader in `scripts/` states little-endian explicitly. Name the byte order (or reuse the shared packer) so the memory side cannot diverge from the validators that decode its blobs.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

- `scripts/agent/memory/mapper.py:23-44` `_floats_to_blob(values, expected_dim=None)`: docstring at `:24` "Pack float list to little-endian IEEE-754 BLOB for vec0 MATCH queries."; the return at `:44` is `struct.pack(f"{expected}f", *values)`. With no leading `<`, `>`, or `!`, `struct` uses the native byte order and standard alignment (`@`).
- Callers: `scripts/agent/memory/write_ops.py:129` (insert into `episodic_events_vec`) and `scripts/agent/memory/retriever.py:205` (the KNN query blob). Both use the same packer, so within one process the write side and the query side agree by construction.
- Decoders that assume little-endian:
  - `scripts/shared/vector_validation.py:100-125` `blob_violation()`, whose finite check at `:117` iterates `struct.unpack(f"<{expected_dims}f", blob)`. This is the shared contract `first_element_violation`/`validate_embedding_blob` (`db/store_protocols.py:37`) that `mapper.py:25-40` itself applies before packing, and that `db/store_impl.py:44-57` applies to every rag vector insert and search.
  - `scripts/db/session_consistency.py:158,172` `unpack_format = f"<{get_embedding_dims()}f"`, applied to `episodic_events_vec.embedding` rows, i.e. to blobs produced by `mapper.py:44`.
- Writers that state the order explicitly: `scripts/rag/utils.py:165` `struct.pack(f"<{len(values)}f", *values)`. Test fixtures that construct embedding blobs also use `<`: `tests/db/test_session_consistency.py:90`, `tests/db/test_rag_consistency.py:1394`, `tests/shared/test_vector_validation.py:79`, `tests/rag/test_rag_utils.py:51,58`.
- `scripts/agent/memory/mapper.py:44` is the only float32 vector packer in `scripts/` without a byte-order character (`rg -n "struct\.pack\(" scripts tests` output above).
- No memory test pins the byte layout: `rg -n "struct|endian|blob" tests/agent/memory/test_mapper.py` matches only the import at `:13` and the contract-class docstring at `:142`; `test_memory_retriever.py` and `test_memory_vec_session.py` contain no `struct` or `endian` match. The existing `TestFloatsToBlobContract` (`test_mapper.py:142-147`) asserts validation behavior, not byte layout.
- Update 2026-12-15: `memrev001` was decided as Option A (wire the layer), so once wired this packer writes blobs into the production `session.sqlite` on every episodic save, and the byte order becomes a persisted-format contract rather than a latent concern. The change stays byte-identical on x86-64.
- Not a current production defect: the deployment platform is x86-64 Linux, where the native order is little-endian, so `@` and `<` produce identical bytes today. The finding is a latent divergence and a false docstring claim, not an observed failure. `不明` what byte order `vec0` itself expects for its serialized vector argument; the repository never decodes a vec0-produced blob, only produces one.

## Problem
- The docstring states a property the code does not enforce. A reader who trusts `mapper.py:24` believes the format is fixed; the format actually follows the host.
- The two consumers of the memory blob (`shared/vector_validation.py:117` and `db/session_consistency.py:172`) hard-code `<`. On a big-endian host, `mapper.py:44` would produce byte-swapped floats that pass every length-based check in `blob_violation` (`:112-115` checks bytes, multiple-of-four, and `expected_dims * 4`) and would then be read as wrong values by the consistency scan's non-finite test and by any tool that repairs or exports `episodic_events_vec`.
- The memory packer is the one place in `scripts/` that does not follow the repository's own convention, so consistency reviews must re-derive that it happens to agree on x86.

## Reason for Change
- Correctness at the contract boundary: `shared/vector_validation.py` defines the BLOB contract, and the writer must state the same format the validator reads.
- Truth in docstrings: `check_docstrings` gates exist in this repository (`tools/check_docstrings.py` plus `tools/check_docstrings_baseline.txt`); a docstring that asserts a false property is worse than no claim.
- Portability: the project's stated target is Linux x86-64, but the blobs are persisted in `session.sqlite`, which is copied, backed up, and restored (`tests/integration/test_session_recovery.py`), and a blob written on one host can be validated on another.

## Implementation Intent
Make the byte order explicit at the single pack site:
- Change `mapper.py:44` to `struct.pack(f"<{expected}f", *values)` and keep the docstring, so the docstring and the format character agree.
- Prefer a shared helper over a per-package copy: `scripts/rag/utils.py:165` already implements the same packing, and `shared/vector_validation.py` already owns the decode side. If the repository wants one packer, put it beside the validator in `scripts/shared/vector_validation.py` and have both the rag and memory sides call it (`不明` whether that is the intended home; see Open questions).
- If the owner prefers to keep native order deliberately, change the docstring at `mapper.py:24` to say "native byte order" and record why the validator's `<` is safe, which the reviewer considers the weaker option because the validator side still hard-codes `<`.

## Target Files or Areas
- `scripts/agent/memory/mapper.py` (`:23-44`)
- `scripts/agent/memory/write_ops.py` (`:129`), `scripts/agent/memory/retriever.py` (`:205`) - call sites only, no expected change
- Candidate shared home: `scripts/shared/vector_validation.py` (next to `blob_violation` at `:100-125`)
- `tests/agent/memory/test_mapper.py` (`:142-147`)

## Required Changes
- Add the byte-order character at the pack site, or rewrite the docstring to describe native order and justify the validator's `<`.
- Add a test that pins the layout independently of the packer, for example asserting `_floats_to_blob([1.0, 2.0]) == struct.pack("<2f", 1.0, 2.0)` and that the result round-trips through `shared.vector_validation.blob_violation`'s unpack path.
- Keep the existing validation behavior unchanged: the `first_element_violation` call at `mapper.py:27-41` and its `ValueError` contract stay as they are (`memc002` hardened that path).

## Constraints
- Do not change the dimension source: `expected_dim` defaults to `db.store_protocols.get_embedding_dims()` (`mapper.py:22,29`), and `memory_embed_dim` is checked against it at startup (`startup_validation.py:169-181`). Keep that chain intact.
- Do not re-open the embedding validation contract settled by `memc002` (finite, boolean, and dimension checks) - this issue changes only the byte order and its documentation.
- A pack-format change must be provably byte-identical on the deployment platform, so no data migration or blob rewrite belongs to this issue; if the owner wants existing `session.sqlite` blobs re-verified, that is a separate operational step.
- `scripts/agent/memory/` must keep depending on `scripts/shared/` through the existing import-layer contract (`skills/DESIGN.md` Shared Vocabulary); do not introduce a `memory` to `rag` import to reuse `rag/utils.py`.

## Acceptance Criteria
- `rg -n "struct\.pack\(" scripts` shows every float32 vector packer with an explicit byte-order character.
- `mapper.py`'s docstring and its format character state the same byte order.
- A test asserts the byte layout against an independently packed expectation, so a future removal of the `<` fails the suite.
- `uv run pytest tests/agent/memory tests/shared tests/db/test_session_consistency.py -q`, `uv run ruff check .`, and `uv run mypy scripts` stay green, and `uv run python tools/check_docstrings.py` reports no new finding.

## Testing Expectations
- Add the layout test to `tests/agent/memory/test_mapper.py` before changing the packer, and confirm it passes unchanged on the current host; then mutate the packer back to native order and confirm the test still passes on x86 - which is exactly why the assertion must be written against an explicit `<` expectation rather than a host-relative round-trip.
- Confirm `tests/db/test_session_consistency.py:90` (`NON_FINITE_EMBEDDING`, built with `<f`) still detects the injected non-finite value after the change.
- Confirm `tests/agent/memory/test_memory_vec_session.py` and `tests/db/test_session_vector_mode.py` stay green, since they exercise the episodic vector table end to end.

## Documentation Impact
- No `docs/` change is required if the packer becomes explicitly little-endian, because the documents describe the vector index (`episodic_events_vec`) without naming a byte order. If the shared-helper option is chosen, add one line to `docs/23_agent/agent_11_03_memory-module-reference.md` (mapper responsibility line) or `docs/90_deployment`-level data-layer notes naming the format.
- Applies under the `docs/00_index.md` task-scope mapping for the memory module reference only in the helper-relocation case.

## Out of Scope
- The embedding validation rules and their error kinds (`memc002`, settled).
- `memory_embed_dim` and the store dimension constant relationship (`memrev002`).
- RAG-side embedding packing (`scripts/rag/utils.py`), which is already explicit.
- Any rewrite or migration of blobs already stored in `session.sqlite`.
- Whether `vec0`'s own serialization format is little-endian, which the repository never verifies.

## Dependencies
- The fix is valid regardless of the wiring decision, but with `memrev001` decided as Option A (2026-12-15) it should land before that construction site ships, so the first production blob is written with an explicit byte order. Independent of `memrev002` and `memrev003`.
- If `memrev009` (module consolidation) moves `mapper.py`, land this change first so the layout test does not have to be relocated in the same commit.
- Shares `scripts/shared/vector_validation.py` with no other open issue in this batch, so the helper-relocation option has no ordering constraint.

## Unresolved Questions
- Whether `shared/vector_validation.py` is the intended home for a packer, or whether packing stays per-package: `不明`. The validator module currently owns only the check side.
- What byte order `vec0` expects for its serialized vector argument: `不明`. The repository only produces blobs for `vec0` and never decodes vec0's own output, so no test pins the extension's expectation.
- Whether existing production `session.sqlite` files should be re-validated after the change: `不明`. The change is byte-identical on x86-64, so a re-validation would be a defensive operational step rather than a repair.

## AI Implementation Instruction
Change one line (`mapper.py:44`) and add one test; do not restructure `mapper.py`. Write the test first with an explicit `struct.pack("<...")` expectation, confirm it passes, then apply the format character. After the change, run `rg -n "struct\.pack\(" scripts tests` and confirm no float32 vector packer is left without a byte-order character. If the owner asks for the shared helper instead, move the packing into `scripts/shared/vector_validation.py`, keep `memory/mapper.py`'s public signature, and update `rag/utils.py` to call the shared helper in a separate commit.

## Traceability
- Finding: writer/reader byte-order inconsistency with a false docstring claim.
- Evidence: `scripts/agent/memory/mapper.py:24,44`; `scripts/shared/vector_validation.py:100-125`; `scripts/db/session_consistency.py:158,172`; `scripts/rag/utils.py:165`; `scripts/agent/memory/write_ops.py:129`; `scripts/agent/memory/retriever.py:205`; `tests/db/test_session_consistency.py:90`; `tests/agent/memory/test_mapper.py:142-147`.
- Related done work: `memc001` (vector optional, SQLite invariants), `memc002` (embedding validation contract).
- Related open issues: `memrev009`.
