# Fix archive name resolution race

## Priority
Medium

## Summary
Name allocation in the DB recovery path is check-then-use: `db.config.resolve_unique_path`
returns a free candidate name, and the caller later creates or overwrites that path. Two
concurrent runs (rotation, recovery staging, or drill) resolving in the same second can pick
the same candidate, and the second creation silently overwrites or clobbers the first file.
Make the allocation race-safe (reserve the name atomically, or serialize the allocating
callers) or record the single-writer guarantee that makes it safe, with a regression test for
the chosen behavior.

## Background
- Filed from the `python-code-review` review of `scripts/db` (finding F-001, Medium) run at
  commit `0c97a41d8`.
- `resolve_unique_path` was introduced to make second-granularity generated names collision
  safe; its docstring states the search is capped and directory creation stays with the
  caller. Its callers are `db.rotation.archive_db_file`, `db.recovery_restore.build_restore_paths`
  and the quarantine staging in `db.recovery_restore`, and `db.recovery_drill` (isolated copy
  directory and JSON audit artifact path).
- `db.recovery_restore` states that same-second second recoveries cannot overwrite each other
  through `resolve_unique_path`; that guarantee holds only when one process does the resolving.
- The open plan `plans/20261224-212235_agentdb001_maintenance-service-never-run.md` wires a
  maintenance service that can run maintenance work while operator CLI entry points also
  exist, which is what makes concurrent same-second runs plausible rather than hypothetical.

## Problem
`resolve_unique_path` tests candidate paths with `Path.exists()` and returns the first free
one; the file is created only after it returns. `archive_db_file` then opens the chosen name
with `sqlite3.connect` and runs the online backup API into it, which replaces the content of
an already-existing destination file. Between the existence test and the creation, another
process resolving the same timestamped base name sees the same candidate as free. The result
is one archive silently replaced by another, or two runs racing on the same staged restore
path — precisely the recovery-point corruption the collision counter was added to prevent.

## Reason for Change
Recovery-point archives are the fail-closed recovery input for the rag, session, and
workflow domains (ADR-020 policy). A silent overwrite of one verified archive by a concurrent
run destroys the only recovery point for that second. The review found no mechanism in code
or documented operations today that forbids two same-second runs against the same archive
directory.

## Implementation Intent
- Enumerate the call sites and their creation step (backup-API connect, drill copy directory,
  JSON artifact write, staged restore file) and confirm each is exposed to a plausible
  concurrent run of the same function.
- Prefer an atomic reservation inside `resolve_unique_path`: reserve the chosen candidate with
  an exclusive create (O_CREAT | O_EXCL, or `Path.touch` under an equivalent exclusive mode)
  before returning it, treating `FileExistsError` as "occupied, continue the counter loop".
  Adjust each caller so it no longer needs to create the file from scratch, or makes creation
  idempotent. For paths that are directories, reserve with an exclusive `mkdir`.
- Alternative acceptable outcome, if the owner decides concurrency is out of policy: a named
  per-directory lock at the allocating call sites, or an explicit operational single-writer
  guarantee documented in the DB operations docs and asserted in the code's contract notes.
- Keep the existing semantics: unchanged generated-name format, unchanged counter suffix
  scheme, unchanged 10000-candidate cap and its `RuntimeError`.

## Target Files or Areas
- `scripts/db/config.py` (`resolve_unique_path`)
- `scripts/db/rotation.py` (`archive_db_file`)
- `scripts/db/recovery_restore.py` (`build_restore_paths`, quarantine staging)
- `scripts/db/recovery_drill.py` (isolated copy path, `artifact_path`)
- `tests/db/test_db_config.py`, `tests/db/test_db_maintenance.py` (regression tests)

## Required Changes
- Add atomic reservation (exclusive create or exclusive mkdir) for the candidate returned by
  `resolve_unique_path`, or introduce the documented alternative that serializes allocation.
- Update the affected callers so a reserved name is not re-created in a way that discards
  existing content.
- Update the `resolve_unique_path` docstring and `db.recovery_restore` module docstring so the
  guarantee they state matches the new behavior.
