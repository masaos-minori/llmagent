## Goal

- Add the classification options to `tools/compare_test_baseline.py` (plan
  `20261214-002207_basecmp001_baseline-rerun-classify` rows 1): the id-to-node-id mapping (`REQ-004`, id shapes),
  the serial single-node rerun with its labels (`REQ-001`, rerun-alone verdict), the delegation to
  `tools/run_tests_at_ref.py` for the reference check (`REQ-002`, reference classification), the
  exit-code-only verdicts (`REQ-005`, verdict source), and the appended verdict and summary block
  (`REQ-003`, verdict output) — while the default run, its report text, its `0`/`1`/`2` exit codes, and its
  no-spawn property stay byte-identical (`REQ-006`, default-behavior preservation).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the target file immediately before editing. Measured 2026-12-14 at HEAD `17baa1e2d`: 240 lines,
  8,548 B; `InputError` `:44`, `BaselineError` `:48`, `RunResult` `:57`, `Classification` `:65`,
  `read_junit` `:72`, `_read_text` `:105`, `load_baseline` `:112`, `classify` `:131`, `render_report` `:140`,
  `update_baseline` `:155`, `add_entry` `:166`, `_parse_args` `:172`, `_write` `:194`,
  `main` `:201-236` (error mapping `:233-235`, exit selection `:236`).
- The Plan pins evidence at `d1e25aa347d1`; `tools/check_evidence_freshness.py` reported `changed:` for four
  files in this Plan, so every figure here is a live measurement at the current HEAD, per the Plan's Step 3a note.
- `tools/run_tests_at_ref.py` must already accept `--junitxml` before the delegation branch can be exercised;
  that is procedure `20261214-175533_02`, so this document's `--at-ref` step runs after it.
- The Plan reports `companion test rows: 0` from `tools/check_plan_target_rows.py`, which contradicts
  `skills/plan-to-implementation-procedure/SKILL.md` companion condition (2); this cycle follows the rule, so
  row 3 is covered here as a companion and not as its own document.

## Design decisions
- Classification is behind options only, never a default change (`REQ-006`; Plan D1), because four call sites
  invoke the default form.
- The reference check spawns `tools/run_tests_at_ref.py` and reads the XML back with this tool's own
  `read_junit` (Plan D2); no second worktree lifecycle is written here.
- Id mapping is prefix-longest over the tree being run and returns `None` for an unmappable id, which the report
  prints as `unclassified` (`REQ-004`; Plan D3).
- Verdicts come from exit codes plus the XML only: 0 pass, 1 failure, 2/3/4/5 `unclassified` (`REQ-005`; Plan D4).
- Labels state observations, not causes (`passes alone`, `reproduces`, `also fails at <ref>`, `passes at <ref>`,
  `unclassified`); the tool never prints `flake` (Plan D5).
- The rerun interpreter is `--python` defaulting to `sys.executable` (Plan D6).

## Alternatives considered
- Making the rerun the default behavior — rejected: it doubles suite cost inside a cycle and changes what a gate
  invocation means (Plan D1).
- A blanket `replace(".", "/")` id mapping — rejected: it breaks on a class segment (`tools/check_test_taxonomy.py:454`).
- Importing `tools/run_tests_at_ref.py`'s private `_scratch_root` and running `git worktree` here — rejected:
  it duplicates the cleanup contract that the sibling's tests pin.
- Parsing pytest stdout for a verdict — rejected: the sibling tool deliberately avoids it.
- Hard-coding `REPO_ROOT/.venv/bin/python` — rejected: it silently reruns a different environment (Plan D6).

## Implementation
### Target file
`tools/compare_test_baseline.py`

### Procedure
- Phases 1 to 4 of the Plan, in order: the mapping helper and the runner stand-in, `--rerun-alone`,
  `--at-ref [REF]` delegating to the sibling tool, then the appended verdict and summary block.

### Method
- Add `map_id_to_node` (new) taking a tree root and an id, walking the dotted `classname` prefixes from longest
  to shortest and returning `<path>.py::<name>` or `<path>.py::<Class>::<name>`, else `None`.
- Add the module-level `Runner` (new) type and `runner` (new) attribute in the shape of
  `tools/run_tests_at_ref.py:28-30`, so tests patch it and no node spawns a process; the real runner is a
  `subprocess` call with a list argv and no shell.
- Extend `_parse_args` with `--rerun-alone`, `--at-ref [REF]` (default `HEAD`), `--python`, and keep the existing
  six options and their mutually exclusive `--update`/`--add` rule unchanged.
- Run one rerun per new id, serially, in sorted order, argv `-m pytest -p no:randomly <node id>` (`REQ-001`).
- For `--at-ref`, spawn the sibling once with the ids to check plus `--junitxml <scratch path>`, read the XML with
  `read_junit`, and map a child environment failure to exit `2` (`REQ-002`).
- Append one verdict line per classified id and one summary line per verdict class after the existing sections,
  and print neither block when no classification option is given (`REQ-003`, `REQ-006`).

### Details
- The three existing report sections, the `known failures:` line, `--update` and `--add`, and the exit selection
  `return 1 if result.new else 0` stay byte-identical (`REQ-006`).
- The tool never skips, deselects, xfails, or writes a baseline entry outside the two write modes (`REQ-005`).
- A rerun is one node id, so a solo pass proves only non-reproduction; no retry, no parallel run (Plan D5).

