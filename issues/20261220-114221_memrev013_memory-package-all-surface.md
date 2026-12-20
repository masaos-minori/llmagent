# Remove the unconsumed re-export surface of the memory package

## Priority
Medium

## Summary
`scripts/agent/memory/__init__.py` imports 23 names and declares them as the package's public surface,
including a private helper, while no code imports any of them through the package. Decide whether the
package surface is a contract; if it is not, remove the declaration and the private export, and align
the module docstring's sub-module list with the package contents.

## Background
- The review scope is the memory package's remaining backward-compatibility surface. `ADR-019` governs
  small-file merges; `scripts/agent/memory/__init__.py` is 2446 B, above the 2 KB limit, and it is a
  package-identity file exempt from the candidate rule.
- `scripts/agent/memory/__init__.py:40` declares 23 names, one for each imported symbol, including
  `_floats_to_blob` (`:60`), imported from `agent.memory.mapper` at `:30`. (Explicit in code)
- Graph counts are from `tools/scan_import_graph.py` at HEAD `65db5dd16`: `agent.memory` has fan-in 0,
  so no module inside `scripts/` imports the package surface. Consumers import submodules directly.
  (Confirmed by repository evidence)
- The only repository code that imports through the package is `from agent.memory import write_ops` in
  `tests/db/test_session_vector_mode.py:19`, `tests/agent/memory/test_memory_layer.py:19`, and
  `tests/agent/memory/test_memory_vec_session.py:17`; `write_ops` is not in the declared surface and no
  code uses a star import. (Explicit in code)
- Tests read the private helper through its own module (`tests/agent/memory/test_mapper.py:14`), not
  through the package, so the `_floats_to_blob` entry has no consumer. (Explicit in code)
- No checker reads the declaration: `grep` for `__all__` over `tools/` returns no match, and the memory
  API manifest (`registry/manifests/memory_api.yaml`) records names by file, not by the package
  surface. (Confirmed by repository evidence)
- The module docstring lists 12 sub-modules (`:3-15`); the package holds 17 `.py` modules.
  `retrieval_helpers`, `scoring`, `snippet_filter`, and `write_ops` are absent from the list. (Explicit
  in code, confirmed against the directory contents)
- Consequence, not a current fact: `agent.memory.types` has fan-in 2 today, and one of the two
  importers is the package itself (`scripts/agent/memory/__init__.py:35`). If the package stops
  importing it, `types.py` (780 B) becomes a single-importer candidate with
  `scripts/agent/memory/embedding_client.py` as its target under `ADR-019`. (Derived from confirmed
  evidence; needs a re-scan before it can be acted on)

## Problem
The package presents a public surface that no consumer uses. Because nothing imports through the
package, the declaration has no effect on behavior, yet it keeps 23 names alive as a contract and
exports a private helper as if it were public. The docstring's sub-module list is also incomplete, so
the package describes itself differently from what it contains: a reader looking for the redaction or
scoring module finds no entry, and a reader treating the surface as the package API cannot tell which
names are intended.

## Reason for Change
The re-export pattern is a compatibility surface: it exists so callers can import names from the
package instead of from the module that owns them, and no caller does. Keeping it preserves an
import path that nothing depends on, and it changes a module's graph count through the package edge,
which affects `ADR-019` candidate status as recorded above.

## Implementation Intent
Treat the declared surface as a decision rather than as an assumption. If the package surface is not a
contract, delete `__all__` and the package-level imports, leaving the submodules as the import path,
and remove the private-helper export. If the surface is a contract, give it a consumer and name that
consumer in the documentation, and do not export a private name through it. In either case, make the
docstring's sub-module list match the package contents, using the module's own responsibility line
rather than a symbol list.

## Target Files or Areas
- `scripts/agent/memory/__init__.py` (`:1-15` docstring, `:16-38` imports, `:40-67` declared surface)
- `tests/agent/memory/test_mapper.py:14` and the three `from agent.memory import write_ops` tests (read only, the current package-path consumers)
- `registry/manifests/memory_api.yaml` (name-by-file records, read only)
- `docs/23_agent/agent_11_04_memory-module-reference-generated.md` (generated reference, read only)

