## Goal
- Make `tools/check_plan_citations.py` a usable pre-filing citation check for Issue documents:
  extend the citation grammar to the extensions work items actually cite (`.sh`, `.yml`, `.txt`
  alongside the current whitelist), report a `path:N-M` citation whose end line is past the end of
  the cited file, and state the accepted document kinds in the tool's own documentation, so the
  `skills/issue-creator` Phase 9c checklist can require the check before an Issue is written.

## Priority
Low

## Scope
- **In-Scope**:
  - `tools/check_plan_citations.py`: the citation regex extension list and the end-of-range finding.
  - `tests/tools/test_check_plan_citations.py`: tests for both behaviors, for an Issue document and
    for a Plan document.
  - `tools/TOOL_DESCRIPTIONS.md`: the two rows that describe this tool (the behavior row and the
    scope/usage row).
  - `skills/issue-creator/workflow.md`: one Phase 9c checklist item.
  - `tools/check_skill_size_baseline.txt`: the new ceiling for `skills/issue-creator/workflow.md`
    with its justification comment, when the added line takes the file past its recorded ceiling.
- **Out-of-Scope**:
  - Judging semantic staleness: a citation that points at the wrong line but stays inside the file
    is printed, not judged (Issue Out of Scope). `tools/check_procedure_line_citations.py` already
    reports that class as `drift`; this Plan does not change it.
  - Citations written without a directory component, such as the Source Issue's bare `start_agent.sh`
    line 309: the regex requires an extension but not a directory, and a bare name resolves against
    `--root`, so it is already a finding when its extension is whitelisted (the Source Issue's bare
    `manage_binaries.py` lines 274-343 print `MISSING FILE`, exit 1). This Plan adds no tree search for a
    bare name: widening the whitelist turns the two `.sh` bare names in the same document into
    `MISSING FILE` findings too. Recorded as Unknown `UNK-01`, not implemented.
  - Archived documents under `issues/done/`, `plans/done/`, and `implementations/done/`: no
    document is rewritten, and no re-baselining of their existing findings is performed.
  - `docs/*.md`: no file under `docs/` names this tool (see Documentation Impact).
- **Dependencies**: N/A: none.

## Background
- Stale citations found by adversarial verification on 2026-12-11, all of them semantic (the cited
  line existed, it no longer held the cited content): llmgate001 cited `deploy/start_agent.sh:309`
  where `export LLMAGENT_CONFIG_DIR` is now line 312, and the deployment guide `:353` where the
  LLM-gate table row is now line 355; binswap001 cited `tools/manage_binaries.py:274-343` where
  `def swap(` is now line 314; adrdev001 cited an ADR-008 size ceiling of 66597 B while
  `tools/_docs_size_exceptions.py:29` records 68132 B for a 68132 B file. All four cited files were
  re-measured at `8adc2362d` (323, 385, 521 and 700 lines) (Operationally observed).
- `tools/check_plan_citations.py` (2791 B) already accepts any document path, already prints each
  cited line, already names `MISSING FILE` and `OUT OF RANGE`, and already exits 1 on findings and 2
  on a usage or environment error (`tools/check_plan_citations.py:51-85`) (Explicit in code). The
  Issue's Background claim that the tool runs "without a pass/fail" and its Required Change that asks
  to "add an exit code" are stale against the current code; this Plan implements the two real gaps
  described in Design: the extension whitelist and the end-of-range line.
- The citation regex whitelists six extensions: `` `([A-Za-z0-9_./-]+\.(?:py|json|toml|md|yaml|sql)):(\d+)(?:-(\d+))?` ``
  (`tools/check_plan_citations.py:31-33`) (Explicit in code). Measured over `issues/done/`,
  `plans/done/`, `implementations/done/`, `issues/`, `plans/` and `implementations/` with that grammar
  extended to `sh|yml|txt`, counting distinct `path:LINE` citations per document: 324 archived citations
  (194 `.sh`, 98 `.yml`, 32 `.txt`) and 10 in active documents (7 `.sh`, 3 `.txt`) are invisible to the
  tool today (Operationally observed).
- `skills/issue-creator/workflow.md` Step 9c Final checklist has no citation item
  (`skills/issue-creator/workflow.md:309-321`) (Explicit in docs).

## Problem
A stale citation costs a correction cycle in the planning step and can point an implementer at the
wrong line. The check that catches the two mechanically detectable classes (a missing path, a line
past EOF) is not run at filing time, and for `.sh`/`.yml`/`.txt` citations it cannot run at all.

## Reason for Change
The check already exists for Plans; extending it is a small change that moves detection to the
filing step, where a stale citation is cheapest to fix.