- Add a regression test that two concurrent resolutions of the same timestamped base name
  never return the same reserved path (threaded test, or two processes via multiprocessing),
  and that a pre-existing occupied candidate is skipped as today.

## Constraints
- The archive name format `{stem}_{YYYYMMDD_HHMMSS}{suffix}` is documented in
  `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`; do not change it.
- Connection ownership is enforced by `tools/check_db_separation.py`: do not add new
  `sqlite3.connect` call sites; `archive_db_file` keeps the documented backup-API exception.
- Import-linter contracts (`db` imports only from `shared` and its own layer) and
  `tests/db/test_db_public_api.py` surface pins must keep passing.
- The 10000-candidate search bound and its `RuntimeError` behavior stay; the reservation must
  not turn contention into a silent success.
- `tools/check_db_separation.py`, `tools/check_module_size.py`, and the validation gates must
  stay green.

## Acceptance Criteria
- Two concurrent resolutions of the same generated base name cannot both be given the same
  final path under the chosen mechanism (demonstrated by the new test).
- A pre-existing file or directory at a candidate path is still skipped with the counter
  suffix behavior, and the cap error still raises.
- Existing behavior tests for `resolve_unique_path`, `archive_db_file`, recovery staging, and
  the drill artifact naming keep passing.
- `uv run pytest tests/db`, `uv run ruff check scripts/db`, `uv run mypy --no-namespace-packages
  scripts/ tests/eventbus tools`, `uv run lint-imports`, `tools/check_db_separation.py`, and
  `tools/run_validation_gates.py` all pass.

## Testing Expectations
- New regression test for concurrent same-second allocation (threads or processes) in
  `tests/db/`.
- Keep existing pins in `tests/db/test_db_maintenance.py`, `tests/db/test_db_recovery.py`, and
  `tests/db/test_recovery_drill.py` green.
- Run `uv run python tools/check_docs_consistency.py --domain db` when docstrings or the db_06
  page change.

## Documentation Impact
- Docstrings in `scripts/db/config.py` and `scripts/db/recovery_restore.py` must state the new
  allocation guarantee precisely (what is atomic, what is still caller-owned).
- If the chosen mechanism is an operational single-writer guarantee instead of code,
  `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` must record it as the
  documented constraint for rotation and recovery runs; no numeric thresholds or code line
  references.

## Out of Scope
- Changing archive or artifact name formats or retention rules.
- Maintenance scheduling or service wiring (owned by the open agentdb001 plan).
- Bandit `# nosec` comment noise cleanup and suppression-allowlist work (review Low findings
  and the open taudit005 plan).
- `scripts/eventbus` or `scripts/audit_store` stores, which do not use `resolve_unique_path`.

## Dependencies
- Related to `plans/20261224-212235_agentdb001_maintenance-service-never-run.md` (it makes
  concurrent maintenance runs plausible); no target-file overlap with that plan.
- No open issue targets `scripts/db/config.py` or `scripts/db/rotation.py` (checked against
  `issues/` and `issues/done/`).

## Unresolved Questions
- Whether production operations actually run rotation, recovery, or drill concurrently against
  the same archive directory today is `Needs confirmation`; it decides whether the atomic
  reservation or the documented single-writer guarantee is the right fix.
- Whether drill JSON artifact paths need the same reservation as archives, or a separate
  drill-directory ownership rule is enough, is decided during planning.

## AI Implementation Instruction
Change name allocation atomically or serialize it; do not weaken the fail-closed overwrite
protections around archives. Keep symbol-level behavior and docstring claims consistent with
the code, add the concurrency regression test first, and run the db-scope validation gates.
Do not add new SQLite connection sites and do not alter archived-name formats.

## Traceability
- **Workflow phase**: python-code-review (Phase 10 conversion via issue-creator)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-151020
- **Related target files**: `scripts/db/config.py`, `scripts/db/rotation.py`, `scripts/db/recovery_restore.py`, `scripts/db/recovery_drill.py`, `tests/db/test_db_config.py`, `tests/db/test_db_maintenance.py`
