## Goal

- Make `tools/check_compat_shims.py` use the prefiltered pattern list inside `check_compat_patterns` and run `main()`'s per-file `check_all` loop through an ordered process pool behind a new `--jobs` option, while keeping the hook entry, the default scan set, the `done/` exclusion, the two opt-in flags, the help text's CI sentence, the findings format and the exit semantics exactly as they are (`REQ-001`, `REQ-003`, `REQ-004`).

## Scope
**Release unit**: checker speed-up pair

- Phases 2 and 3 of that unit: this row lands with `tools/_compat_leftover_phrases.py` (procedure `20261213-222718_02`), because the prefilter's equivalence test and the AST guard are only exercised through this file's `check_all` dispatch.
- In scope: `check_compat_patterns` (`tools/check_compat_shims.py:577-593`), the two import-time tables (`:46-151` stay, one derived table is added), `main()` (`:661-780`) argument parsing and its per-file loop, and the module's import block (`:38-43`).
- Out of scope: the hook (`.pre-commit-config.yaml`), the CI workflow, the allowlist and its `toml` file, the `COMPAT_PATTERNS` contents, `check_all`'s dispatch order (`:647-658`), `check_doc_symbols` (`:306-336`), and the helper modules (procedures `20261213-222718_01` and `20261213-222718_02`).

## Assumptions

- `pool.map` preserves input order and `main()` already sorts the file list (`tools/check_compat_shims.py:713-735`), so per-file findings keep the current file-and-line print order (Plan `Assumptions`, measured identical output at `chunksize` 16).
- Findings are per-file pure work over already-read content: nothing in `check_all` (`:647-658`) shares state between files, so a pool is safe.
- The allowlist, the symbol allowances and the compiled pattern tables are the only cross-file state; the pattern tables are module-level and therefore rebuilt by a fresh import in each worker, while the allowlist is local to `main()` and must be handed to workers explicitly.
- The Plan measured, through a monkeypatched live module: 24.58 s unpatched, 15.33 s with the compat prefilter, 10.46 s with both prefilters, and 24.37 s serial versus 9.25 s in a 4-worker pool for `check_all`, with identical findings in every run.

## Design decisions

- Contract additions in this file (nothing else in it is new):
  - `--jobs` (new `main()` option, `type=int`, default `os.cpu_count() or 1`) following the repo precedent `tools/run_validation_gates.py:334-344`.
  - `_COMPAT_ANCHORS = derive_anchors(COMPAT_PATTERNS)` (new module-level, derived once at import from the existing table, hardcoded in no new place).
  - `_worker_allowlist` (new) module-level holder plus `init_worker` (new) (new module-level) so each worker loads the allowlist in its initializer rather than inheriting `main()`'s locals.
  - `check_file_for_issues` (new) (new module-level worker, picklable: `Path -> list[str]`) that reads the file and calls `check_all`.
- Byte budget is the hard design constraint, not an afterthought: `tools/check_module_size_tools_baseline.txt:3` records `check_compat_shims.py` at 35,814 B and the tool reports growth as a regression, while `AC-4` forbids touching that baseline. The file must therefore land in the band `32,769..35,814 B`: above the 32,768 B gate so the baselined entry stays valid, at or below 35,814 B so no growth is reported. Shrinking under 32,768 B would make the baseline entry stale (`tools/check_module_size.py:187-199` reports "recorded N B but the file is now M B (under the limit)") and would require `--update-baseline`, which `AC-4` forbids. That band is why derivation and pool plumbing live in procedure `20261213-222718_01` and this file gains only call sites.
- Skip semantics stay conservative: `check_compat_patterns` searches the narrowed list, and a pattern with no derivable anchor is always in the narrowed list (`live_patterns` keeps it), so the only possible effect of the prefilter is speed.
- Pool layer is opt-out-able per invocation (`--jobs 1` runs in-process through the same worker), which is what makes the `AC-7` parity test meaningful and gives an operational escape hatch without touching the hook.
- Worker failure is loud: `run_files` propagates the exception, `main()` prints it to stderr as a checker failure and returns 1, so a broken pool can never turn the gate into a quiet pass (`REQ-003`).