## Implementation Intent
Keep the Plan behavior unchanged. Extend the citation grammar to the extensions work items cite, add
one finding for an end-of-range line, document the Issue-document acceptance in the tool's own
descriptions, and add one Phase 9c checklist line that runs the tool on the drafted Issue. Report
commands and exit codes.

## Requirements
- `REQ-001`: `tools/check_plan_citations.py` recognizes backticked citations ending in `.sh`,
  `.yml` and `.txt` in addition to the current `py|json|toml|md|yaml|sql` whitelist, and prints the
  cited lines for them exactly as it does for a whitelisted extension; a non-whitelisted extension
  (for example a URL such as `` `http://192.168.11.228:8080` ``) stays unmatched.
- `REQ-002`: for a `path:N-M` citation, the tool reports a finding when `M` is past the end of the
  cited file and stops clamping the end line silently. The existing `OUT OF RANGE` finding for a
  start line past EOF is unchanged.
- `REQ-003`: the tool's own documentation states the accepted document kinds and the finding rules:
  the `Usage` section of its module docstring and both rows of `tools/TOOL_DESCRIPTIONS.md` that
  describe it (the behavior row and the scope row, whose scope text currently says "one Plan file
  under `plans/`").
- `REQ-004`: `skills/issue-creator/workflow.md` Step 9c checklist gains one item that runs
  `uv run python tools/check_plan_citations.py` on the drafted Issue, and the skill stays within its
  size ceiling: when the added line takes the file past its recorded ceiling, the new ceiling is
  recorded in `tools/check_skill_size_baseline.txt` with a justification comment.

## Implementation Target Files
**Freeze status**: Frozen (Step 8b: every row `Verified`, `finalize_plan.py --apply` passed its
`audit_plan_target_paths.py` check on this table, and the section's additional checks pass).

This table is the canonical, frozen source of implementation scope for this Plan. Once `Frozen`,
`Implementation steps`, `Acceptance criteria`, and every downstream `plan-to-implementation-procedure`
document MUST reference file paths only from this table — no other file may be treated as a
modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_plan_citations.py` | Modify | Add `.sh`, `.yml`, `.txt` to the extension whitelist and emit a finding for an end-of-range citation instead of clamping the end line; state the accepted document kinds in the module docstring's `Usage` line. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `tools/check_plan_citations.py:31-33` (whitelist), `:51-85` (`main`, findings, exit codes) | `tests/tools/test_check_plan_citations.py` | Verified |
| `tests/tools/test_check_plan_citations.py` | Modify | Add tests for the extended extensions and the end-of-range finding, covering both an Issue document and a Plan document. | REQ-001, REQ-002, REQ-004; AC-1, AC-2 | `tests/tools/test_check_plan_citations.py:15` (`import ... as cpc`), `:32-91` (existing cases) | `tests/tools/test_check_plan_citations.py` | Verified |
| `skills/issue-creator/workflow.md` | Modify | Add the citation-check item to the Step 9c Final checklist. | REQ-004; AC-4 | `skills/issue-creator/workflow.md:309-321` (Step 9c items, none citing a checker) | `N/A: validated by command, not a unit test` (`uv run python tools/check_skill_size.py --headroom skills/issue-creator/workflow.md`) | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Update the two rows that describe the tool: the behavior row and the scope row, whose scope text names only a Plan. | REQ-003; AC-3 | `tools/TOOL_DESCRIPTIONS.md:158` (behavior row), `:401` (scope row: "one Plan file under `plans/`") | `N/A: validated by` `uv run python tools/check_tool_descriptions_sync.py` | Verified |
| `tools/check_skill_size_baseline.txt` | Modify | Record the new ceiling for `skills/issue-creator/workflow.md` with a justification comment when REQ-004's line exceeds the recorded headroom. | REQ-004; AC-4 | `tools/check_skill_size_baseline.txt:13` (`skills/issue-creator/workflow.md 22807`), `:21-26` (precedent for a justification comment) | `N/A: validated by command` (`uv run python tools/check_skill_size.py`) | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze) for the
full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file group, or a
  vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT appear as a row — list each
  file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as its own row
  when it requires modification — do not fold it into the row for the source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be `Verified`
  before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed position, so
  the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this
  table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories, glob patterns,
components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_procedure_line_citations.py` | The sibling checker that already reports `missing_file`, `out_of_range` and `drift` for `path:N` and `path:N-M` citations, including an optional extension; its extension list is a separate grammar that REQ-001 must not silently merge with | REQ-001, REQ-002; `UNK-02` |
| `tools/_tool_common.py` | Supplies `EXIT_FINDINGS` and `REPO_ROOT` used by the tool's finding and exit-code paths | REQ-001, REQ-002 |
| `tools/check_skill_size.py` | Supplies the ceiling, baseline and headroom semantics that REQ-004's size handling depends on (`evaluate`, `--headroom`, `--update-baseline`) | REQ-004; row 5 |
| `skills/issue-creator/SKILL.md` | The skill's Phase overview and Final Rule, which bound where a Phase 9c checklist item may be stated | REQ-004 |
| `templates/issue.md` | The Issue field order that Phase 9c item wording must not contradict | REQ-004 |
| `rules/toolchain.md` | The validation sequence (sections 1-8) each phase must satisfy | REQ-001..REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-001): a document citing `` `deploy/start_agent.sh:312` `` exits 0 and prints line 312;
  a document citing a `.sh` line past the end of that file exits 1 and names the citation. A
  non-whitelisted extension stays unmatched: `` `http://192.168.11.228:8080` `` produces no finding
  and no printed line.
- `AC-2` (REQ-002): a citation whose end line is past the end of the cited file exits 1 and names
  that citation; the existing start-past-EOF `OUT OF RANGE` finding still reports, with its current
  wording.
- `AC-3` (REQ-003): the docstring `Usage`, `tools/TOOL_DESCRIPTIONS.md` row 158 and row 401 all state
  that the tool reads a Plan or Issue document, list the accepted extensions, and name both finding
  classes; `uv run python tools/check_tool_descriptions_sync.py` exits 0.
- `AC-4` (REQ-004): the Step 9c checklist contains the citation item, and
  `uv run python tools/check_skill_size.py` exits 0 with `skills/issue-creator/workflow.md` at or
  under its recorded ceiling; if the ceiling changed, the baseline file carries the new number and
  its justification comment.

## Tests
- `T-1` (REQ-001): unit tests in `tests/tools/test_check_plan_citations.py` — a `.sh` citation prints
  the cited line and exits 0; an out-of-range `.sh` citation exits 1 and names it; a non-whitelisted
  extension (`.json`-free URL form, for example `http://192.168.11.228:8080`) yields no finding and
  no printed line. Each test runs against a synthesized document under both an `issues/`-shaped and a
  `plans/`-shaped path in the fixture root.
- `T-2` (REQ-002): a unit test where the cited file is shorter than the cited end line: exit 1, the
  citation named; plus the retained start-past-EOF case, which must keep reporting.
- `T-3` (mutation check, REQ-001 and REQ-002): revert the whitelist extension and confirm `T-1`
  fails; revert the end-of-range check and confirm `T-2` fails.
- `T-4` (REQ-003, documentation consistency): `uv run python tools/check_tool_descriptions_sync.py`
  exits 0 after `tools/TOOL_DESCRIPTIONS.md` is updated.
- `T-5` (REQ-004): `uv run python tools/check_skill_size.py --headroom skills/issue-creator/workflow.md`
  reports size, ceiling and headroom, and `uv run python tools/check_skill_size.py` exits 0.
- `T-6` (smoke, all REQs): live runs — `uv run python tools/check_plan_citations.py
  issues/done/20261211-104231_issuecite001_check-issue-citations.md` (before the change it exits 1 naming
  `manage_binaries.py`; after it exits 1 naming `build_binaries.sh`, `manage_binaries.py` and
  `start_agent.sh`, all `MISSING FILE`, with no `OUT OF RANGE` or end-of-range finding for them) and one
  archived Plan with citations (exit 0, output byte-identical to the pre-change run).
- `T-7` (regression): `uv run pytest tests/tools/test_check_plan_citations.py -q`, then the full
  suite and the `diff-cover` gate of `rules/toolchain.md` section 7.

## Documentation Impact
N/A for `docs/*.md`: no file under `docs/` names `check_plan_citations.py` or
`check_procedure_line_citations.py` (the Step 2 search of `docs/` for both names returned no match),
so no `docs/00_index.md` task-scope row applies. The documentation this Plan changes is the `tools/`
inventory (`tools/TOOL_DESCRIPTIONS.md`, row 401 and row 158) and the instruction file
`skills/issue-creator/workflow.md`, both driven by REQ-003 and REQ-004.

## Assumptions
- The Phase 9c line is added to the existing checklist list (after the `templates/issue.md` field
  order item at `skills/issue-creator/workflow.md:321`); the Phase 9c "On an unchecked item" recovery
  text already routes an unchecked item to the phase that owns it, so no new recovery text is needed
  (judgment during analysis).
- The extension whitelist may be extended without re-baselining documents: `check_plan_citations.py`
  is not a pre-commit hook or a `tools/run_validation_gates.py` gate (the Step 3 search of
  `.pre-commit-config.yaml`, `.github/`, and `tools/run_validation_gates.py` for its name returned no
  match), so newly visible citations in archived documents produce findings only when the tool is run
  on them explicitly (verified at `8adc2362d`).
- A bare file name without a directory component is invisible only while its extension is outside the
  whitelist: the Source Issue's bare `manage_binaries.py` lines 274-343 are already a finding (measured:
  `MISSING FILE: manage_binaries.py`, exit 1), and with the extended whitelist the same run names three
  paths (`build_binaries.sh`, `manage_binaries.py`, `start_agent.sh`), all `MISSING FILE`, all resolved
  against `--root`. The cited files exist elsewhere in the tree (`deploy/start_agent.sh`,
  `deploy/build_binaries.sh`, `tools/manage_binaries.py`) and neither citation tool searches the tree for a
  bare name, so REQ-001 makes three findings visible in one archived Issue and rewrites no document.
  Recorded as `UNK-01`.
