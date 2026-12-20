# Fix the Sudachi dictionary path TypeError that breaks the RAG pipeline in compiled binaries

## Priority
High

## Summary
Production `rag_run_pipeline` calls return HTTP 500 because the shared Sudachi dictionary
path resolver returns a `Path` in compiled mode while sudachipy's `Dictionary(...)` only
accepts a string. Make the resolver's returned value compatible with the sudachipy call
contract in every branch (argument, env, compiled default, dev core) so compiled binaries
tokenize Japanese instead of crashing.

## Background
- Operationally observed (2026-12-20 deploy, revision f7ba8a227): `POST /v1/call_tool` with
  `rag_run_pipeline` returns HTTP 500; the rag-pipeline server traceback ends in
  `scripts/rag/repository.py` `_SudachiTokenizer._ensure_loaded` with
  `TypeError: argument 'dict': 'PosixPath' object cannot be cast as 'str'`, reached from
  `run_pipeline` -> augment -> search stage `_fts_leg` -> `fts_search`.
- Explicit in code: `scripts/shared/runtime_paths.py::resolve_sudachi_dict_path` returns a
  `Path` for the `dict_path` argument branch, the `LLMAGENT_SUDACHI_DICT` env branch, and
  the compiled default branch; it returns the literal `"core"` only for uncompiled
  development runs.
- Explicit in code: call sites pass the resolver result directly to
  `sudachipy.dictionary.Dictionary(dict=...)`: `scripts/rag/repository.py`
  `_SudachiTokenizer._ensure_loaded` and `scripts/rag/ingestion/chunk_japanese.py`
  `build_sudachi_tokenizer`.
- Verified by reproduction in the dev venv (sudachipy 0.6.11): `Dictionary(dict=Path(...))`
  raises the same TypeError; `Dictionary(dict="core")` succeeds.
- Operationally observed: the compiled default `/opt/llm/dict/system.dic` exists and
  `LLMAGENT_SUDACHI_DICT` is unset in the production env, so the compiled default branch is
  the one executing in production.
- Explicit in code: `tests/shared/test_runtime_paths.py` pins the Path contract
  (`isinstance(result, Path)` for the env branch; equality with a tmp `Path` for the
  compiled branch), and the full suite runs uncompiled (resolver returns `"core"`), so CI
  never exercises the Path value against sudachipy.
- History: the resolver and its Path-typed branches were introduced after the previous
  production build; the 2026-12-20 deploy is the first production exposure of the compiled
  branch (strongly implied by code; git-log evidence points at the chunk-review batch
  including `chunkrev011_sudachi-vocabulary-split`).

## Problem
Every compiled entry point that tokenizes Japanese with sudachipy raises TypeError on first
use: the rag-pipeline MCP server fails `rag_run_pipeline` at the transport layer (HTTP 500),
and the same resolver feeds the compiled ingestion chunk splitter. Development runs mask the
defect because the resolver returns the accepted `"core"` literal there.

## Reason for Change
The deployed production RAG query tool is currently broken end-to-end; any query reaching
the Japanese FTS tokenization crashes. The Path-typed contract will also break any future
sudachipy call site, so the type mismatch should be corrected at the resolver contract
level rather than patched per call site.

## Implementation Intent
Align the resolver's returned value type with the type the sudachipy API accepts (a string
path or the `"core"` literal). Two viable directions for the plan to choose: change the
resolver to return `str` in all branches, or normalize at the sudachipy call boundary. Keep
the resolver's precedence and validation semantics unchanged: explicit argument wins, env
path must exist, compiled default must exist with the current `FileNotFoundError` messages.
Update the tests that pin the Path return and add coverage that exercises the
compiled-mode branch (the existing tests already monkeypatch the `__compiled__` marker)
against sudachipy's accepted value so CI catches the dev/compiled divergence.

## Target Files or Areas
- `scripts/shared/runtime_paths.py` (`resolve_sudachi_dict_path`)
- `scripts/rag/repository.py` (Sudachi tokenizer initialization)
- `scripts/rag/ingestion/chunk_japanese.py` (`build_sudachi_tokenizer`)
- `tests/shared/test_runtime_paths.py`
- Compiled-branch regression coverage location (to be decided in the plan)

