## Goal
- Replace the three overlapping procedure-check runners with one shared check table in a private helper and one tested public runner, so the structure, citation, and stale-reference checks are defined once, run in process where the repository already supports it, and are covered by tests.

## Priority
Medium

## Scope
- **In-Scope**:
  - A new private helper module owning the single check table and the per-document check loop.
  - A new public runner command taking procedure paths or a Plan selector, with `--only`, `--quiet`, and `--gates`.
  - Adding `check_procedure_line_citations.py` to the `_IN_PROCESS` map of `tools/_inprocess_checks.py`, gated on an equivalence test.
  - Deleting `tools/run_procedure_cycle_checks.py`, `tools/check_procedure_batch.py`, and `tools/check_procedure_stale_references.py`.
  - Tests for every public command of the new runner.
  - Inventory updates in `tools/TOOL_DESCRIPTIONS.md` and `tools/check_tool_descriptions_sync.py`.
- **Out-of-Scope**:
  - Changing what any checker detects (the checkers' rules, printed lines, and exit codes stay unchanged).
  - Editing `skills/*/workflow*.md` to call the unified runner (a separate follow-up once this Plan lands).
  - The validation gate runner `tools/run_validation_gates.py`, which keeps running checkers as separate commands.
  - The citation tools themselves (the sibling issue `citetool001` owns them).
- **Dependencies**: Related, no required order: `citetool001` (consolidate citation tools) and `toolinv001` (triage unreferenced tools). This Plan decides the disposition of its three runners, so the `toolinv001` inventory skips them. `citetool001` may later merge or rename the citation checker; the single check table then needs a one-entry update (recorded in Risks).

## Background
Verified against master at `39ce3a226` (the Issue itself was verified at `7f6e7ee35`; every claim was re-checked in Step 2 at the current HEAD and confirmed):
- `tools/run_procedure_cycle_checks.py` (one document; prints `name: pass` or `name: exit N`; adds a note for a `new_target_exists` finding on the document's own Target file; optional `--gates`), `tools/check_procedure_batch.py` (many documents; `--only`; prints `[name] path: exit N` or `clean: path`), and `tools/check_procedure_stale_references.py` (stale check only; documents selected from a Plan's pass timestamp marker or `--pattern`) each start the same checkers as subprocesses. The first two each keep their own copy of the same three-entry check table (`tools/run_procedure_cycle_checks.py:36-40` `CHECKS`; `tools/check_procedure_batch.py:31` `CHECKERS`; citations run with `--quiet` only in the latter) (checked in Step 2).
- `tools/_inprocess_checks.py` `run_checker` runs `detect_stale_references.py` and `check_workitem_structure.py` in process (`_IN_PROCESS` map at `tools/_inprocess_checks.py:33-36`) and falls back to a subprocess for any other tool. `finalize_procedures.py`, `mark_procedure_new_symbols.py`, `generate_repeated_procedures.py`, `generate_procedures_from_spec.py`, and `generate_issue_batch.py` use in-process checks; the three runners above do not (they import `subprocess` directly) (checked in Step 2).
- No test file references any of the three runners by name; none is referenced in `skills/`, `prompts/`, `rules/`, `docs/`, `AGENTS.md`, `routing.md`, `.github/workflows/`, `.pre-commit-config.yaml`, `tox.ini`, or the tracked memos. They are registered only in `tools/TOOL_DESCRIPTIONS.md` and in `WEAK_VERB_TOOLS` in `tools/check_tool_descriptions_sync.py:52-62` (checked in Step 2).
- `tools/detect_stale_references.py` is 40812 B against a 40812 B baseline entry in `tools/check_module_size_tools_baseline.txt` (tightened from 40884 B by `sizebase001` after this Plan was written; corrected in plan-to-implementation-procedure Step 3a), so it cannot grow; `tools/check_workitem_structure.py` (18637 B) has no baseline entry but the Issue constrains it too (checked in Step 2).
- Related archived work: `issues/done/20261130-135033_wfinproc001_in-process-procedure-checks.md` (introduced the in-process helper for four other tools) and `issues/done/20261130-094857_wiio003_workitem-status-close-consolidation.md` (same consolidation approach).

## Problem
The same three checks are wired up three times with slightly different options and output formats, none of the wirings is tested, and every run pays for a new interpreter per check per document although the helper that avoids it exists. The three `main()` functions are the most complex functions in the three files (radon C(13), C(12), C(13) in Step 5).

## Reason for Change
A change to a check (for example adding a fourth check, or changing how the citation checker is called) must be applied to every copy, and untested copies drift silently. The cost is small per run but repeats in every `code-implementation` cycle that uses them. No defect is observed, so the issue is maintainability work.

## Implementation Intent
Define the check table once in a private helper module under `tools/` and build the runner on `run_checker`. One public command takes procedure paths and, as alternatives, a Plan selector (the pass timestamp or `--pattern`), with `--only`, `--quiet`, and `--gates` carried over. Retire the three existing command names (recommended option approved by the memo1 owner-confirmation policy; see Design decisions D1). Keep every checker's own rules and CLI unchanged and do not grow the size-limited checkers. The surviving output format and exit codes are recorded in Design decisions D2.

## Requirements
- `REQ-001`: The check table exists in exactly one module (the new private helper); no runner keeps its own copy, and the three old runners are retired.
- `REQ-002`: The supported checks run in process via `tools/_inprocess_checks.py` `run_checker` (structure and stale today; citations once the equivalence test in Phase 1 shows identical exit codes and output); no per-document subprocess for the in-process checks.
- `REQ-003`: One public command accepts procedure paths or a Plan selector (`--plan`, `--pattern`), supports `--only`, `--quiet`, and `--gates`, keeps the `new_target_exists` note behavior, and returns exit codes 0 (no findings), 1 (any finding), 2 (usage or environment error).
- `REQ-004`: The checkers themselves are unchanged: `tools/detect_stale_references.py` and `tools/check_workitem_structure.py` do not grow, and `tools/check_procedure_line_citations.py`'s rules, printed lines, and exit codes do not change.
- `REQ-005`: Every public command of the unified runner has passing tests: a clean procedure, a stale one, a structurally incomplete one, the `new_target_exists` note, Plan-based selection, plus `--only`, `--quiet`, `--gates` wiring, and an in-process-versus-subprocess equivalence test for all three checks.
- `REQ-006`: `tools/TOOL_DESCRIPTIONS.md` and the `WEAK_VERB_TOOLS` table in `tools/check_tool_descriptions_sync.py` reflect the new inventory, including the pinned naming-convention prose count.
- `REQ-007`: A before-and-after comparison over the open procedures and one Plan with several procedures shows the same findings and the same pass-or-fail result for each check; any intentional output change is listed.
- `REQ-008`: `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py` pass.

## Implementation Target Files
**Freeze status**: Frozen (all nine rows `Verified` per Initial validation; the overlap check below lists candidates only)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_procedure_checks.py` | Create (new private helper module) | Owns the single check table, the per-document check loop on `run_checker`, the `new_target_exists` note logic, and the Plan-timestamp document selection | REQ-001, REQ-002, REQ-003 / AC-1, AC-3 | No shared helper exists today: the table is duplicated at `tools/run_procedure_cycle_checks.py:36-40` and `tools/check_procedure_batch.py:31` (checked in Step 2) | `tests/tools/test_procedure_checks.py` | Verified |
| `tools/_inprocess_checks.py` | Modify | Add `check_procedure_line_citations.py` to the `_IN_PROCESS` map so the citation check also runs in process | REQ-002 / AC-3 | `_IN_PROCESS` holds only the two mapped checkers (`tools/_inprocess_checks.py:33-36`); `tools/check_procedure_line_citations.py:92` defines `main(argv: list[str] \| None) -> int`, the same shape `run_checker` calls (checked in Step 2); equivalence test in Phase 1 gates the entry (UNK-02) | `tests/tools/test_procedure_checks.py` | Verified |
| `tools/check_procedures.py` | Create (new public runner) | The single public command: procedure paths or `--plan`/`--pattern`, `--only`, `--quiet`, `--gates`; exit codes 0/1/2 | REQ-003, REQ-007 / AC-2, AC-4 | The three runners' CLI surfaces and exit codes verified in Step 2; zero callers repo-wide (checked in Step 2 and Step 3) | `tests/tools/test_procedure_checks.py` | Verified |
| `tests/tools/test_procedure_checks.py` | Create (new test module) | Test coverage the three runners never had | REQ-005 / AC-3, AC-4 | No test file references any of the three runners today (checked in Step 2); `scan_change_consumers.py` found no test consumer (checked in Step 3) | `tests/tools/test_procedure_checks.py` | Verified |
| `tools/run_procedure_cycle_checks.py` | Delete (retired command name) | Superseded by `tools/check_procedures.py` | REQ-001, REQ-006 / AC-1, AC-5 | Repo-wide search found only self-references and the inventory registrations in `tools/TOOL_DESCRIPTIONS.md` and `WEAK_VERB_TOOLS` (checked in Step 2); consumer scan lists candidates only (checked in Step 3) | `tests/tools/test_procedure_checks.py` (replaces the behavior) | Verified |
| `tools/check_procedure_batch.py` | Delete (retired command name) | Superseded by `tools/check_procedures.py` | REQ-001, REQ-006 / AC-1, AC-5 | Repo-wide search found only self-reference and the `tools/TOOL_DESCRIPTIONS.md` row (checked in Step 2) | `tests/tools/test_procedure_checks.py` (replaces the behavior) | Verified |
| `tools/check_procedure_stale_references.py` | Delete (retired command name) | Superseded by `tools/check_procedures.py` Plan selection | REQ-001, REQ-006 / AC-1, AC-5 | Repo-wide search found only self-reference and the `tools/TOOL_DESCRIPTIONS.md` row (checked in Step 2) | `tests/tools/test_procedure_checks.py` (replaces the behavior) | Verified |
| `tools/check_tool_descriptions_sync.py` | Modify | Remove the `run_procedure_cycle_checks.py` entry from `WEAK_VERB_TOOLS` (6 entries remain) | REQ-006 / AC-5 | `WEAK_VERB_TOOLS` at `tools/check_tool_descriptions_sync.py:52-62`; a stale entry while the tool is deleted, or a missing entry while it exists, is reported by `find_naming_violations` (checked in Step 2) | `tests/tools/test_check_tool_descriptions_sync.py` (existing, unchanged) | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Remove the three retired rows; add rows for `check_procedures.py` and `_procedure_checks.py`; reconcile the naming-convention prose count with `len(WEAK_VERB_TOOLS)` after the entry removal (currently seven to six; re-derive from the dict at edit time if a sibling Plan added an entry first) | REQ-006 / AC-5 | `test_the_weak_verb_prose_count_matches_the_dict` pins the prose word against `len(WEAK_VERB_TOOLS)` (`tests/tools/test_check_tool_descriptions_sync.py:95-103`); `_EXEMPT` exempts only `__init__.py`, so the private helper needs a row (checked in Step 3) | `tests/tools/test_check_tool_descriptions_sync.py` (existing, unchanged) | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_procedure_line_citations.py` | Its CLI contract (`--quiet`, exit codes) is what the check table must call unchanged; `main(argv)` shape gates the `_IN_PROCESS` entry | REQ-002, REQ-004 |
| `tools/detect_stale_references.py` | Called unchanged through the check table; 40812 B baseline entry (equal to its size) forbids growth | REQ-004 |
| `tools/check_workitem_structure.py` | Called unchanged (`--file`) through the check table | REQ-004 |
| `tools/run_validation_gates.py` | `--gates` composes it exactly as `run_procedure_cycle_checks.py` does today | REQ-003 |
| `tests/tools/test_inprocess_checks.py` | Existing temporary-repository and monkeypatch fixture pattern for testing `run_checker` behavior | REQ-005 |
| `tests/tools/test_check_procedure_line_citations.py` | Existing fixture pattern for clean/stale/structurally-bad procedure documents | REQ-005 |

## Acceptance Criteria
- `AC-1` (REQ-001): The check table exists in exactly one module, and no runner keeps its own copy (verified by a repository search for the check names after deletion).
- `AC-2` (REQ-007): The before-and-after comparison over the open procedures and one Plan with several procedures shows the same findings and the same pass-or-fail result for each check; the intentional output-format change (D2) is listed in the change record.
- `AC-3` (REQ-002): The supported checks no longer start a subprocess per document (proved by a test that fails any `subprocess.run` during an in-process run).
- `AC-4` (REQ-003, REQ-005): Every public command of the unified runner has a passing test in `tests/tools/`.
- `AC-5` (REQ-006): `uv run python tools/check_tool_descriptions_sync.py` passes with the new inventory (helper row present, retired names gone, prose count equal to `len(WEAK_VERB_TOOLS)` after the entry removal).
- `AC-6` (REQ-008): `uv run python tools/run_validation_gates.py` passes.

## Tests
- `tests/tools/test_procedure_checks.py` (new), covering per `REQ-005`:
  - A clean procedure document exits 0 with every check reported as passing.
  - A procedure with a stale reference exits 1 and reports the stale finding.
  - A structurally incomplete procedure exits 1 and reports the structure finding.
  - A `(new)` target the cycle created is reported as the `new_target_exists` note, exit 0.
  - Plan-based selection (`--plan` pass-timestamp marker, and `--pattern`) picks the matching documents in row order.
  - `--only` restricts the executed checks; `--quiet` suppresses pass lines but keeps findings.
  - `--gates` invokes the gate runner once after the checks (wiring test, so the forwarding lines are covered).
  - In-process versus subprocess equivalence for all three checks on the three fixture document classes, gating the `REQ-002` citations map entry.
  - In-process proof: `subprocess.run` patched to raise during a normal run; structure, stale, and (if the map entry landed) citations still complete.
- Existing `tests/tools/test_check_tool_descriptions_sync.py` and `tests/tools/test_inprocess_checks.py` are run unchanged as regression guards (`REQ-006`, `REQ-002`).

## Documentation Impact
No `docs/*.md` change is required (`N/A: no docs/ file references the three runners — checked in Step 2`). `tools/TOOL_DESCRIPTIONS.md` must describe the unified runner, carry a row for the private helper, and note the three retired names via the deleted rows and the corrected weak-verb prose count (`REQ-006`).

## Assumptions
- The memo1 owner-confirmation policy ("examine in detail and proceed with the recommended option") authorizes resolving the Issue's three open questions as the Design decisions D1-D3 in this Plan; the owner can veto before implementation starts (then D1 becomes thin wrappers via a Plan amendment).
- No caller outside the repository (a personal shell history or cron flow) uses the three command names; this is unverifiable from the repository and is tracked as `UNK-01` with mitigation.
- The checkers are deterministic for the same input, so the parity comparison in Phase 2 is meaningful.
- No `scripts/` or `config/` file changes, so no deploy step is needed and no `deploy.sh` line changes (`not applicable (rsynced)`).
- Step 8b overlap check findings (candidates listed by `check_plan_target_overlaps.py` after the freeze): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the `testhost001` and `adrpres001` Plans and `tools/check_tool_descriptions_sync.py` by `testhost001`. Judged compatible: `adrpres001` edits only the `check_adr_preservation.py` rows; `testhost001` adds its own `WEAK_VERB_TOOLS` entry and tool row on different dict entries and table rows than this Plan's removals and additions; only the pinned weak-verb prose count is written by multiple Plans, and the pinned count test is the mechanism that keeps each landing's count reconciled — every implementer MUST re-read `len(WEAK_VERB_TOOLS)` before editing the prose line. No sequencing dependency is recorded beyond that re-read rule.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether an untracked personal habit or memo-driven flow outside the repository still invokes `run_procedure_cycle_checks.py`, `check_procedure_batch.py`, or `check_procedure_stale_references.py` by name | Repository search covers tracked content only; external invocations are not observable | Repo evidence found zero callers (Steps 2-3). D1 retires the names per the approved recommended option; if a caller surfaces, restore thin wrappers via a Plan amendment (cheap: the helper already implements the behavior) | False |
| UNK-02 | Whether `check_procedure_line_citations.py` behaves identically in process (import-time state, `sys.argv` handling) as it does as a subprocess | The equivalence test does not exist yet | Phase 1 writes the equivalence test first; on any divergence the `_IN_PROCESS` entry is removed (one line) and `run_checker`'s subprocess fallback preserves behavior; the runner code does not change | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for these same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_procedure_checks.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tools/_inprocess_checks.py` | Modify | Low | 2 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_procedures.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tests/tools/test_procedure_checks.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/run_procedure_cycle_checks.py` | Delete | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_procedure_batch.py` | Delete | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_procedure_stale_references.py` | Delete | Low | 2 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_tool_descriptions_sync.py` | Modify | Medium | 4 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 142 | High (100% single author) | not applicable (not rsynced) |

## Design
Path classification: Path B. Nine target rows, a new private module, a new public tool, a new test module, three tool deletions, and inventory-governance edits exceed the Path A limit; the full inspection ran in Step 3 and the four Path B analyses completed in Step 5 (`workflow-path-b.md`). Design decisions follow `skills/python-design` applied narrowly (Step 4 decision entries and the phase list).

### Architecture and contracts
- Dependency direction (one-way): `tools/check_procedures.py` (CLI, argument parsing, `--gates` composition) → `tools/_procedure_checks.py` (check table, document selection, per-document loop, `new_target_exists` note) → `tools/_inprocess_checks.py` (`run_checker`) → the unchanged checkers' `main(argv)`. No checker is imported by the CLI directly.
- `tools/` is not in `.importlinter`'s `root_packages` (`agent`, `db`, `mcp_servers`, `rag`, `shared`, `eventbus`, `audit_store`), so the import-layer contract does not bind these scripts; the one-way direction is the local convention enforced by review (checked in Step 3).
- Public contract of `tools/check_procedures.py`: `uv run python tools/check_procedures.py PROC.md [PROC.md ...] | --plan PLAN [--pattern GLOB] [--only STRUCTURE|CITATIONS|STALE] [--quiet] [--gates]`; exit 0 no findings, 1 any finding, 2 usage or environment error (identical to today's three runners).
- Output model (per document, per check): `<check>: pass` or `<check>: exit N` followed by the checker's own output; a `new_target_exists` finding on the document's own `### Target file` is printed as a note, not a finding (ported from `run_procedure_cycle_checks.py`); `--quiet` prints findings only; a document clean across all executed checks prints one summary line.

### Design decisions (alternatives, compatibility impact)
- `D1` — Command surface: retire the three command names; `check_procedures.py` is the only public command. Alternatives: keep three thin wrappers (rejected: keeps three CLIs, three inventory rows, and the `run_procedure_cycle_checks.py` weak-verb entry that `check_tool_descriptions_sync.py` flags as "widely referenced" when it is referenced nowhere; drift risk only reduced, not removed) or extend one existing runner and delete two (rejected: the surviving name `run_procedure_cycle_checks.py` keeps a weak verb, and `check_procedure_batch.py` names only batch use). Compatibility impact: no in-repo caller exists; external habits are `UNK-01` with a cheap wrapper-amendment fallback. Name verb: `check` (allowed verb; no weak-verb entry needed).
- `D2` — Surviving output format: the cycle runner's `<check>: pass` / `<check>: exit N` model (primary use is the per-cycle check in `code-implementation`); the batch runner's `clean: path` becomes the `--quiet` summary, and the stale runner's per-document summary is replaced by per-check lines. These two output-format changes are the only intentional deviations, recorded for AC-2. Pass-or-fail semantics and exit codes per check are unchanged.
- `D3` — Citations in process: add `check_procedure_line_citations.py` to the `_IN_PROCESS` map. The Issue requires "leave it a subprocess unless shown safe"; the signature (`main(argv: list[str] | None) -> int`) and side-effect-free module top match the two mapped checkers (checked in Step 2), and the equivalence test gates the entry (UNK-02). Alternative: keep it a subprocess (kept as the fallback if the equivalence test diverges; one-line revert).
- `D4` — Helper boundary: `tools/_procedure_checks.py` owns the table, selection, note logic, and the loop; the CLI owns only argument parsing and `--gates`. Alternative: put everything in `check_procedures.py` (rejected: the repository pattern for shared tool code is a private underscore module, cf. `_inprocess_checks.py`, `_tool_common.py`; a private helper also has no verb constraint). Alternative: keep a private module per concern (rejected: YAGNI, one helper is small).
- `D5` — `--gates` placement: stay in the public CLI and call `tools/run_validation_gates.py` as a subprocess once after the checks, exactly as `run_procedure_cycle_checks.py` does today; the gate runner itself is out of scope.

### Path B analyses (Step 5)
- Architecture: imports of all four current files are standard-library only (`argparse`, `re`, `subprocess`, `sys`, `pathlib`) (checked in Step 3); `.importlinter` excludes `tools/`; no cycle is possible with a one-way helper.
- Dependency graphing: repo-wide name search plus `tools/scan_change_consumers.py` (seeds: the three runner paths) found candidates only in the files themselves and the inventory registrations (`TOOL_DESCRIPTIONS.md` rows and the `WEAK_VERB_TOOLS` entry, both target rows 8-9); no testmon test consumer was listed (checked in Step 3). Files requiring changes: exactly the nine rows above.
- Historical: each of the four current files has one commit in the last 30 days (creation commits), so churn is minimal and no high-churn file is touched (checked in Step 3); radon shows the three runner `main()` functions are C(12)-C(13), the complexity being consolidated.
- Operational dependency inspection: N/A — the change touches no MCP server, service port, database file, or dependency version, so no `ss`/`fuser`/`pip-audit` run applies (checked in Step 3). Persisted schema check: N/A (no DDL or migration).
- Validation quality baseline (Step 5, commands recorded in the Validation plan): vulture (min-confidence 80) over `scripts/` plus the four Python current files reported only eight pre-existing unused-variable findings in `scripts/` and none in the targets; bandit over `scripts/` reported 43 pre-existing Low-severity findings (0 Medium/High) under `pyproject.toml`, and the four target files carry four pre-existing High-confidence subprocess-import findings (files unchanged today, so this is baseline, not new).

### Predictable fallout checklist (Step 3, `workflow-edge.md`)
- Module size: the two new files are new small modules; `tools/_inprocess_checks.py` (3510 B) gains one map line, far below the 32768 B gate; the size-limited `tools/detect_stale_references.py` is not touched. Not affected: no split row needed.
- Skill size: no covered instruction file gains text — the three runners are referenced in no `skills/`, `rules/`, `prompts/`, `templates/`, `routing.md`, or `AGENTS.md` line (checked in Step 2). Not affected.
- Pinned counts: `tests/tools/test_check_tool_descriptions_sync.py:95-103` pins the TOOL_DESCRIPTIONS prose word ("the seven tools that start with `manage` or `run`") against `len(WEAK_VERB_TOOLS)`; the Plan edits both in row 8-9 within one commit (release unit 1). No other test pins an inventory count (checked in Step 3).
- Tool inventory: rows 8-9 are the target rows for `check_tool_descriptions_sync.py` and `tools/TOOL_DESCRIPTIONS.md`, including the helper row (private modules need a row: `_EXEMPT` covers only `__init__.py`) (checked in Step 3).
- Generated blocks: `tools/` is not a generated-reference-table domain and no `docs/` content names the runners (checked in Step 2). Not affected.

## Implementation steps
1. **Phase 1: Additive unification** (rows 1-4; behavior-additive, so every current consumer keeps working until Phase 3, but not independently validatable: the two new tool files fail `tools/check_tool_descriptions_sync.py` as `exists in tools/ but is not mentioned in TOOL_DESCRIPTIONS.md` until Phase 3 adds their rows — probed in plan-to-implementation-procedure Step 3a — so Phases 1-3 are one release unit)
   - [ ] Write `tests/tools/test_procedure_checks.py` red-first for the helper and the CLI contract (clean / stale / structurally incomplete / `new_target_exists` note / Plan selection / `--only` / `--quiet` / `--gates` wiring / in-process proof) (`REQ-005`; `tests/tools/test_procedure_checks.py`)
   - [ ] Create `tools/_procedure_checks.py`: single check table, `run_checker`-based per-document loop, `new_target_exists` note, Plan-timestamp selection (`REQ-001`, `REQ-002`, `REQ-003`; `tools/_procedure_checks.py`)
   - [ ] Add the `check_procedure_line_citations.py` entry to the `_IN_PROCESS` map in `tools/_inprocess_checks.py`, gated by the equivalence test (revert the one line on divergence, UNK-02) (`REQ-002`; `tools/_inprocess_checks.py`)
   - [ ] Create `tools/check_procedures.py` as the single public command (`--plan`, `--pattern`, `--only`, `--quiet`, `--gates`; exit 0/1/2) and make the Phase 1 tests green (`REQ-003`, `REQ-005`; `tools/check_procedures.py`)
2. **Phase 2: Parity evidence** (row 3)
   - [ ] Run the three current runners and `tools/check_procedures.py` over the open `implementations/` procedure documents and one Plan with several procedures; compare per-check findings and pass-or-fail results and record the comparison plus the two intentional output-format changes (D2) in the implementation record (`REQ-007`; `tools/check_procedures.py`)
3. **Phase 3: Retire the old runners and sync the inventory** (rows 5-9; release unit 1)
   - [ ] Delete `tools/run_procedure_cycle_checks.py`, `tools/check_procedure_batch.py`, and `tools/check_procedure_stale_references.py` (`REQ-001`, `REQ-006`; `tools/run_procedure_cycle_checks.py`, `tools/check_procedure_batch.py`, `tools/check_procedure_stale_references.py`)
   - [ ] Remove the `run_procedure_cycle_checks.py` entry from `WEAK_VERB_TOOLS` (`REQ-006`; `tools/check_tool_descriptions_sync.py`)
   - [ ] Update `tools/TOOL_DESCRIPTIONS.md`: delete the three rows, add rows for `check_procedures.py` and `_procedure_checks.py`, and reconcile the naming-convention prose count with `len(WEAK_VERB_TOOLS)` re-read at edit time (`REQ-006`; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Run the full validation sequence (Validation plan) and a manual smoke run of `tools/check_procedures.py` against live `implementations/` content per `routing.md` "Adding a new tool" (`REQ-008`)

No deploy step: no `scripts/` or `config/` file changes (`skills/deploy` hand-off not needed).

### Release units
**Unit**: retire-and-inventory | **Phases**: 1, 2, 3 | **Reason**: the new tool files of Phase 1 cannot be validated alone because `check_tool_descriptions_sync.py` reports a live tool without a `tools/TOOL_DESCRIPTIONS.md` row until Phase 3 adds it, and rows 5-9 cannot be validated alone — `check_tool_descriptions_sync.py` fails if a `tools/TOOL_DESCRIPTIONS.md` row names a deleted tool, if the `WEAK_VERB_TOOLS` entry is removed while the tool exists (or kept after deletion), or if the pinned prose count diverges from the dict length; they must land in one commit.

## Validation plan
Baseline (Step 5, commands run without `--fail-under`): `radon cc` on the four current files (results recorded in Problem); `uv run vulture scripts/ tools/run_procedure_cycle_checks.py tools/check_procedure_batch.py tools/check_procedure_stale_references.py tools/_inprocess_checks.py --min-confidence 80` (eight pre-existing findings in `scripts/`, none in the targets); `uv run bandit -r scripts/ -c pyproject.toml` (43 pre-existing Low, 0 Medium/High) and bandit over the four target files (four pre-existing High-confidence subprocess findings); `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` then `uv run coverage xml` then `uv run diff-cover coverage.xml --compare-branch=master` — recorded baseline at clean HEAD `39ce3a226`: the suite ran 4 failed / 19465 passed / 1 skipped, all four failures registered in `tools/known_test_failures_baseline.txt` (the fifth registered `legacy_memory_surface_inventory` fence carries `@pytest.mark.repo_scan` and is deselected by the marker filter); diff-cover reported "No lines with coverage information in this diff" because the working tree matched `master`. The Plan raises diff-cover coverage to the `rules/toolchain.md` section 7 threshold (`--fail-under=90`): the new helper and CLI are fully covered by `tests/tools/test_procedure_checks.py`.

| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/_procedure_checks.py` | Unit (fixture procedures in a temporary repository, per `tests/tools/test_inprocess_checks.py` pattern) | `uv run pytest tests/tools/test_procedure_checks.py` | All cases pass; single table importable only from the helper (AC-1) |
| `tools/_inprocess_checks.py` | Unit (equivalence and in-process proof) | `uv run pytest tests/tools/test_procedure_checks.py tests/tools/test_inprocess_checks.py` | In-process and subprocess agree on all three checks; no `subprocess.run` during in-process checks (AC-3) |
| `tools/check_procedures.py` | Unit + manual smoke | `uv run pytest tests/tools/test_procedure_checks.py`; `uv run python tools/check_procedures.py implementations/*.md --quiet`; `uv run python tools/check_procedures.py --plan <plan with several procedures>` | Exit 0/1/2 contract holds; smoke runs report the same findings as today's runners (AC-2, AC-4) |
| `tools/run_procedure_cycle_checks.py`, `tools/check_procedure_batch.py`, `tools/check_procedure_stale_references.py` | Deletion check | `rg -F "run_procedure_cycle_checks\|check_procedure_batch\|check_procedure_stale_references" .` | Only historical records (plans, implementations/done, commit history) match; no live reference (AC-1) |
| `tools/check_tool_descriptions_sync.py`, `tools/TOOL_DESCRIPTIONS.md` | Existing regression tests | `uv run pytest tests/tools/test_check_tool_descriptions_sync.py`; `uv run python tools/check_tool_descriptions_sync.py` | Naming, weak-verb count, prose count, and live-versus-documented inventory all pass (AC-5) |
| Whole diff | Gates + suite + coverage | `uv run ruff format --check` / `uv run ruff check` on changed `tools/` and `tests/tools/` files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `uv run bandit -r tools/ -c pyproject.toml` on changed files; `uv run pytest tests/`; diff-cover sequence with `--fail-under=90`; `uv run python tools/run_validation_gates.py` | All gates green; diff coverage at or above 90% (AC-6) |

## Risks
- **Risk**: an untracked personal flow outside the repository uses a retired command name → **Mitigation**: the unified command covers every capability of the three runners (paths, Plan selection, `--only`, `--quiet`, `--gates`); restoring a thin wrapper over `tools/_procedure_checks.py` is a small amendment (`UNK-01`).
- **Risk**: `citetool001` may later merge or rename `check_procedure_line_citations.py`, breaking the check table entry → **Mitigation**: the table exists in one module, so a rename is a one-entry edit in `tools/_procedure_checks.py`; the sequencing note is recorded in Scope and will be checked again when `citetool001` is planned.
- **Risk**: running the citation checker in process changes behavior on some input (shared interpreter state, stdout capture differences) → **Mitigation**: the Phase 1 equivalence test compares exit codes and captured output for all three fixture document classes before the map entry is kept; on divergence the one-line map removal restores today's subprocess path without touching the runner (UNK-02).
- **Risk**: deleting the weak-verb dict entry and the TOOL_DESCRIPTIONS rows out of sync breaks the inventory checker → **Mitigation**: rows 5-9 are one release unit validated by the existing `test_check_tool_descriptions_sync.py` tests plus `check_tool_descriptions_sync.py` itself.
- **Risk**: new subprocess usage in the `--gates` wiring re-triggers bandit findings → **Mitigation**: follow the existing `# nosec` justification convention already used in `tools/run_procedure_cycle_checks.py` (fixed argv, no shell).

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: add `tests/tools/test_procedure_checks.py`, `tools/_procedure_checks.py`, the `_IN_PROCESS` entry in `tools/_inprocess_checks.py`, and `tools/check_procedures.py` | Completed | — | 20261213-132755 |  |
| 2 | Phase 2: parity comparison over live `implementations/` documents and one Plan with several procedures | Completed | — | 20261213-132755 |  |
| 3 | Phase 3: delete the three runners; update `tools/check_tool_descriptions_sync.py` and `tools/TOOL_DESCRIPTIONS.md`; full validation and smoke run | Completed | — | 20261213-132755 | Release unit 1 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-114839_01_tools__procedure_checks.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-114839_02_tools__inprocess_checks.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-114839_03_tools_check_procedures.py.md | 1,2,3 | Procedure | Completed | — | — |
| implementations/20261213-114839_04_tests_tools_test_procedure_checks.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-114839_05_tools_run_procedure_cycle_checks.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-114839_06_tools_check_procedure_batch.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-114839_07_tools_check_procedure_stale_references.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-114839_08_tools_check_tool_descriptions_sync.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-114839_09_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261212-130111_procchk001_unify-procedure-check-runners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-095612
- **Evidence revision**: 39ce3a226c11a69eb80432a546f960e6cf7d31ab — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: tools/_procedure_checks.py, tools/_inprocess_checks.py, tools/check_procedures.py, tests/tools/test_procedure_checks.py, tools/run_procedure_cycle_checks.py, tools/check_procedure_batch.py, tools/check_procedure_stale_references.py, tools/check_tool_descriptions_sync.py, tools/TOOL_DESCRIPTIONS.md — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes / Acceptance Criteria; duplicated tables at `tools/run_procedure_cycle_checks.py:36-40`, `tools/check_procedure_batch.py:31` (Step 2) | `tools/_procedure_checks.py` | 1 | AC-1, AC-3 | `tests/tools/test_procedure_checks.py` | Confirmed by repository evidence |
| REQ-002 | Background / Required Changes; no shared helper today (Step 2) | `tools/_procedure_checks.py` | 1 | AC-1, AC-3 | `tests/tools/test_procedure_checks.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent; runners' CLI surfaces and exit codes verified (Step 2) | `tools/_procedure_checks.py` | 1 | AC-1, AC-3 | `tests/tools/test_procedure_checks.py` | Derived from confirmed evidence |
| REQ-002 | Background; `_IN_PROCESS` map at `tools/_inprocess_checks.py:33-36`, `tools/check_procedure_line_citations.py:92` `main(argv)` shape (Step 2) | `tools/_inprocess_checks.py` | 1 | AC-3 | `tests/tools/test_procedure_checks.py` | Derived from confirmed evidence (UNK-02 gates the map entry) |
| REQ-003 | Implementation Intent (one public command with `--plan`, `--pattern`, `--only`, `--quiet`, `--gates`) | `tools/check_procedures.py` | 1, 2, 3 | AC-2, AC-4 | `tests/tools/test_procedure_checks.py` | Derived from confirmed evidence |
| REQ-007 | Acceptance Criteria (before-and-after parity over live procedures) | `tools/check_procedures.py` | 1, 2, 3 | AC-2, AC-4 | Phase 2 parity comparison record | Derived from confirmed evidence |
| REQ-005 | Required Changes / Testing Expectations | `tests/tools/test_procedure_checks.py` | 1 | AC-3, AC-4 | `uv run pytest tests/tools/test_procedure_checks.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes ("make the three tools use it or retire the redundant ones"); zero callers (Step 2-3) | `tools/run_procedure_cycle_checks.py` | 3 | AC-1, AC-5 | Deletion check in the Validation plan | Confirmed by repository evidence |
| REQ-006 | Required Changes / Documentation Impact | `tools/run_procedure_cycle_checks.py` | 3 | AC-1, AC-5 | `tests/tools/test_check_tool_descriptions_sync.py` | Confirmed by repository evidence |
| REQ-001 | Same as the `tools/run_procedure_cycle_checks.py` row | `tools/check_procedure_batch.py` | 3 | AC-1, AC-5 | Deletion check in the Validation plan | Confirmed by repository evidence |
| REQ-006 | Required Changes / Documentation Impact | `tools/check_procedure_batch.py` | 3 | AC-1, AC-5 | `tests/tools/test_check_tool_descriptions_sync.py` | Confirmed by repository evidence |
| REQ-001 | Same as the `tools/run_procedure_cycle_checks.py` row | `tools/check_procedure_stale_references.py` | 3 | AC-1, AC-5 | Deletion check in the Validation plan | Confirmed by repository evidence |
| REQ-006 | Required Changes / Documentation Impact | `tools/check_procedure_stale_references.py` | 3 | AC-1, AC-5 | `tests/tools/test_check_tool_descriptions_sync.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes ("Update ... the weak-verb table entry"); `WEAK_VERB_TOOLS` at `tools/check_tool_descriptions_sync.py:52-62` (Step 2) | `tools/check_tool_descriptions_sync.py` | 3 | AC-5 | `tests/tools/test_check_tool_descriptions_sync.py` | Confirmed by repository evidence |
| REQ-006 | Documentation Impact; pinned prose count at `tests/tools/test_check_tool_descriptions_sync.py:95-103` (Step 3) | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-5 | `uv run python tools/check_tool_descriptions_sync.py` | Confirmed by repository evidence |
| REQ-004 | Constraints; `detect_stale_references.py` 40812 B vs 40812 B baseline entry (Step 2; Step 3a of plan-to-implementation-procedure re-read the baseline row) | N/A: constraint on reference files, no modification target | 1, 2, 3 | AC-6 | `tools/check_module_size_tools_baseline.txt` gate; ruff/mypy/bandit runs in the Validation plan | Confirmed by repository evidence |
| REQ-008 | Acceptance Criteria | N/A: repository-wide validation gate run, no file target | 3 | AC-6 | `uv run python tools/run_validation_gates.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-114839 -->
