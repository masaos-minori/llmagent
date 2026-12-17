# Derive the mdq doc_id and index_state key in one place instead of five

## Priority
Medium

## Summary
The mdq indexer's two storage-identity rules - `doc_id = sha256(str(path)).hexdigest()` and `index_state.key = "mtime:" + str(path)` - are re-implemented at every site that needs them: three doc_id derivations, three key constructions, and two key parses. `tests/mcp_servers/mdq/test_index_delete.py` is a characterization test written "before refactoring" that locks both rules, so the unification can be verified against existing tests. Extract one helper per rule and make the seven sites call it.

## Background
The doc_id rule, three copies in production code (`rg -n "sha256" scripts/mcp_servers/mdq`):

```python
# scripts/mcp_servers/mdq/index_write.py:76  (write_document_chunks)
    doc_id = hashlib.sha256(str(path).encode()).hexdigest()

# scripts/mcp_servers/mdq/indexer.py:119  (_write_decided_file)
    doc_id = hashlib.sha256(str(decision.path).encode()).hexdigest()

# scripts/mcp_servers/mdq/index_delete.py:26  (delete_file_from_index)
    path_str = str(path)
    doc_id = hashlib.sha256(path_str.encode()).hexdigest()
```

The same rule is derived a fourth time inside a test: `tests/mcp_servers/mdq/test_mdq_foreign_keys.py:19,76` (`from hashlib import sha256`, `doc_id = sha256(str(path).encode()).hexdigest()`).

The `mtime:` state-key rule, three constructions:

```python
# scripts/mcp_servers/mdq/index_delete.py:30-33
    conn.execute(
        "DELETE FROM index_state WHERE key = ?",
        (f"mtime:{path_str}",),
    )

# scripts/mcp_servers/mdq/index_decision.py:183  (record_state branch)
        state_key = f"mtime:{path}"

# scripts/mcp_servers/mdq/index_decision.py:186  (no-record branch)
        state_key = f"mtime:{str(path)}"
```

and two parses that hard-code the prefix length:

```python
# scripts/mcp_servers/mdq/index_state.py:38-41  (is_stale_index_key)
    if not path_str_key.startswith("mtime:"):
        return False
    file_path = path_str_key[6:]

# scripts/mcp_servers/mdq/indexer.py:343  (_delete_stale_entries)
            delete_file_from_index(service, conn, Path(path_str_key[6:]))
```

The tests re-express the key in 12 places (`rg -n "mtime:" tests/mcp_servers/mdq`, e.g. `test_index_delete.py:126,172,199-200,217,236`, `test_mdq_incremental_refresh.py:424,491,625,635,986,1181`, `test_mdq_index_state_consistency.py:54`, `test_mdq_index_serialization.py:209`, `test_mdq_transaction_atomicity.py:94`). `test_index_delete.py:1-15` is a characterization test whose header states the rules it locks:

> "Locks current behavior of delete_file_from_index() before refactoring:
> - chunks/documents rows are removed by doc_id = sha256(str(path)).hexdigest()
> - index_state rows are removed by the exact canonical key `mtime:<path>` (REQ-003), so a key that is a literal prefix of another key does not sweep up the longer key"

It runs under `pytestmark = pytest.mark.characterization` (`:30`).

Why the two rules are load-bearing rather than incidental:

- `documents.doc_id` is the primary key and `chunks.doc_id` is `TEXT NOT NULL REFERENCES documents(doc_id) ON DELETE CASCADE` (`scripts/shared/mdq_schema.py`, `_DOCUMENTS_DDL` and `_CHUNKS_DDL`). A doc_id that disagrees between the writer and the deleter leaves orphan chunks, which `mdq_models.py:656` (`NOT EXISTS (SELECT 1 FROM documents WHERE documents.doc_id = chunks.doc_id)`) then counts as `inconsistent`. `indexer.py:119` computes the doc_id a second time - separately from the identical computation inside `write_document_chunks` at `index_write.py:76` - purely to run the postcondition counts (`_postconditions_ok()`, `indexer.py:78-108`). So the write path depends on the two copies agreeing, with no compile-time or test-time link between them.
- The `mtime:` prefix is the discriminator between "this `index_state` row is a file record" and "this row is something else": `index_state.py:36-37` states "Keys that are not `mtime:` entries are not file records and never match", and `test_index_delete.py:199-200,217,236` lock prefix-collision behavior (`mtime:<path>.bak` must not be swept when deleting `mtime:<path>`).
- `documents.source_path` and `chunks.source_path` both exist (`shared/mdq_schema.py`), and the delete path recovers the path from the key (`Path(path_str_key[6:])`) rather than reading `documents.source_path`, so the key format is also the path-transport mechanism of the stale-delete flow (`indexer.py:340-346`).