- Active documents hold 8 citations whose extension lies outside today's whitelist (5 `.sh`, 3 `.txt`), in
  four documents: this Plan (4) and three of the procedures it generates. Of the 40 active documents that
  contain a line citation, 38 report no finding under either grammar; the two that do are
  `implementations/20261211-124040_1_scripts_mcp_servers_git_git_tools.py.md` (2 `OUT OF RANGE`, `.py`, so
  reported today) and the row 1 procedure written by this Plan (3 `MISSING FILE` under the extended grammar,
  1 under today's). The blast radius of REQ-001 is therefore confined to documents an operator chooses to
  check (Operationally observed).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | A bare file name already resolves against `--root` and reports `MISSING FILE` when its extension is whitelisted (measured: the Source Issue's bare `manage_binaries.py` lines 274-343 make the run exit 1 today). Should the checker instead locate a unique match in the tree, so a bare `start_agent.sh` line 309 resolves to `deploy/start_agent.sh` line 309? Widening the whitelist makes the question visible: the Source Issue's bare `start_agent.sh` and `build_binaries.sh` citations become `MISSING FILE` findings although `deploy/start_agent.sh` and `deploy/build_binaries.sh` exist. | No owner decision recorded; no citation tool searches the tree for a bare name today | Owner decision; if adopted, a separate Plan changes both citation grammars together, because two grammars must not diverge | False |
| UNK-02 | Which tool the Phase 9c checklist should name: `check_plan_citations.py` (prints cited lines, the Issue's request) or `check_procedure_line_citations.py` (reports `missing_file`, `out_of_range` and semantic `drift` for any document) | Measured over the 12 documents then in `issues/`: exits 0 on 11 and 1 on `issues/20261211-103016_mcpdocs001_stale-mcp-audit-statements.md`, whose single `not_in_cited_range` finding is a pairing artifact rather than a defect in the Issue — the checker searches the cited docs line for the backticked identifier in the same sentence (`tools/check_procedure_line_citations.py:34`), which there names a `scripts/` source file with the prose form "line 92"; its grammar also reports a `http://host` URL as `missing_file` on its `//host` fragment | Resolved by that measurement, recorded in `implementations/20261211-213915_03_skills_issue-creator_workflow.md.md`: a filing gate must not fire on a well-formed Issue, so the checklist names `check_plan_citations.py`, as REQ-004 states | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor` columns.
The `File` column here MUST be a subset of `Implementation Target Files`' rows — this table analyzes
change-impact risk for those same files; it is not a separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_plan_citations.py` | Modify | Low: 2791 B, no importers; read-only CLI used by one skill workflow step and by hand | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_plan_citations.py` | Modify | Low: fixtures for one checker | 1 | High (100% single author) | not applicable (rsynced) |
| `skills/issue-creator/workflow.md` | Modify | Medium: every Issue-filing cycle loads this workflow; 55 B headroom before its ceiling | 5 | High (96% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: two rows describing one tool | 139 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Low: one ceiling entry plus a comment line | 10 | High (100% single author) | not applicable (not rsynced) |

## Design
Path classification: Path B (recorded at Step 3, re-read at Step 8a's sizing re-check: the Plan has
5 `Implementation Target Files` rows, above the Path A bound of three;
`skills/issue-to-plan/SKILL.md` Routing). The Step 3 analysis performed: architecture analysis (the
tool imports only
`tools._tool_common`, `argparse`, `re`, `sys`, `pathlib`; `.importlinter` names no `tools/` contract
for it), dependency graphing (the consumer scan below), historical analysis (`Churn (30d)` filled by
`tools/fill_affected_areas.py`), and operational dependency inspection: none applies — the Plan
touches no port, service, MCP server, or persisted schema, so no `ss`/`fuser`/`pip-audit` step was run
and no `rules/persisted-schema-change.md` item applies.

Design decisions (`skills/python-design/SKILL.md` Step 4 entries, applied narrowly per
`workflow-edge.md` "Step 5: design decisions"):
- **D1 — extend the whitelist in place** (REQ-001). Extend the inline extension alternation in
  `CITE` (`tools/check_plan_citations.py:31-33`) to `py|json|toml|md|yaml|sql|sh|yml|txt`.
  Alternatives: (a) match any dot-bearing path segment — rejected, it would match URLs and host:port
  text (`http://192.168.11.228:8080` currently matches only its `//192.168.11.228` fragment under the
  sibling regex, and a bare `.` wildcard would turn such text into findings); (b) extract a shared
  extension list into a new `tools/_citation_grammar.py` used by both `check_plan_citations.py` and
  `check_procedure_line_citations.py` — rejected for this Plan: the two tools' regexes differ in
  shape (the sibling's grammar is
  `` ([A-Za-z0-9_./\-]+(?:\.(?:py|md|toml|yaml|txt))?):(\d+)(?:-(\d+))? ``, extension optional and paths
  unbackticked, `tools/check_procedure_line_citations.py:31-33`), so merging them is a larger change than
  REQ-001 and would move the blast radius onto the checker `tools/run_procedure_cycle_checks.py` runs as
  its `citations` check over procedure documents (`tools/run_procedure_cycle_checks.py:36-38`), while
  neither tool is a pre-commit hook.
  Compatibility impact: only documents the operator chooses to check; no hook or gate runs this tool.
- **D2 — report end-of-range instead of clamping** (REQ-002). The current code clamps the end line
  with `stop = min(int(end) if end else start, len(lines))`, so a citation that runs past EOF is
  printed as if it were valid; REQ-002 adds a finding in that branch and keeps the printed slice
  behavior for in-range citations. Alternative: clamp silently for Issues only — rejected, the finding
  is the point of running the tool at filing time. The start-past-EOF branch and its `OUT OF RANGE`
  wording stay as they are (`tools/check_plan_citations.py:51-85`), so AC-2's "current wording"
  clause holds.
- **D3 — place the checklist item in `workflow.md` Step 9c and raise the ceiling** (REQ-004).
  Measured headroom: `skills/issue-creator/workflow.md` 22752 B against a 22807 B ceiling (55 B), and
  the checklist line REQ-004 needs is longer than 55 B, so the file must either replace existing text
  or grow past its ceiling. Chosen: add the line and re-record the ceiling in
  `tools/check_skill_size_baseline.txt` with a justification comment, following the precedent recorded
  at `tools/check_skill_size_baseline.txt:21-26` (cliplc012: "The ceiling equals the accepted size").
  Alternatives: (a) state the rule in `skills/issue-creator/SKILL.md` (9703 B, 10777 B headroom) —
  rejected for placement: Step 9c is the checklist the filing cycle actually runs, and a rule stated
  only in `SKILL.md` would not be checked; (b) compress an existing checklist line to make room —
  rejected, `templates/issue.md` field-order and `skills/DESIGN.md` secrets items are each load-bearing.
  `tools/check_skill_size.py` is a CI `lint` step and a gate (`rules/tool-gates.md`: a covered
  instruction file edited runs it), so the ceiling change is validated, not assumed.
- **D4 — leave the two citation grammars separate** (REQ-001, `UNK-02`). `tools/check_plan_citations.py`
  prints and gates mechanical findings; `tools/check_procedure_line_citations.py` judges whether the
  cited range still contains the cited identifier. Merging them is out of scope; `UNK-02` records the
  open question of which one the filing checklist should name.

Predictable fallout check (`workflow-edge.md` Step 3), each recorded as a row, a reference row, or an
explicit non-effect:
- Module size: `tools/check_plan_citations.py` is 2791 B against the 32768 B gate; it stays far below
  it, so no split row. `not affected: size 2791 B, gate 32768 B`.
- Skill size: `skills/issue-creator/workflow.md` 22752 B / ceiling 22807 B / headroom 55 B, measured
  with `uv run python tools/check_skill_size.py --headroom skills/issue-creator/workflow.md`. The
  planned line exceeds the headroom, which is target row 5 (`tools/check_skill_size_baseline.txt`).
  `skills/issue-creator/SKILL.md` gains no text: `not affected`.
- Pinned counts: no test pins the length of the Step 9c checklist, the `CITE` extension list, or the
  baseline entry count — `tests/tools/test_check_skill_size.py` asserts against synthesized fixtures
  (`skills/a/workflow.md`), not the real baseline file (search of `tests/` for
  `check_skill_size_baseline` returned no match). `not affected`.
- Tool inventory: no `tools/*.py` is added or removed; the two existing rows are corrected, which is
  target row 4.
- Generated blocks: `uv run python tools/generate_reference_table.py --check` reports no citation of
  this tool in a generated block domain. `not affected`.

Consumer scan (`uv run python tools/scan_change_consumers.py --seed check_plan_citations`, testmon
state: used, `.testmondata` 0.1 days old): 2 `tests` candidates (the test module, target row 2), 3
`tools` candidates (`tools/TOOL_DESCRIPTIONS.md:158` and `:401`, target row 4; and the tool's own
docstring `Usage` line, corrected in row 1), 1 inventory candidate (the same docstring line). The scan
names no other caller: `skills/plan-to-implementation-procedure/workflow.md:190` invokes the tool as a
command and reads only its printed output and exit code, which REQ-001 and REQ-002 do not change for a
document whose citations are in range. Text-search only: an indirect user through a mock or a config
key is not detected.

Validation quality baseline (`rules/toolchain.md`, measured at `8adc2362d`):
- `uv run radon cc`: the tool's `main` is B (10), `build_parser` A (1); every test function A (1-4).
  The two added branches raise `main`'s score without reaching a C rating; no split is planned.
- `uv run vulture --min-confidence 80`: no unreachable code in the tool or its test module.
- `uv run bandit -r <tool> <test module> -c pyproject.toml`: no issues.
- `diff-cover`: the changed `tools/` file is not inside the `--cov=scripts` measurement
  (`rules/toolchain.md` section 7); the gate is reported for the diff, and the new code is covered by
  `T-1` and `T-2`.

## Implementation steps
Each step description cites the exact file path(s) it touches by referencing rows of
`Implementation Target Files` above.

1. **Phase 1: Failing tests for the two grammar gaps**
   - [ ] Add `T-1` cases to `tests/tools/test_check_plan_citations.py` (row 2): a `.sh` citation
     prints its line and exits 0; an out-of-range `.sh` citation exits 1; a non-whitelisted extension
     produces no finding (REQ-001). Run `uv run pytest tests/tools/test_check_plan_citations.py -q`
     and confirm the new cases fail.
   - [ ] Add the `T-2` end-of-range case to `tests/tools/test_check_plan_citations.py` (row 2),
     asserting the citation is named and the start-past-EOF case keeps its current `OUT OF RANGE`
     wording (REQ-002).
2. **Phase 2: Tool implementation**
   - [ ] Extend the `CITE` extension alternation in `tools/check_plan_citations.py` (row 1) per `D1`,
     and confirm `http://192.168.11.228:8080` stays unmatched (REQ-001).
   - [ ] Replace the silent clamp in `tools/check_plan_citations.py` (row 1) with the end-of-range
     finding per `D2` (REQ-002).
   - [ ] Update the module docstring's `Usage` line in `tools/check_plan_citations.py` (row 1) to name
     a Plan or Issue document and the accepted extensions (REQ-003).
   - [ ] Run `uv run pytest tests/tools/test_check_plan_citations.py -q`, then `uv run ruff format`
     and `uv run ruff check` on the two files, `uv run mypy` on `tools/check_plan_citations.py`, and
     `uv run bandit -r tools/check_plan_citations.py -c pyproject.toml`.
3. **Phase 3: Documentation and the filing checklist**
   - [ ] Update `tools/TOOL_DESCRIPTIONS.md` (row 4): the behavior row 158 and the scope row 401,
     naming both document kinds, the extension list, and both finding classes (REQ-003), then
     `uv run python tools/check_tool_descriptions_sync.py` (exit 0 expected).
   - [ ] Add the citation item to the Step 9c checklist of `skills/issue-creator/workflow.md` (row 3)
     per `D3`, wording it as the command rather than a step number (REQ-004).
   - [ ] Re-record `skills/issue-creator/workflow.md` in `tools/check_skill_size_baseline.txt` (row 5)
     with a justification comment in the form used at lines 21-26, then run
     `uv run python tools/check_skill_size.py` (exit 0 expected) and
     `uv run python tools/check_skill_size.py --headroom skills/issue-creator/workflow.md`.
   - [ ] Record the `UNK-02` measurement in this Plan: run
     `uv run python tools/check_procedure_line_citations.py` over `issues/*.md` and report the finding
     counts in the Verification Findings of the procedure for row 3.
4. **Phase 4: Smoke runs and full validation**
   - [ ] Run `uv run python tools/check_plan_citations.py` on
     `issues/done/20261211-104231_issuecite001_check-issue-citations.md` and on one archived Plan with
     citations: the Issue run must exit 1 naming three paths, all `MISSING FILE` (`T-6`), and the archived
     Plan run must exit 0 with output byte-for-byte identical to the pre-change run (REQ-001..REQ-003,
     row 1).
   - [ ] Run the mutation check `T-3`: revert the whitelist extension and confirm the `.sh` test fails;
     revert the end-of-range check and confirm its test fails; restore both.
   - [ ] Run the deployment/validation-script check for this Plan: `tools/` and `skills/` files are not
     rsynced by `deploy/deploy.sh` (it rsyncs `scripts/`, `registry/`, and `docs/`), so no `cp` line
     change is required; run `uv run python tools/run_validation_gates.py --full` as the final gate and
     confirm the `diff-cover` step of `rules/toolchain.md` section 7 passes on the diff.

### Release units
N/A: no release unit.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_plan_citations.py` | Unit (via its test module) | `uv run pytest tests/tools/test_check_plan_citations.py -q` | All tests pass; the new cases fail before Phase 2 and pass after it |
| `tools/check_plan_citations.py` | Static | `uv run ruff format --check`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r tools/check_plan_citations.py -c pyproject.toml` | Clean, no findings |
| `tools/check_plan_citations.py` | Smoke on live data | `uv run python tools/check_plan_citations.py issues/done/20261211-104231_issuecite001_check-issue-citations.md`; the same command on one archived Plan with citations | Issue run exits 1 naming `build_binaries.sh`, `manage_binaries.py` and `start_agent.sh`, all `MISSING FILE` (today it names only `manage_binaries.py`; no `OUT OF RANGE` or end-of-range finding appears, `UNK-01`); archived Plan run exits 0 with unchanged output |
| `tests/tools/test_check_plan_citations.py` | Mutation | Revert each Phase 2 change and re-run `uv run pytest tests/tools/test_check_plan_citations.py -q` | The matching test fails, then passes after restore |
| `tools/TOOL_DESCRIPTIONS.md` | Documentation consistency | `uv run python tools/check_tool_descriptions_sync.py` | Exit 0 |
| `skills/issue-creator/workflow.md` | Size gate | `uv run python tools/check_skill_size.py --headroom skills/issue-creator/workflow.md`; `uv run python tools/check_skill_size.py` | Headroom reported; checker exits 0 with the new ceiling recorded |
| `tools/check_skill_size_baseline.txt` | Size gate | `uv run python tools/check_skill_size.py` | Exit 0, no stale or exceeded entry |
| whole diff | Full suite and gates | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`; `uv run coverage xml`; `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`; `uv run python tools/run_validation_gates.py --full` | Suite green, coverage gate green, gates green |

## Risks
- **Risk**: the extended whitelist makes previously invisible citations checkable, so a document that
  was clean before can report findings the first time it is checked. Measured over `issues/done/`,
  `plans/done/`, `implementations/done/`: 4011 archived documents contain a line citation, 324 of them
  (194 `.sh`, 98 `.yml`, 32 `.txt`) are invisible to the tool today, and 18 of the 1595 documents that
  report no finding today start reporting. Likelihood: high for archived documents, low for active ones
  (of the 40 active documents with a line citation, 8 citations become visible and no document starts
  reporting). **Mitigation**: the tool is not a
  pre-commit hook or a validation gate, so nothing fails automatically; the Plan rewrites no document,
  and the smoke step compares only one archived Plan's in-range output. Archived runs are already
  dominated by 7228 `MISSING FILE` findings from paths moved out of the repository root before the current
  layout, which is why the `Out-of-Scope` excludes re-baselining archived documents. If an active document
  starts failing, its citation is corrected in that document's own re-validation cycle, not in this Plan.
- **Risk**: `skills/issue-creator/workflow.md` grows past its 22807 B ceiling and `check_skill_size.py`
  is a CI `lint` step, so an undocumented growth would break CI. Likelihood: high (55 B headroom, the
  line is longer). **Mitigation**: `D3` records the new ceiling in the same commit as the line, with a
  justification comment following the precedent at `tools/check_skill_size_baseline.txt:21-26`, and
  Phase 3 runs `check_skill_size.py` before committing.
- **Risk**: the new end-of-range finding could make a currently passing invocation of
  `check_plan_citations.py` exit 1 at `plan-to-implementation-procedure` Step 3a. Likelihood: low: the 5
  active Plans other than this one hold no line citation, and of the 43 active procedures written before
  this cycle, 32 hold 65 citations and already report 2 `OUT OF RANGE` findings today under today's grammar.
  **Mitigation**: the change is exactly the behavior
  the Plan's own claims rely on; Phase 4 runs the tool on an archived Plan and compares output, so a
  regression in Plan handling is caught before commit, and any newly reported end-of-range citation in
  a downstream Plan is corrected by that Plan's evidence re-validation rather than suppressed.
- **Risk**: REQ-004's checklist line names a tool that catches only mechanical drift, while
  `check_procedure_line_citations.py` catches the semantic class that motivated the Issue. Likelihood:
  medium. **Mitigation**: `UNK-02` is resolved by a measured comparison over the active Issues: the
  semantic tool reports a finding on a well-formed Issue, so it is unsuitable as a filing gate and the
  checklist names `check_plan_citations.py`. If the owner later wants the semantic class gated at filing
  time, a follow-up Plan amends the checklist line and the tool's pairing rule together, rather than this
  Plan growing the skill twice.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see `templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: failing tests for the extension and end-of-range gaps (rows 2) | Completed | — | 20261212-185234 |  |
| 2 | Phase 2: tool implementation and static gates (row 1) | Completed | — | 20261212-185234 |  |
| 3 | Phase 3: tool inventory, Phase 9c checklist item, size baseline (rows 3, 4, 5) | Completed | — | 20261212-185234 |  |
| 4 | Phase 4: smoke runs, mutation check, full validation gates | Completed | — | 20261212-185238 | Smoke runs, mutation check against the pre-change tool copy, validation gates, and the full suite were run in the code-implementation batch |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-213915_01_tools_check_plan_citations.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-213915_02_tests_tools_test_check_plan_citations.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-213915_03_skills_issue-creator_workflow.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-213915_04_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-213915_05_tools_check_skill_size_baseline.txt.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261211-104231_issuecite001_check-issue-citations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-212410
- **Evidence revision**: 8adc2362d71ca34df52f4b9fb8eefed8d8815ffe
- **Evidence revision note**: re-verified during the `plan-to-implementation-procedure` Step 3a pass of
  2026-12-11 (`20261211-213915`). The census figures in `Assumptions` and Design `D1`, the bare-name claim
  in `Out-of-Scope` and `Assumptions`, the `UNK-01` and `UNK-02` entries, and the `T-6` smoke expectations
  were measured against `cf5cffb6c`; `tools/check_evidence_freshness.py check` then reports
  `unchanged: 10; changed: 0` against the recorded revision.
- **Related target files**: `tools/check_plan_citations.py`, `tests/tools/test_check_plan_citations.py`,
  `skills/issue-creator/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`, `tools/check_skill_size_baseline.txt`
  — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes and Constraints; Design `D1`; `tools/check_plan_citations.py:31-33` | `tools/check_plan_citations.py` | Phase 2 | AC-1 | T-1, T-3, T-6 | Confirmed by repository evidence |
| REQ-001 | Issue Testing Expectations | `tests/tools/test_check_plan_citations.py` | Phase 1 | AC-1 | T-1, T-3 | Explicit in issue |
| REQ-002 | Issue Unresolved Questions ("check the end line"), resolved per Design `D2` | `tools/check_plan_citations.py` | Phase 2 | AC-2 | T-2, T-3, T-6 | Confirmed by repository evidence |
| REQ-002 | Issue Testing Expectations | `tests/tools/test_check_plan_citations.py` | Phase 1 | AC-2 | T-2, T-3 | Explicit in issue |
| REQ-003 | Issue AI Implementation Instruction ("Report commands and exit codes"); the module docstring `Usage` line at `tools/check_plan_citations.py:13` | `tools/check_plan_citations.py` | Phase 2 | AC-3 | T-4, T-6 | Confirmed by repository evidence |
| REQ-003 | Issue AI Implementation Instruction ("Report commands and exit codes"); `tools/TOOL_DESCRIPTIONS.md:158`, `:401` | `tools/TOOL_DESCRIPTIONS.md` | Phase 3 | AC-3 | T-4 | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes ("Add one line to the Phase 9 checklist, keeping the skill within its size ceiling") and Acceptance Criteria | `skills/issue-creator/workflow.md` | Phase 3 | AC-4 | T-5 | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria ("`check_skill_size.py` passes"); `tools/check_skill_size_baseline.txt:13`, `:21-26` | `tools/check_skill_size_baseline.txt` | Phase 3 | AC-4 | T-5 | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-213915 -->