## Alternatives considered

- `ThreadPoolExecutor`: rejected — `check_all` is CPU-bound pure-Python work under a GIL, so threads give no saving; the Plan's measured 2.6x came from a process pool.
- Passing the allowlist through the task tuple (`worker((path, allowlist))`): rejected — it pickles a 18-entry path set per file (1,638 copies) and changes the worker signature away from the plain `Path -> findings` shape the helper documents.
- Loading the allowlist inside each worker's first task instead of an initializer: rejected — Python 3.14's default `forkserver` start method (measured on this host's `uv run` interpreter) does not inherit `main()`'s state, and the Plan measured 216 findings instead of 0 when a pool relied on inherited state; an initializer makes the load explicit and once-per-worker.
- `chunksize` larger than 16: rejected by measurement (the Plan recorded a regression at 256).
- Narrowing the scan set or the flags to save time: refused by `REQ-004` and by the Plan's `Design` (`check_doc_symbols` cannot be scoped at all; it resolves doc references against `scripts/` through `repo_root`).

## Implementation
### Target file
`tools/check_compat_shims.py` (modify)

### Procedure
1. Extend the import block (`:38-43`) with `derive_anchors`, `live_patterns` and `run_files` from `tools._compat_pattern_prefilter`, and add `os` if not already imported.
2. Add `_COMPAT_ANCHORS = derive_anchors(COMPAT_PATTERNS)` next to `_COMPAT_RE` (`:148-151`), derived from the existing table without editing any pattern text.
3. In `check_compat_patterns` (`:577-593`), compute `patterns = live_patterns(_COMPAT_RE, _COMPAT_ANCHORS, content.lower())` once per file and run the existing per-line loop over `patterns`; keep the allowlist early return, the `stripped` handling, the 1-based line numbering and the issue string format byte-identical.
4. Add the `--jobs` option to `main()`'s parser with `default=os.cpu_count() or 1` and a one-line help string; do not alter any existing help text, including the CI sentence in `--check-removed-names`.
5. Add `init_worker` (new) and `_worker_allowlist` (new) at module level; in `main()`, after the allowlist and `validate_exceptions(entries)` calls, run the per-file work through `run_files(files, check_file_for_issues, jobs=args.jobs, initializer=init_worker)`, where `init_worker` (new) installs the allowlist (and the symbol-allowance set only where `check_all` needs it — `check_doc_symbols` stays in the parent) and `check_file_for_issues` (new) performs the existing `filepath.exists()` skip, `read_text(encoding="utf-8")` and `check_all(..., include_removed_names=args.check_removed_names)` call.
6. Collect the returned per-file finding lists in input (sorted) order and print them with the existing `--- {display_path} ---` header loop (`:765-773`), keeping the symbol-stage warnings printed before them as they are today, then keep the `total_issues` / exit-1 / `All checks passed` tail unchanged.
7. Wrap the `run_files` call so a worker exception prints a `checker failure` line to stderr and returns 1.
8. Recompute the byte cost of steps 1-7 and reclaim an equal or larger amount from this file's own prose (comment and docstring wording only — never a check, a pattern name, a help sentence `REQ-004` pins, or a finding string), then confirm `wc -c` lands in `32,769..35,814` before committing.

### Method
- Keep `check_all` (`:647-658`) and every stage function untouched; the only function whose body changes is `check_compat_patterns`, and its change is a narrowed inner iterable, not new logic.
- Worker purity test while writing: `check_file_for_issues` (new) must reference only module-level tables and the worker-local allowlist holder; `rg -n "args\.|main\(" tools/check_compat_shims.py` inside the worker body must show no `main()` local dependency.
- Order-preservation test: run the tool with `--jobs 1` and `--jobs 4` on a planted corpus with findings in three files and diff the stderr byte-for-byte (`AC-7`; the test nodes are procedure `20261213-222718_05`).
- Size accounting: record `wc -c tools/check_compat_shims.py` before and after in the commit message, with the band stated (`32,769..35,814`), and confirm `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` reports neither a regression nor a stale entry.
- Apply `tools/check_compat_shims.py`'s own self-scan after the edit (`uv run python tools/check_compat_shims.py` over the live corpus): the new code must not introduce a compat-pattern literal, because this file is allowlisted (`tools/compat_exceptions.toml:192-194`) but the prefilter helper is not.

### Details
- `--jobs` accepts 1 (in-process) and any value `>= 2` (pool); values below 1 are treated as 1 by `run_files` (`jobs < 2` branch), so no separate validation branch is needed here.
- `init_worker` (new) must be module-level and take its data through `initargs` (`run_files` passes `initializer=` and the caller supplies the captured allowlist through a partial or a module-level holder set before the pool starts); `forkserver` workers re-import this module, so `_COMPAT_RE`, `_ADR_RE` and `_COMPAT_ANCHORS` (new) are present without extra plumbing.
- `check_doc_symbols` (`:747-756`) stays in the parent process before the pool: it is 0.27 s, it is not per-file `check_all` work, and moving it would change the warning print order.
- The `done/` exclusion (`:737-741`) and the directory expansion of `files` (`:713-735`) stay exactly as written; only what happens to the resulting list changes.
- Keep the `if str(ROOT_DIR) not in sys.path` shim (`:30-35`) — bare-script invocation (`python tools/check_compat_shims.py`) must keep resolving `tools.*` imports, including the new ones.
- Line length 88, English comments and docstrings, f-strings for interpolation (`rules/coding.md`); `mypy --no-namespace-packages tools` must see annotated signatures for `init_worker` (new) and `check_file_for_issues` (new).

## Compatibility considerations

- `REQ-004` invariants to re-verify after the edit, not assume: `.pre-commit-config.yaml:36-41` (`pass_filenames: false`, both flags, no `--allowlist`), `.github/workflows/backward-compat-check.yml:46`, and `tests/tools/test_no_compatibility_policy_gate.py:225-245` which pins all of them (`AC-3`).
- The default scan set stays `scripts/`, `docs/`, `tests/`, `tools/` (1,638 files at `06fdd8112`); `--jobs` adds no positional or flag conflict with the existing `files` argument (`nargs="*"` still parses after a `--jobs N` flag).
- Existing callers unchanged: `tests/tools/test_check_compat_shims.py` imports the stage functions directly (113 nodes at `06fdd8112`), and `tools/_validation_gate_defs.py:396-401` invokes the tool without a `patterns` list, so `run_validation_gates.py` never auto-selects this gate and no gate call site needs `--jobs`.
- One existing test shape breaks the moment the new import lands: the two end-to-end nodes copy the checker and `tools/_compat_leftover_phrases.py` into a temporary `tools/` directory and run the copy with `subprocess.run` (`tests/tools/test_check_compat_shims.py:605-612` and `:880-890`); with a second private import, the copy raises `ImportError` unless `_compat_pattern_prefilter.py` is copied too. Procedure `20261213-222718_05` step 6 fixes those lists, and that fix-up must land in this procedure's commit so the suite is green at every commit.
- Python 3.13 and 3.14: `ProcessPoolExecutor(initializer=..., initargs=...)` exists since 3.11; do not use 3.14-only APIs, and do not depend on `fork` semantics because the production interpreter here defaults to `forkserver`.
- `deploy/deploy.sh` needs no change (rsynced `tools/`, no `scripts/` or `config/` file touched); the mandatory deployment check is `Phase 7` of the Plan.

## Security considerations

- The pool executes only this module's own worker over repository files; no shell, no dynamic import, no user-supplied callable. `bandit` sees `concurrent.futures` only.
- Do not silence a `bandit` finding about multiprocessing with a blanket suppression; `rules/coding.md` Suppression governance requires a justification, and the honest fix is keeping the worker module-level and data-passing explicit.
- The failure-visibility requirement is a security property of the gate: a worker crash must produce exit 1 with a printed failure, never a reduced finding count.

## Rollback considerations

- Revert this file's commit: with procedure `20261213-222718_02` reverted in the same commit series the checker returns to unfiltered serial scanning; the helper module (procedure `20261213-222718_01`) can remain in place unused — its own tests still pass and `tools/check_tool_descriptions_sync.py` still finds its Index row.
- Operationally, `--jobs 1` is the no-code-change rollback for a pool-related incident; the hook needs no edit to use it (`pass_filenames: false` keeps passing no arguments, so the default applies).

## Validation plan

- `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` — `All checks passed`, exit 0, wall time at most 11 s against the 24.58-24.76 s baseline (`AC-1`), recorded with `time`.
- `uv run pre-commit run check-compat-shims --all-files` (twice) — `Passed`, exit 0, wall time at most 12 s against the measured 24.95-25.11 s (`AC-1`).
- `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols --jobs 1` then the same with `--jobs 4` — identical stderr and exit 0 on the live corpus (`AC-7`).
- `uv run pytest tests/tools/test_check_compat_shims.py -q` — 113 or more nodes pass, including the equivalence, parity and forced-worker-failure nodes from procedure `20261213-222718_05` (`AC-2`).
- `uv run pytest tests/tools/test_no_compatibility_policy_gate.py tests/tools/test_run_validation_gates.py -q` — exit 0, proving the hook, the CI step and the drift reasons still match the code (`REQ-008`).
- `wc -c tools/check_compat_shims.py` in `32,769..35,814`; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` exit 0 with `tools/check_module_size_tools_baseline.txt` absent from `git diff --name-only` (`AC-4`).
- `uv run ruff format --check tools/check_compat_shims.py`, `uv run ruff check tools/check_compat_shims.py`, `uv run mypy --no-namespace-packages tools`, `uv run lint-imports` — clean, exit 0 (`rules/toolchain.md` sections 1-3).
- `git diff` names no change to `.pre-commit-config.yaml`, `.github/workflows/backward-compat-check.yml`, `tools/compat_exceptions.toml` or the `COMPAT_PATTERNS` table (`AC-3`).

## Completion criteria

- The hook's measured wall time is at most 12 s and the tool's own run is at most 11 s, both with `All checks passed` / `Passed` and exit 0 (`AC-1`).
- `--jobs 1` and `--jobs 4` produce identical stderr and exit codes on the live corpus, and a forced worker failure produces exit 1 with a printed failure (`AC-7`, `REQ-003`).
- The prefiltered `check_compat_patterns` reports identical issue strings to an unfiltered reference over the planted corpus, and 0 findings on the live corpus (`AC-2`).
- The file is inside `32,769..35,814 B` with the baseline unchanged, and none of the `REQ-004` pinned configuration lines appear in the diff (`AC-3`, `AC-4`).

## Out of Scope

- `.pre-commit-config.yaml`, `.github/workflows/backward-compat-check.yml`, `tools/compat_exceptions.toml`, `tools/_validation_gate_defs.py`, `tools/_validation_gate_drift.py`, `tools/run_validation_gates.py`, the `COMPAT_PATTERNS` table, and `tools/check_module_size_tools_baseline.txt` — all are Plan `Reference Files` or `Out-of-Scope` items, read-only for this cycle.
- `tools/_compat_pattern_prefilter.py` and `tools/_compat_leftover_phrases.py` (procedures `20261213-222718_01` and `20261213-222718_02`), the tests (procedure `20261213-222718_05`), and the two documentation rows (procedures `20261213-222718_06` and `20261213-222718_07`).
- Any change to the tool's default scan set, the `done/` exclusion, the flags or the exit semantics (`REQ-004`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Prefilter call site in `check_compat_patterns` plus `_COMPAT_ANCHORS` (new) | Completed | 20261214-090000 | 20261214-090000 | Verified against current source - the import block is at lines 38-43 with os absent before this change, _COMPAT_RE at 148-151, check_compat_patterns at 577-593, and baseline row 3 equals 35814 B. Delivered as the procedure states - the derived table is one assignment plus a three-line comment, the call site computes live_patterns once per file over content.lower(), and the allowlist early return, the stripped handling, the 1-based numbering and the finding string are byte-identical. Self-scan over the live corpus reports All checks passed. |
| 2 | `--jobs`, worker, initializer and ordered collection in `main()` | Completed | 20261214-090100 | 20261214-090100 | Delivered as the procedure states - --jobs is type int with default os.cpu_count() or 1 and a one-line help, existing help text untouched, init_worker and _worker_allowlist are module-level, check_file_for_issues is a picklable Path to findings worker with the exists() skip and read_text, main() installs the state for the in-process path and passes initargs for the pool, findings are collected in sorted input order and printed with the existing header loop, the symbol stage stays in the parent, and the run_files call is wrapped so a worker exception prints a checker failure to stderr and returns 1. Worker purity confirmed - the worker body references only module-level tables and the worker holder, no main() local. |
| 3 | Reclaim bytes so the file lands in `32,769..35,814` with the baseline untouched | Completed | 20261214-090200 | 20261214-090200 | Steps 1 and 2 cost 2670 bytes and put the file at 37835 B, over the ceiling. Reclaimed from this file's own prose only - the sys.path comment, the compatrm004 comment, the ADR seed comment, the categories comment, the negated server_configs comment, the section-scoped comment, the done/ skip comment, and the docstrings of load_exceptions, validate_exceptions, check_doc_symbols, _removed_slash_command, _is_historical_context and check_all. Final size 35513 B, inside the band 32769..35814, net -255 B against HEAD. No check, pattern name, help sentence or finding string was removed. check_module_size.py exits 0 reporting only improved entries, and tools/check_module_size_tools_baseline.txt is absent from git diff. |
| 4 | Run the validation sequence (`rules/toolchain.md` sections 1-3, 6) plus the hook, parity and timing measurements | Completed | 20261214-090300 | 20261214-090300 | Measured on this host - the tool with both flags takes 4 s against the 24.58 s baseline, and the hook passes twice at 2 s each against the recorded 24.95-25.11 s, both exit 0 with All checks passed. --jobs 1 and --jobs 4 give byte-identical stderr and exit 0 on the live corpus, and byte-identical findings in sorted file order on a planted three-file corpus with 4 findings. A forced worker failure, an undecodable byte in a scanned file, exits 1 with a checker failure line on stderr in both the in-process and the pool path. ruff format --check, ruff check, mypy --no-namespace-packages tools over 175 files and lint-imports are clean. pytest passes 191 nodes in tests/tools/test_check_compat_shims.py and 130 in tests/tools/test_no_compatibility_policy_gate.py. git diff names no pinned configuration file, no pattern table and no baseline row. One correction - the procedure assigned the fixture fix-up only to the two copies in tests/tools/test_check_compat_shims.py, but the gate test sandbox fixture copies the checker too, so the prefilter copy was added there in the same commit, otherwise the rotation node fails with ModuleNotFoundError. check_tool_descriptions_sync.py still reports the missing Index row for the new helper, which is row 4, and the equivalence, parity and forced-failure nodes are row 5. |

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
- **Requirement ID**: `REQ-001` (prefiltered pattern list at the call site), `REQ-003` (`--jobs` and the ordered pool), `REQ-004` (nothing checked changes), `REQ-005` (size ceiling with no baseline change)
- **Source issue**: `issues/20261212-215343_compatshim001_check-compat-shims-costs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-162301_compatshim001_check-compat-shims-costs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-222718
- **Related target files**: `tools/check_compat_shims.py`