## Required Changes
- Record whether the package surface is a contract before changing code.
- In the non-contract case: remove the `__all__` declaration and the package-level imports, and stop
  exporting `_floats_to_blob` from the package.
- In the contract case: add the consumer, document it, and move the private helper out of the declared
  surface.
- Update the docstring's sub-module list to match the package contents, listing each module's
  responsibility in one line.
- Re-run the graph scan for `agent.memory.types` after the change and report the new count, since the
  candidate status recorded above depends on it.

## Constraints
- `tests/db/test_session_vector_mode.py`, `tests/agent/memory/test_memory_layer.py`, and
  `tests/agent/memory/test_memory_vec_session.py` import through the package path; removing the
  package-level imports must not break them, because `write_ops` is reached through the package name.
- A private name must not be part of a declared public surface (see `skills/DESIGN.md`).
- No merge may be executed in this issue: `ADR-019` keeps each candidate gated until its own owner
  approval and a passing `uv run lint-imports` run.
- The import-layer contract in `skills/DESIGN.md` "Shared Vocabulary" must stay at 10 kept contracts,
  0 broken.
- `scripts/agent/memory/types.py`'s docstring claim is a separate finding; this issue does not change
  that file.

## Acceptance Criteria
- Either no declared surface remains, or every declared name has a consumer through the package.
- No private helper is exported by the package.
- The docstring's sub-module list matches the directory contents.
- `uv run lint-imports` reports 10 kept and 0 broken, and the memory plus db test suites stay green.
- The post-change graph count for `agent.memory.types` is recorded with the scan output.

## Testing Expectations
- Existing suites must stay green: `tests/agent/memory/`, `tests/db/test_session_vector_mode.py`,
  `tests/agent/memory/test_memory_vec_session.py`.
- Regression: a test that asserts the package exports no private name, following the pattern of the
  retired-symbol scan in `tests/tools/test_removed_memory_surface_scan.py`.
- Documentation consistency: `uv run python tools/check_docs_consistency.py` for the memory domain, and
  the reference-table gate if the generated reference records the package surface.

## Documentation Impact
No documentation content change beyond the module docstring's sub-module list, which is source
documentation. The generated memory reference table is a derived artifact: it must be re-checked, not
hand-edited. If the package surface is kept as a contract, the documentation must state which names are
intended for import through the package; otherwise no documentation change is required.

## Out of Scope
- `MemorySnippet.source` and the `types.py` docstring claim, tracked separately.
- Any merge of `agent.memory.types`, `enums.py`, or `exceptions.py`; each is outside the candidate rule
  at the current counts and needs its own approval.
- The `RetrievalMode` vocabulary decision recorded as an open item for this package.
- `scripts/agent/commands/utils.py`'s declared surface, tracked in the commands batch.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`): the candidate rule, the
  package-identity exemption, and the per-candidate approval gate that this issue's consequence note
  depends on.

## Unresolved Questions
- Whether the package surface is intended as the memory package's public API, since no consumer uses it
  and no checker validates it. (Needs confirmation; it decides removal versus contract)
- Whether the three `from agent.memory import write_ops` tests are the reason the package must keep
  executing its imports, or whether they should import `agent.memory.write_ops` directly. (Needs
  confirmation)

## AI Implementation Instruction
Do not delete `__all__` before the contract decision is recorded. Keep the change inside
`scripts/agent/memory/__init__.py` plus the tests that reach the package path. Do not merge any module,
do not change `types.py`, and re-run the graph scan after the change so the reported candidate status is
current. Run `uv run lint-imports` and the memory and db tests before reporting done.

## Traceability
- **Workflow phase**: `python-code-review` (memory package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-114221
- **Related target files**: `scripts/agent/memory/__init__.py`,
  `tests/agent/memory/test_mapper.py`, `tests/db/test_session_vector_mode.py`,
  `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_vec_session.py`,
  `registry/manifests/memory_api.yaml`,
  `docs/23_agent/agent_11_04_memory-module-reference-generated.md`
