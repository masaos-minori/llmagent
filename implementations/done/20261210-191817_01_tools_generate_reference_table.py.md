## Goal

- Reject `--check --type rag` at the parser with exit 2 (REQ-001), make `check_drift` non-raising for a domain absent from `MANIFESTS_BY_DOMAIN` (REQ-002), and pin both with tests (REQ-004), without changing any other exit code or message (REQ-003) or growing the tool past its 53657 B size-gate ceiling (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `--check` guard in `main`, the non-raising lookup in `check_drift`, the tightened text of the two touched definitions, the two pinning tests (each has its own document, `seq` 02 and 03), and the `generate_reference_table.py` row of `tools/TOOL_DESCRIPTIONS.md` (`seq` 04).
- Out of scope: registering a `rag` manifest or guarded doc block; the `--manifests` guard (already correct); `rules/tool-gates.md`; `docs/*.md`; the `rag` baseline entry; the bandit gate failure (ci001) and the docs workflow PyYAML failure (ci003).

## Assumptions

- `check_drift` returning `[]` for an unmanifested domain is acceptable because the parser guard is the user-facing rejection; a future domain added to `DOMAIN_GENERATORS` before manifest registration is rejected by the parser rather than silently reported.
- The guard lives in `main` because only `main` holds `parser`; `_run_check` takes `args` only, so this avoids a signature change.
- The guard tests membership (`domain not in MANIFESTS_BY_DOMAIN`), not emptiness: `agent_subpackages` has the empty tuple `()` and `--check --type agent_subpackages` exits 0 today, so an emptiness-keyed guard would change a working invocation.
- Re-verified in this cycle (Step 3a): `check_drift` is at `:1176`, its subscript at `:1187`, `_build_parser` at `:1210`, `_run_check` at `:1233`, `main` at `:1302`; `MANIFESTS_BY_DOMAIN` at `:535`, `DOMAIN_GENERATORS` at `:419`, `DOMAIN_DOCS` at `:452`. Every exit-code claim of AC-3 reproduces at HEAD (`--check` 0, `--check --type deployment` 0, `--check --type agent_subpackages` 0, `--type rag --dry-run` 0, `--manifests --type rag` 2, `--check --type rag` 1 with `KeyError: 'rag'`). The tool is 53657 B, equal to its baseline entry.
- Re-verified in this cycle: only `MANIFESTS_BY_DOMAIN[domain]` raises for `rag`; `DOMAIN_DOCS.get(domain)` already returns `None` for `rag` and `continue` runs before the `DOMAIN_GUARDS[domain]` subscript, so no second subscript needs changing.
- Re-verified in this cycle: the `tools/TOOL_DESCRIPTIONS.md` row cited at `:294` is now `:295`; the Plan was corrected.
- Companion test rows (re-checked this cycle): `tools/check_plan_target_rows.py` reports 0 companion rows for this Plan, so each `tests/` row gets its own document. The Plan's `Related Tests` cells for rows 2 and 3 repeat their own path, which the tool counts as a second namer; independently of that artifact, `tools/append_plan_work_items.py` allows at most one companion per document, and this code row has two test rows, so neither can be carried as a companion.
- UNK-01 (non-blocking, needs confirmation): the net byte change is not measured before the edit. If the file is still above 53657 B after tightening only the touched definitions, stop and request a Plan amendment; do not raise the baseline.

## Design decisions

- Reject at the parser rather than return a verdict from `check_drift`: exit 2 with `parser.error` matches the existing `--manifests` behavior for the same domain and keeps a crash distinguishable from a drift report.
- `check_drift` is still made safe by itself with `.get(domain, ())`, so the library path does not depend on the CLI guard.

## Alternatives considered

- Register a `rag` entry in `MANIFESTS_BY_DOMAIN`: rejected, `rag` is a print-only domain with no contract manifest and no guarded doc block; it is out of this Plan's scope.
- Key the guard on an empty manifest tuple: rejected, it would reject `agent_subpackages` and change its exit-0 invocation (AC-3).

## Implementation
### Target file
`tools/generate_reference_table.py`

### Procedure

1. Record the before exit codes of the five commands of AC-3 and `wc -c tools/generate_reference_table.py` (53657 B).
2. In `main` (`:1302-1309`), before `return _run_check(args)`, reject `args.check` with `args.type` set and `args.type not in MANIFESTS_BY_DOMAIN` via `parser.error(f"--type {args.type} has no contract manifests")`.
3. In `check_drift` (`:1187`), replace `MANIFESTS_BY_DOMAIN[domain]` with `MANIFESTS_BY_DOMAIN.get(domain, ())`.
4. Tighten only the text of the two touched definitions (`check_drift` docstring at `:1177-1184`, the `--check` help at `:1224-1228`) so the net size stays at or below 53657 B.
5. The two pinning tests are added by the `seq` 02 and `seq` 03 procedures (batch mode, one file per document); this cycle edits only this file. Run the validation plan, with the pins' targeted tests executed in their own cycles.

### Method

- Guard shape: membership test on `MANIFESTS_BY_DOMAIN`, one `parser.error` call, no new import, no signature change. `parser.error` prints usage to stderr and exits 2, the same mechanism already used by the `--manifests` guard.
- Lookup shape: `list(MANIFESTS_BY_DOMAIN.get(domain, ()))` — the documented behavior for an unmanifested domain is an empty drift contribution from that domain.
- Size discipline: the guard costs about 150-200 B; offset it only inside the two definitions this document touches, and confirm with `wc -c` after `ruff format`, because formatting can change the byte count.

### Details

- The guard must run before `_run_check(args)` so the exit-2 path is reachable without calling `check_drift`.
- `DOMAIN_GENERATORS` has nine domains; `MANIFESTS_BY_DOMAIN` and `DOMAIN_DOCS` both omit only `rag`. `agent_subpackages` is present with `()` and renders from the `agent_api` manifest, so it stays accepted.
- The default gate (`--check` without `--type`) iterates `DOMAIN_DOCS` and never reaches an unmanifested domain, so `tools/_validation_gate_defs.py`'s `generate_reference_table_check` gate stays unchanged.

### Companion test files

None: the Plan's test rows each get their own document (`tools/check_plan_target_rows.py` reports 0 companion rows for this Plan, and `tools/append_plan_work_items.py` allows at most one companion per document). The pins are described in `implementations/20261210-191817_02_tests_tools_test_generate_reference_table.py.md` and `implementations/20261210-191817_03_tests_tools_test_tool_cli_convention.py.md`, in `seq` order after this document.

## Compatibility considerations

- Importers `tools/check_contract_drift.py`, `tools/_validation_gate_defs.py`, and `tests/tools/test_generate_reference_table.py` call `check_drift` with manifested domains only; the changed lookup is backward compatible for them.
- No message or exit code changes for the five commands of AC-3; `--check` still writes nothing.
- Adr citations of `TestCheckDrift::test_live_docs_have_no_drift` and the generated docs are unaffected: their guarded blocks come from `--manifests`/`--type`, not `--check`.

## Security considerations

- No input crosses a trust boundary: the guard rejects an unmanifested domain, and no SQL, path, or subprocess behavior is involved. `bandit` on the file reports Low 0, Medium 0, High 0 before the change.

## Rollback considerations

- Revert the commit: the tool returns to `KeyError: 'rag'` with exit 1 for `--check --type rag`, and the two pins fail again, which is the pre-change state.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Targeted tests | `uv run pytest tests/tools/test_generate_reference_table.py tests/tools/test_tool_cli_convention.py -q` | all pass, the two new tests included |
| Mutation | remove the guard, run the new CLI test, restore | fails with `KeyError`, then passes again |
| AC-3 five commands | `--check`, `--check --type deployment`, `--check --type agent_subpackages`, `--type rag --dry-run`, `--manifests --type rag` | codes unchanged (0, 0, 0, 0, 2); `--check --type rag` becomes 2 |
| Size gate | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | no regression, the tool stays at or below 53657 B |
| Docs sync | `uv run python tools/check_tool_descriptions_sync.py` | pass after the row update (row 4's document) |
| Full gates | `uv run python tools/run_validation_gates.py --full` | pass (ruff, mypy, bandit, coverage per `rules/toolchain.md` section 7) |

Quality baseline recorded before the change: `check_drift` cc B (7), `_run_check` A (5), `main` A (3); `vulture --min-confidence 80` exit 0; `bandit` on the file 0/0/0. diff-cover baseline not recorded: the coverage run covers `scripts/` only and no `scripts/` file changes.

## Completion criteria

- `--check --type rag` exits 2, stderr names `rag`, no traceback (AC-1).
- `check_drift(["rag"])` returns a list without raising (AC-2).
- The five commands of AC-3 keep their exit codes and messages, and no `rag` entry is added to `MANIFESTS_BY_DOMAIN` or `DOMAIN_DOCS` (AC-3).
- The two new tests fail before the fix and pass after it (AC-5).
- The tools size gate reports no regression for the tool (AC-6).
- `tools/TOOL_DESCRIPTIONS.md`'s row states the accepted domains and the `rag` rejection, and the sync check passes (AC-4, delivered by row 4's document).

## Out of Scope

- `tools/check_module_size_tools_baseline.txt` and `rules/tool-gates.md` are reference files only; the baseline MUST NOT be edited.
- No `scripts/` or `config/` file changes, so no `skills/deploy/SKILL.md` hand-off.
- The `tools/TOOL_DESCRIPTIONS.md` row update is not performed by this document; it is row 4's own document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the AC-3 baseline exit codes and the tool byte size | Completed | 20261210-212235 | 20261210-212235 | Files: tools/generate_reference_table.py baseline before the change: --check 0, --check --type deployment 0, --check --type agent_subpackages 0, --type rag --dry-run 0, --manifests --type rag 2, --check --type rag 1 with KeyError: 'rag'; wc -c = 53657 B |
| 2 | Add the `--check` guard in `main` and the non-raising lookup in `check_drift`; tighten the touched docstring/help text to stay size-neutral | Completed | 20261210-212249 | 20261210-212249 | Needs confirmation: net bytes unmeasured (UNK-01); stop for a Plan amendment if the file exceeds 53657 B guard in main, .get(domain, ()) in check_drift, docstring and --check help tightened; wc -c after ruff format = 53651 B (net -6, at or below the 53657 B ceiling; the size gate reports it as an improved entry). UNK-01 resolved without a Plan amendment. Help text no longer states the all-doc-backed-domains default; it states the --type restriction (byte-ceiling trade-off). |
| 3 | Add the two companion test pins | Completed | 20261210-212249 | 20261210-213130 | N/A for this cycle: the pins are the seq 02 and seq 03 documents' own cycles in this batch |
| 4 | Run the targeted tests, mutation check, five commands, size gate, sync check, and full gates | Completed | 20261210-212249 | 20261210-213130 | run so far: targeted tests 53 passed (pins not yet added); the five AC-3 commands unchanged (0,0,0,0,2) and --check --type rag now exits 2 with rag named in stderr, no traceback; check_drift(['rag']) returns [] without raising; size gate pass; tool-descriptions sync pass; ruff/mypy/bandit on the file pass; fast gates pass. Pending: mutation check (needs the pins) and the single end-of-batch full-suite run end-of-batch full run: 19020 passed, 4 failed, all four in tests/tools/test_legacy_memory_surface_inventory.py, an untracked leftover of a module deleted by commit 2870790e4 (not baselined, not this batch's). diff-cover N/A: the coverage run measures scripts/ only and no scripts/ file changed in this batch. The two pins are in place and pass, so AC-5 is satisfied through their mutation checks. |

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
- **Requirement ID**: `REQ-001` (parser rejection with exit 2), `REQ-002` (non-raising lookup), `REQ-003` (existing behavior preserved), `REQ-006` (size ceiling)
- **Source issue**: issues/20261210-070304_ci002_reference-table-check-type-rag-keyerror.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-092043_ci002_reference-table-check-type-rag-keyerror.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-191817
- **Related target files**: `tools/generate_reference_table.py`, `tests/tools/test_generate_reference_table.py`, `tests/tools/test_tool_cli_convention.py`