Existing module boundaries that constrain where a helper may live:

- `index_write.py:4-7` - "Mirrors `index_delete.py`: both are statement executors that never begin or commit a transaction ... The caller (`mcp_servers.mdq.indexer`) owns the connection and the transaction (REQ-001)." `index_write.py:29-49` already owns two hash *definitions* - `generate_chunk_id()` and `compute_source_content_hash()` - and `index_decision.py:26,53` imports the latter across module lines, with the docstring noting it is "a hash definition, not a statement executor". So `index_write.py` is already the package's home for a shared hash rule.
- `index_state.py:4-11` - "this module owns only the read side of what was recorded and the key decision, and writes nothing", "Dependency direction: index_state -> none at runtime". The key parse is already in this module.
- `index_delete.py:3-8` - "File deletion logic for mdq indexer. Dependency direction: index_delete -> models." The module is 1029 B.
- `.importlinter` has no mdq-internal contract (`rg -n "mdq" .importlinter` yields only `agent-no-mdq`, `mdq-no-rag`, `rag_pipeline-no-mdq`), so a new `mdq`-internal import edge is legal but must be written into each edited module's `Dependency direction:` line, which is the documented convention in this package.
Sizes (bytes): `index_write.py` 5857, `index_state.py` 2155, `index_delete.py` 1029, `index_decision.py` 18723, `indexer.py` 21241, `shared/mdq_schema.py` 4065. All are far below the 32768 B gate (`tools/check_module_size.py:43`), and none of them appears in `tools/check_module_size_baseline.txt` (0 bytes).
(Explicit in code, Confidence: High.)

## Problem
Both rules are correct today because seven hand-written copies happen to agree, and nothing keeps them agreeing. `str(path)` versus `path` inside an f-string is already the visible seam: `index_decision.py:183` writes `f"mtime:{path}"` while `:186` writes `f"mtime:{str(path)}"`. They produce the same string for a `Path`, so today the difference is invisible; the day the key rule becomes "the canonicalized path" (`Path.resolve().as_posix()`, which `index_write.py:78` already uses for `normalized_path`), the two branches become two different keys for the same file. Then `index_decision.py:183` records state that `index_state.py:38-41` and `indexer.py:343` read back as a different file, and the failure mode is silent: `_delete_stale_entries` (`indexer.py:325-349`) counts a deletion, `is_stale_index_key` returns `False` for the mis-keyed row, and the index keeps a row for a file that no longer exists.

The doc_id duplication has the same shape with a bigger blast radius. `index_write.py:76` and `indexer.py:119` must produce the same value inside one transaction, and the only thing that makes them agree is that both lines are written the same way. If the writer's derivation gains a normalization (for example to make re-indexing of a renamed path stable) and the postcondition reader does not, `_postconditions_ok()` counts zero chunks for a doc_id the writer never used, rolls back (`indexer.py:134-137`), and reports `write_failure` for every file: a storage-identity edit turns into a whole-index failure. `delete_file_from_index` is the third copy, and a drift there does not fail at all - it deletes zero rows and returns, because deleting a non-matching doc_id is a documented no-op (`test_index_delete.py:13` - "calling with no matching rows at all is a no-op, not an error"). Silent row retention in the delete path is exactly what `docs/22_mcp/mcp_04_04_mdq.md:142` describes as the `inconsistent` state a chunk with no document row produces, in reverse.

The `[6:]` slices are the same defect in a smaller form: the prefix length is duplicated between the string literal and two arithmetic offsets. `is_stale_index_key` (`index_state.py:38-41`) is the module that documents the rule, yet `indexer.py:343` re-derives the path independently, so a prefix change has to be applied in four places (two literals, two offsets) before the tests notice.

## Reason for Change
This is the storage-identity version of the duplication this batch consolidates elsewhere: one rule, several hand-copied implementations, no link between them. The mdq case is unusually easy to land because the rules are already locked by characterization tests that were written for a planned refactor (`test_index_delete.py:4` - "Locks current behavior of delete_file_from_index() before refactoring"), and because the package has already solved this problem once: `compute_source_content_hash()` in `index_write.py` exists precisely so that "the refresh decision compares against this same definition, so the writer and the reader cannot drift apart" (`index_write.py:44-46`). The doc_id and state-key rules have no such anchor.

