## Goal
Implement the Repository Context loader: path resolution, file-type and encoding checks, limits, secret
rejection, candidate-snapshot validation, and the atomic swap (REQ-002; no existing owner for this
responsibility).

## Scope
- New module inside the package: candidate build, whole-candidate validation, and swap.
- Validation order is fixed by Decision D3: configuration validation, then path resolution, then file-type
  and encoding, then limits, then secret detection.
- No selection, framing, or persistence here.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The repository root is resolved once and every source path is checked against it before any read;
  the existing confinement convention is `PurePosixPath.is_relative_to()` in
  `scripts/shared/resource_scope.py:157`, so the loader follows the same predicate style.
- Test fixtures build files under the test isolation root (`tests/conftest.py:59`), per the Validation plan
  row 3.
- Only `.md` and `.txt` are supported types; UTF-8 decode is strict, so a decode error rejects the whole
  candidate rather than replacing characters.

## Design decisions
- A candidate is validated as a unit and swapped only when every source passes; a failed candidate never
  reaches the active state (Decision D3, the documented reload model).
- The first stage that fails names the source by its configured key, never by content, so a secret value
  is never reported (`skills/DESIGN.md` No secrets in output).
- Secret detection reuses `detects_secrets()` at `scripts/agent/secrets_masker.py:58`; no new pattern set
  is created (UNK-04 resolved by repository evidence).

## Alternatives considered
- Per-source partial activation. Rejected by the issue's constraint and ADR-008's fail-closed rule
  (Decision D3, Alternatives).

## Implementation
### Target file
`scripts/agent/repository_context/loader.py` — created by this cycle (declared new at plan freeze, so the
`(new)` marker is dropped now that the file exists; `tools/detect_stale_references.py` reads the marker as
the procedure's premise and reports `new_target_exists` once the file is present)

### Procedure
1. Resolve the repository root and each configured source path; reject absolute paths, root escape, and a
   resolved path that lands outside the root through a symlink.
2. Reject special files and any type outside `.md` and `.txt` before opening the file.
3. Decode as UTF-8 strictly; a decode error rejects the whole candidate.
4. Enforce the per-source `max_chars` limit and the aggregate `repository_context_max_total_chars` limit
   after decode.
5. Run `detects_secrets()` (`scripts/agent/secrets_masker.py:58`) on each source; any hit rejects the
   whole candidate, and the failure is reported by configured key, not by content.
6. Treat a missing required source as fatal and a missing optional source as a warning.
7. Build the candidate as row 7 snapshot entries, then swap it only after every source passes; keep the
   previous snapshot for an in-progress turn.
   - Corrections (Step 3a, 2026-12-01, owner decisions):
     - Public API shape: two pure functions, `build_candidate(config, root)` and `swap(current, candidate)`.
       The store lives outside the package, so `swap` returns the new reference rather than owning state;
       row 10's `AppServices` field holds it and row 13's reload step assigns what `swap` returns.
     - Failure type: a package-local `RepositoryContextError`, because Decision D1's dependency direction
       forbids importing `agent.services.config_reload.ConfigReloadValidationError`; row 13's reload step
       converts it to that type. Messages name `repository_context_sources.entry[N]` and the stage, never
       the configured value (REQ-011, matching the wording convention in
       `scripts/shared/config_field_types.py:66`).
     - The aggregate limit cannot be evaluated from one entry, so the limits stage runs as one function
       after all sources are read and checks per-source `max_chars`, `max_files`, then the aggregate
       `max_total_chars`, still before the secret stage. `0` means not configured (row 2 decision), so a
       zero limit does not reject.
     - The candidate carries both collections decided for row 7: `sources` per source and `sections` per
       entry, since the loader path is the upstream splitter (Markdown by heading, plain text by
       paragraph, row 11 assumption). Hashes are SHA-256 hex of the content.
     - The missing-optional warning is logged through `logging.getLogger(__name__)`, the module convention
       already used in `scripts/agent/`.
     - Per row 8's split-landing decision, this cycle adds `build_candidate`, `swap`, and
       `RepositoryContextError` to `scripts/agent/repository_context/__init__.py`, the only file outside
       this row's target that it changes.

### Method
- Keep one function per Decision D3 stage so the fixed validation order is readable in the module layout,
  and raise one failure type per stage naming the source key.

### Details
- Store path, authority, content hash, and immutable content on the entry (row 7).
- Symlink interpretation: the type stage rejects any symlink before opening (`lstat` +
  `stat.S_ISLNK`), so the path stage's escape check and the symlink case in row 21 are both covered by
  one fail-closed predicate rather than distinguishing inside-root from outside-root symlink targets.
  Special files are rejected in the same check when `stat.S_ISREG` is false.
- The module stays under the 24576 B gate.
- No write, no SQLite, JSONL, FTS, or vector access (Decision D3, data ownership).

## Compatibility considerations
- Additive; consumers reach the loader only through the package public API (row 8).
- The loader test module (row 21) is not this row's companion because rows 7 and 8 also name it, so its
  procedure lives in row 21's document.

## Security considerations
- Root escape, symlink escape, special files, unsupported types, encoding errors, limits, and secret
  material all reject the whole candidate (REQ-002, Acceptance Criteria).
- No secret value is logged or included in any failure message.

## Rollback considerations
Remove the module; nothing persisted is touched.

## Validation plan
- `uv run pytest tests/agent/repository_context/test_loader.py -v` — escape, symlink, special-file,
  encoding, limit, secret, required/optional, swap, and rollback cases (Validation plan row 3).
- Full sequence per `rules/toolchain.md`, including `uv run bandit -r scripts/ -c pyproject.toml -ll`.

## Completion criteria
- No unsafe source reaches the LLM payload; after a failed candidate the live snapshot is unchanged; the
  security-test pattern in `tests/agent/test_secrets_masker.py` style assertions hold for this module.

## Out of Scope
- Configuration validation rules (rows 1, 2, 3), selection (row 11), framing (row 12), reload wiring
  (row 13).
- Any `docs/*.md` change (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the six validation stages and the candidate-swap entry point | Completed | 20261201-151904 | 20261201-151904 | five stage functions + build_candidate/swap pure functions per owner decision; package-local RepositoryContextError converted by row 13 |
| 2 | Tests: covered by row 21 (`tests/agent/repository_context/test_loader.py`) | N/A | — | — | N/A: row 21 owns tests/agent/repository_context/test_loader.py (rows 7 and 8 also name it) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261201-180642 | fast gates pass except the stale-manifest gate; targeted regression 276 passed; stage smoke verification passed for escape/symlink/special-file/encoding/limit/secret/required-optional; full sequence at batch end Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | — | — | N/A: no docs/ row in this Plan (amem009 owns it) |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/repository_context/loader.py`