### Companion test files
- `tests/tools/test_compare_test_baseline.py`
  - Procedure: append the mapping, rerun-label, delegation, and report nodes (T-001 to T-004) with a patched
    module-level runner stand-in; the existing 24 functions stay byte-identical.
  - Validation: `uv run pytest tests/tools/test_compare_test_baseline.py -q -p no:randomly` exits 0.

## Compatibility considerations
- Default-form call sites must keep working unchanged: `tools/_validation_gate_defs.py:316-322`,
  `tools/run_tests_isolated.py:63`, `rules/tool-gates.md:72`, `skills/code-implementation/workflow.md:426`.
- The only importer is its own test module (`tests/tools/test_compare_test_baseline.py:14`); the six public
  functions keep their signatures.
- The new process-spawn direction to `tools/run_tests_at_ref.py` is a CLI contract, not an import, and `tools/`
  is outside every `.importlinter` contract (Plan, Path B architecture analysis).
- The tool's row in `tools/TOOL_DESCRIPTIONS.md` must state the new options — procedure `20261214-175533_05`.

## Security considerations
- The rerun and the delegation use list argv without a shell, so test ids and ref values are not interpreted by a
  shell (`REQ-002`, Plan `Constraints`).
- The XML the delegation reads is written outside `REPO_ROOT`, refused by the sibling tool's scratch rule; no
  network, database, or credential access is added.

## Rollback considerations
- Revert the commit; the default path is byte-identical, so no consumer behavior and no baseline file content
  changes (`REQ-006`).

## Validation plan
- Characterization: run the default form on a fixture JUnit XML before and after the change and compare the
  report byte for byte and the exit code (AC-3, AC-6).
- No-spawn contract: a patched-runner node that raises if the runner is called without a classification option
  records no call (AC-6).
- Baseline immutability: `git diff --stat tools/known_test_failures_baseline.txt` after a run with
  `--rerun-alone --at-ref` shows no diff (AC-6).
- Unit suite: `uv run pytest tests/tools/test_compare_test_baseline.py -q -p no:randomly`, exit 0 (T-001 to T-004).
- Manual classification: the load-dependent test with `--rerun-alone` and a known pre-existing failure with
  `--at-ref HEAD`; record the verdict lines, the summary lines, and the exit codes (AC-1 to AC-5).
- Gates: `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages`,
  `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`
  (8,548 B against 32,768 B, no baseline row), then `uv run python tools/run_validation_gates.py` (T-006).

## Completion criteria
- The default invocation prints the same report and exit code as before, and spawns nothing (AC-3, AC-6).
- Every measured id shape maps to a node id or is reported `unclassified`, never guessed (AC-4).
- Each option combination prints its labels and summary lines, and labels name observations only (AC-1, AC-3, AC-5).
- A new failure still makes the tool exit 1, and an input or baseline error still exits 2 (AC-6).
- The baseline file is unchanged by a classification run (AC-6).

## Out of Scope
- The baseline file format, the pytest integration, and the `flake` wording (Plan `Out of Scope`).
- Any change to `tools/run_tests_at_ref.py` (procedure `20261214-175533_02`), the tool-description row
  (`20261214-175533_05`), and the skill sentence (`20261214-175533_06`).
- Raising the `skills/code-implementation/workflow.md` size ceiling, an owner action (Plan D7).
- `deploy/deploy.sh`: no change needed, it syncs `scripts/`, `registry/`, `tests/`, `docs/` only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: `map_id_to_node` (new), the `Runner`/`runner` stand-in, and `--python` | Completed | 20261215-010636 | 20261215-010636 | REQ-001, REQ-004, REQ-006 |
| 2 | Phase 2: `--rerun-alone` with the exit-code labels | Completed | 20261215-010636 | 20261215-010636 | REQ-001, REQ-005 |
| 3 | Phase 3: `--at-ref [REF]` delegating to `tools/run_tests_at_ref.py` | Completed | 20261215-010636 | 20261215-010636 | REQ-002, REQ-006; after procedure `_02`. Deviation: the delegation sends the ids mapped to node ids, because the sibling takes pytest node ids and a raw JUnit id exits 4; an unmapped id is labeled `unclassified` and never sent |
| 4 | Phase 4: verdict and summary output, default path unchanged | Completed | 20261215-010636 | 20261215-010636 | REQ-003, REQ-006; `--at-ref` uses `nargs="?"` with `const="HEAD"` and `default=None` so the default run prints no block, as AC-3 requires |
| 5 | Companion tests: T-001 to T-004 in `tests/tools/test_compare_test_baseline.py` | Completed | 20261215-010636 | 20261215-010636 | existing 24 functions unchanged (append-only diff); 43 items pass |
| 6 | Run the validation sequence (`rules/toolchain.md`) and the two manual classifications | Completed | 20261215-010636 | 20261215-010636 | T-006; ruff format/check, mypy, module-size gate pass. Manual: `tests.shared.test_mcp_dedup_concurrency.TestOwnerConditionalLease::test_heartbeat_blocks_stale_recovery` is `passes alone` (exit 1) and `passes at HEAD` (exit 1); the baseline file shows no diff after the run |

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
- **Requirement ID**: `REQ-001` (rerun-alone classification), `REQ-002` (reference classification through the
  sibling tool), `REQ-003` (verdict and summary output), `REQ-004` (id-to-node-id mapping),
  `REQ-005` (exit-code verdicts and the no-skip rule), `REQ-006` (default behavior preserved)
- **Source issue**: `issues/20261213-170616_basecmp001_baseline-rerun-classify.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-002207_basecmp001_baseline-rerun-classify.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-175533
- **Related target files**: `tools/compare_test_baseline.py`, `tests/tools/test_compare_test_baseline.py`