## Implementation Intent
Recommended shape, using only modules that already exist:

1. `doc_id_for_path(path: Path) -> str` in `scripts/mcp_servers/mdq/index_write.py`, beside `compute_source_content_hash()`, documented as the single definition of `documents.doc_id`, mirroring the "hash definition, not a statement executor" wording `index_decision.py:26` already uses. Call it from `index_write.py:76`, `indexer.py:119`, and `index_delete.py:26`.
2. The state-key rule in `scripts/mcp_servers/mdq/index_state.py`, the module that already owns the key semantics and the parse: a `MCP_STATE_KEY_PREFIX` (name `不明`, see Open questions) plus `index_state_key_for_path(path) -> str` and `path_from_index_state_key(key) -> str | None`, with `is_stale_index_key` rewritten to use the parse helper. Call the constructor from `index_delete.py:32`, `index_decision.py:183`, and `index_decision.py:186`, and the parse from `indexer.py:343`.
3. Update each edited module's `Dependency direction:` docstring line to name the new edge (`index_delete -> index_write, index_state`; `indexer -> index_write (doc_id_for_path), index_state (path_from_index_state_key)`), and keep `index_state.py`'s "no runtime import" claim true: the two key helpers are pure, so `index_state.py` still imports nothing from `mdq` at runtime.
4. No behavior change: the helpers must produce byte-identical strings to today's expressions, including the `str(path)` form (do not introduce `resolve().as_posix()` here - that is `normalized_path`, a different value with a different role, `index_write.py:78`, `generate_chunk_id` docstring).

2 KB consolidation decision (recorded, not adopted): `index_delete.py` is 1029 B, the only mdq module under 2 KB other than `mdq/__main__.py` (193 B, kept because `tests/mcp_servers/test_posture_gate_start_path.py:105` exercises it). Merging it into `index_write.py` (5857 B) is technically safe, but it is rejected here for three reasons: (a) `index_write.py:4-7` names `index_delete.py` as its deliberate mirror, and merging deletes the module half of that documented pair while leaving a module named `index_write` that also deletes; (b) `test_index_delete.py` is a separate characterization module whose whole premise is the split contract "the helper executes statements only and never commits"; (c) merging saves no gate pressure (both files are far under 32768 B) and would require deleting `tools/check_docstrings_baseline.txt:180` and rewriting two documented import surfaces (`index_delete.py:8`, `index_write.py:13`). If an owner wants the merge anyway, it should be a separate item so this issue's diff stays one-helper-per-rule.

## Target Files or Areas
- `scripts/mcp_servers/mdq/index_write.py` (`:29-49` helper home, `:76` call site)
- `scripts/mcp_servers/mdq/index_state.py` (`:29-58`, key helpers plus `is_stale_index_key`)
- `scripts/mcp_servers/mdq/index_delete.py` (`:21-35`)
- `scripts/mcp_servers/mdq/indexer.py` (`:119`, `:343`)
- `scripts/mcp_servers/mdq/index_decision.py` (`:183`, `:186`)
- `tests/mcp_servers/mdq/test_mdq_foreign_keys.py` (`:19,76`, only if tests switch to the shared helper)

## Required Changes
- `rg -n "sha256\(str\(|sha256\(path_str" scripts/mcp_servers/mdq` reports no match: every production doc_id comes from one function.
- `rg -n "f\"mtime:" scripts/mcp_servers/mdq` reports no match, and `rg -n "\[6:" scripts/mcp_servers/mdq` reports no match.
- The literal `"mtime:"` appears once in `scripts/mcp_servers/mdq` (the prefix constant).
- `rg -n "doc_id = " scripts/mcp_servers/mdq` reports only assignments from the helper's return value.