## Required Changes
- Make the resolved dictionary argument a value type sudachipy accepts in every resolver
  branch, preserving precedence and the must-exist validation semantics.
- Update the resolver tests that assert a `Path` return to the corrected contract.
- Add a compiled-branch regression test proving the resolved value is accepted by sudachipy
  (or at minimum is a `str` loadable against a real dictionary file).
- After the fix lands, rebuild the affected binaries and re-verify `rag_run_pipeline` in
  production behind the usual deploy approval.

## Constraints
- sudachipy 0.6.11 (per `uv.lock`): `Dictionary(dict=...)` rejects `PosixPath`, accepts a
  string path and `"core"` (verified by reproduction).
- Preserve `FileNotFoundError` behavior for a missing `LLMAGENT_SUDACHI_DICT` or compiled
  default, including the message wording that names the path.
- Keep resolution centralized in the shared resolver; rag-layer call sites MUST NOT
  reimplement dictionary-path resolution (import-layer contract in `skills/DESIGN.md`).
- CI cannot run the real Nuitka-compiled binary; compiled-branch tests must simulate the
  `__compiled__` marker as `tests/shared/test_runtime_paths.py` already does.

## Acceptance Criteria
- `resolve_sudachi_dict_path` returns a sudachipy-accepted value in all four branches
  (argument, env, compiled default, uncompiled core).
- The updated resolver tests pass, and a compiled-branch test demonstrates sudachipy
  accepts the returned value.
- The rag repository and ingestion chunk test modules pass unchanged in behavior, and the
  full suite passes.
- After a rebuild and an approved deploy, a production-shaped `rag_run_pipeline` call
  completes without the TypeError (manual verification; deploy remains the owner's
  decision).

## Testing Expectations
- Updated unit tests for all four resolver branches in `tests/shared/test_runtime_paths.py`.
- A regression test simulating the compiled branch and handing the resolved value to
  sudachipy's `Dictionary(...)` (e.g. against sudachipy's bundled core dictionary file).
- Targeted runs of the rag repository and chunk-splitter test modules, then the full suite.
- Manual production verification of `rag_run_pipeline` after the rebuild and deploy.

## Documentation Impact
No documentation update required by default. If any doc states the resolver's return type
or precedence semantics, align the wording with the corrected contract; record the
dev-versus-compiled divergence as a Known Issue note only if the plan finds an existing doc
describing the resolver.

## Out of Scope
- The embed-llm service responding 501 to embedding requests (an operational service-start
  configuration matter, reported separately to the owner, not a repository code change).
- Sudachi dictionary selection policy changes, dictionary bundling into binaries, and
  tokenizer performance work.
- Other resolvers in `runtime_paths.py` (config dir, registry dir, repo root) that return
  `Path` for internal consumers that accept `Path`.

## Dependencies
- N/A: none. The deploy hand-off rows closed by `plans/done/20261220-101846_mcpready001_shell-readiness-capability-proof.md` and the ragcfg001 plan's Phase 3 row already record the production state this issue was discovered in.

## Unresolved Questions
- Whether production ingestion has already hit this TypeError in agent-side chunk splitting
  (Needs confirmation: the same resolver feeds `chunk_japanese.build_sudachi_tokenizer` in
  the compiled agent binary; no ingestion run was observed on 2026-12-20).
- Whether the plan should return `str` from the resolver or normalize at call sites
  (decision deferred to `issue-to-plan`; both satisfy the acceptance criteria).

## AI Implementation Instruction
Keep the change to the resolver's value type and its tests; do not reimplement resolution in
the rag layer, do not change precedence or error semantics, and do not touch the unrelated
Path-typed resolvers. Simulate the compiled branch in tests exactly as the existing resolver
tests do. Stop and report if sudachipy's accepted value types differ from the evidence
recorded here.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-133503
- **Related target files**: `scripts/shared/runtime_paths.py`, `scripts/rag/repository.py`, `scripts/rag/ingestion/chunk_japanese.py`, `tests/shared/test_runtime_paths.py`