## Constraints
- Byte-identical output: the helpers must not canonicalize, strip, resolve, or normalize the path. `test_index_delete.py:199-200` (`mtime:<path>.bak` must survive deleting `mtime:<path>`) and `test_index_delete.py:217,236` (`mtime:aXb.md`, `case_sensitive_matters` fixture) lock exact-string behavior, and `test_mdq_incremental_refresh.py:1181` asserts state is recorded under `mtime:<path>` after a write through `index_write.py`.
- Keep the transaction ownership contract intact: `index_delete.py` and `index_write.py` still never begin or commit (`indexer.py:337` documents that `_delete_stale_entries` commits each file's delete itself). A helper must not touch the connection.
- `index_state.py` must keep its "writes nothing" and "no runtime import" properties (`:4-11`); the key helpers are pure string functions.
- `delete_file_from_index`'s signature must not change in this issue. Its `service` parameter is accepted but never read (`index_delete.py:21-24`; `tests/mcp_servers/mdq/test_index_delete.py:15-16` characterizes it "as-is, not endorsed", and `:66` passes `cast("MdqService", None)`). Removing it is a separate decision (see Out of Scope).
- Keep the ordered delete in `index_delete.py:28-33` (chunks, then documents, then `index_state`): `tests/mcp_servers/mdq/test_mdq_foreign_keys.py:12` records that "no production delete path bypasses `delete_file_from_index()`'s ordered" statements, and the `chunks_ad` trigger dependency is commented at `index_delete.py:27`.
- `tools/check_docstrings_baseline.txt:180` lists `mcp_servers/mdq/index_delete.py` as `missing separator`; editing that docstring in place keeps the baseline entry valid, and no baseline line may be deleted unless the file itself is deleted (which this issue does not do).
- Do not change `shared/mdq_schema.py`: its docstring (`:1-14`) scopes it to "statement text and the identity value", and its placement is a recorded contract for the `shared-is-leaf` rule (plan mdqmcp006 amendment, 2026-11-28). Putting the mdq path-identity rule there is a design option, not this issue's default.
- No SQL text changes: the statements at `index_write.py:81-90`, `index_delete.py:28-33`, `indexer.py:129-132`, `index_state.py:52-55` stay as written; only their bind values come from the helpers.

## Acceptance Criteria
- `rg -n "doc_id_for_path|index_state_key_for_path|path_from_index_state_key" scripts/mcp_servers/mdq` shows one definition per helper and the seven call sites.
- `uv run mypy scripts` reports `Success: no issues found`, `uv run ruff check scripts` is clean, and no new suppression is added.
- `uv run python tools/check_module_size.py` reports ALL OK; `uv run python tools/check_docstrings.py` reports no new failure.
- `PYTHONPATH=scripts uv run lint-imports` stays 10 kept / 0 broken (the new edges are `mdq`-internal; `.importlinter` constrains only `mdq-no-rag`, `rag_pipeline-no-mdq`, `agent-no-mdq`).
- `uv run pytest tests/mcp_servers/mdq -m characterization` passes unchanged, which is the regression gate for byte-identical rules.

## Testing Expectations
- Run the characterization layer first, unchanged, before touching code: `uv run pytest tests/mcp_servers/mdq/test_index_delete.py tests/mcp_servers/mdq/test_mdq_index_state_consistency.py tests/mcp_servers/mdq/test_mdq_transaction_atomicity.py tests/mcp_servers/mdq/test_mdq_index_serialization.py tests/mcp_servers/mdq/test_mdq_foreign_keys.py`. They are the behavior lock for both rules.
- Then `uv run pytest tests/mcp_servers/mdq -k "incremental or refresh or stale or state"` (the `mtime:` key consumers: `test_mdq_incremental_refresh.py`, `test_mdq_stale_detection.py`, `test_mdq_index_internal_failures.py`).
- Add two small unit tests for the helpers: (a) `doc_id_for_path(p)` equals `sha256(str(p)).hexdigest()` for a path containing spaces, unicode, and a colon, locking the exact input form; (b) `path_from_index_state_key(index_state_key_for_path(p)) == str(p)`, and `path_from_index_state_key("other:key") is None`, which is today only implied by `is_stale_index_key`.
- Do not rewrite the 12 test-side `f"mtime:{...}"` literals in this issue unless the reviewer decides tests should consume the production helper; the literals are an independent expression of the rule and are part of what makes the tests an external check (`不明` whether the owner wants them switched, see Open questions).
- Then `uv run pytest tests/mcp_servers` and full `uv run pytest`.

## Documentation Impact
No document states either rule today: `rg -n "doc_id|mtime:" docs/22_mcp/mcp_04_04_mdq.md` matches `mtime_ns` and `source_path` discussion but never the doc_id derivation or the `mtime:` key format, and `docs/22_mcp/mcp_04_04_mdq.md:36` documents only the four content-hash columns. So no prose change is required by this issue. The reviewer should decide whether the unified rule deserves a sentence in `docs/22_mcp/mcp_04_04_mdq.md` (the "Indexing and state" area near `:50`), because the storage identity of `documents.doc_id` is currently documented only inside test docstrings; if that sentence is added, run `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` for the edited file per `rules/tool-gates.md`.

## Out of Scope
- Removing the unused `service` parameter of `delete_file_from_index()` (`index_delete.py:21`; `tests/mcp_servers/mdq/test_index_delete.py:15-16` explicitly characterizes it as "not endorsed"). That is a public-signature change in the mdq package and needs its own decision and commit.
- Canonicalizing or resolving paths in either rule, and reconciling `doc_id` (from `str(path)`) with `normalized_path` (from `path.resolve().as_posix()`, `index_write.py:78`) as storage identities. The two forms coexist today by design; changing one is a data-migration decision because existing `documents` and `index_state` rows are keyed by the current forms.
- Deleting or merging `index_delete.py` (decision recorded above: not adopted).
- The `path_mtime_fingerprint` rule (`index_write.py:79`, `hashlib.sha256((str(path) + str(now)).encode())`), which currently has one producer and is not read back by the refresh decision (`index_state.py:44-58` reads `size_bytes` and `source_content_hash`, and `index_decision.py:194-200` compares mtime, size, and source hash). Unifying or removing it is a separate question.
- `mdq_models.py:656` (`ORPHAN_CHUNK_SQL_CONDITION`) and the stale/missing/unknown/inconsistent state vocabulary (`docs/22_mcp/mcp_04_04_mdq.md:142`).

## Dependencies
- Independent of the other `mcpsrvrev` items: no other item in this batch edits `scripts/mcp_servers/mdq/index_write.py`, `index_state.py`, `index_delete.py`, `indexer.py`, or `index_decision.py`.
- It edits `indexer.py`, which no other item touches, and `index_delete.py`, likewise.
- `mcpsrvrev013` (the 24576 B docstring fixes) is unrelated to these files; `mcpsrvrev013` records `mdq_models_audit.py` as a file `mcpsrvrev014` reviews, and this issue's final scope does not include `mdq_models_audit.py`, so the two items do not overlap in practice.

## Unresolved Questions
- Needs confirmation: whether the doc_id helper belongs in `mcp_servers/mdq/index_write.py` (the module that already owns `compute_source_content_hash()` and `generate_chunk_id()`) or in `shared/mdq_schema.py` (which already owns the canonical DDL and schema identity, and whose docstring says the shared placement follows `shared/mcp_dedup_schema.py`'s shape). The `shared` option makes the rule visible to `tests/mcp_servers/mdq/test_mdq_rag_boundary.py`'s shared-layer scan, the mdq option keeps it next to its only writers (`不明` intended home).
- Needs confirmation: whether tests should call the production helpers instead of re-spelling `sha256(str(path))` and `f"mtime:{path}"` in 12 places. Keeping the literals preserves an independent check of the rule; replacing them removes the duplication the issue is about (`不明` which the owner prefers).
- Needs confirmation: whether the `mtime:` prefix should stay a string prefix at all. `index_state.py:36-37` implies `index_state` may hold non-file keys; if other key families are planned, the right shape is one keyed-record type with an explicit type discriminator rather than a prefix convention (`不明` whether other families exist or are planned - no other `index_state` key writer was found in `scripts/`).
- Needs confirmation: whether the constant/helper names should follow the package's mixed convention (module-private `_` names versus the plain public names `compute_source_content_hash` and `generate_chunk_id`) (`不明` preferred naming).

## AI Implementation Instruction
Add `doc_id_for_path()` to `index_write.py` and the state-key construct/parse pair to `index_state.py`, route the seven production sites through them, and update the four `Dependency direction:` docstring lines. Keep every emitted string byte-identical to today's expressions and run the characterization tests first, unchanged.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174014
- **Related target files**: `scripts/mcp_servers/mdq/index_write.py`, `scripts/mcp_servers/mdq/index_state.py`, `scripts/mcp_servers/mdq/index_delete.py`, `scripts/mcp_servers/mdq/indexer.py`, `scripts/mcp_servers/mdq/index_decision.py`, `tests/mcp_servers/mdq/test_index_delete.py`, `tests/mcp_servers/mdq/test_mdq_foreign_keys.py`, `scripts/shared/mdq_schema.py`
