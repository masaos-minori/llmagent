## Goal
- Correct the Agent-side audit consumer list in the MCP audit document by removing the deleted memory
  command, and re-state the consumer claim against the consumers that exist in current source, so the
  statement is verifiable without a hand-maintained file list. Documentation-only; no audit contract change.

## Priority
Medium

## Scope
- **In-Scope**: the Agent-side clause of the "Consumer inventory outcome" paragraph in row 1; the
  re-verification of each remaining named consumer and of the "every writer reaches the store through the
  client" claim against current source; the decision to state the rule with a pointer to the single append
  entry point instead of a hand-maintained list; the docs gates for the changed file; the report-only
  findings listed under Documentation Impact.
- **Out-of-Scope**: the audit contract, the outcome vocabulary, and the write policy stated in the document;
  audit emission code and the consumer set itself; the other checker warning, which is issue id `adrfu002`;
  every other document under `docs/`; the audit intent-before-dispatch work of plan id `auditsql004`.
- **Dependencies**: `N/A: none` for ordering. The overlap with plan id `auditsql004`, which lists the same
  document as a Modify target, is judged compatible and is recorded in `Assumptions`; no `Depends on` bullet
  is added, so neither work item blocks the other.

## Background
Source: the ADR consistency review of 2026-12-06 (handoff note, no separate file). Evidence labels follow
`skills/DESIGN.md`. Verified against current source at HEAD `dd1f2260f` (Steps 2 and 3):

- `Confirmed by repository evidence`: `scripts/agent/commands/cmd_memory.py` does not exist.
  `uv run python tools/check_docs_consistency.py --domain mcp` reports the reference as a warning. The other
  five named consumers exist: `scripts/agent/tool_audit.py`, `scripts/agent/audit_event_emitter.py`,
  `scripts/agent/tool_approval.py`, `scripts/agent/tool_result_audit.py`,
  `scripts/agent/commands/session_title.py`. Every other `scripts/` path in the document resolves, so the
  warning for this file is the single stale reference in it.
- `Confirmed by repository evidence`: the paragraph's claim holds in current source. `append_event()` in
  `scripts/agent/tool_audit.py` (line 212) is the only place in `scripts/agent/` that calls
  `client.append(event)` (line 233); every other Agent-side writer imports `append_event` from it —
  `audit_event_emitter.py` line 20, `tool_approval.py` line 28, `tool_result_audit.py` line 29 (17 at the evidence revision; it imports `append_event` there and calls it at
  line 63),
  `scripts/agent/commands/session_title.py` line 15, `scripts/agent/repository_gateway.py` line 29,
  `scripts/agent/workflow_engine_adapter.py` line 24, `scripts/agent/tool_run_recorder.py` line 23.
  `count_and_report()` (`scripts/agent/tool_audit.py` line 92) is the shared counter. The named list is
  therefore not exhaustive: three Agent-side writers that reach the store through the same entry point are
  not named, which is the reason the issue's fourth required change asks for a rule rather than a list.
- `Confirmed by repository evidence`: `cmd_memory` appears nowhere else under `docs/` — the only match is the
  paragraph itself. The module-name form the issue asked to check was searched as well: `grep` over `docs/`
  for `cmd_memory`, `memory command`, `memory consumer`, `memory module` returns only
  `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md`, which states correctly that
  the legacy memory commands are not registered. The path-existence check run over every docs domain
  (`mcp`, `agent`, `rag`, `deployment`, `overview`, `eventbus`, `shared`, `db`) reports only the two warnings
  belonging to this issue and issue id `adrfu002`, so no other document lists a consumer with a removed
  member.
- `Corrected against repository evidence`: the issue states that the audit emission migration wrote the list
  earlier and that the 2026-12-06 client-routing change left the entry in place. The paragraph, including the
  consumer list, was introduced by the auditsql003 execution commit `80e35a511` (2026-12-06), which is also
  the last change to the document, so there was no earlier list to carry over. The reference was already stale
  when it was written: the legacy memory surface was removed by commit `34e285b12` (2026-12-05), a day
  before. The plan row that produced the sentence, `plans/done/20261203-092459_auditsql003_audit-emission-migration.md`
  row 194, named `scripts/agent/commands/cmd_memory.py` as a Modify target when it still existed, and the
  archived plan is not checked for stale references. The fix is the same either way; this correction changes
  only the cause recorded in `Assumptions`.
- `Operationally observed` (baseline at HEAD): `check_docs_quality.py` clean, `check_docs_structure.py` all
  checks passed, `check_docs_content_policy.py` clean, `check_needs_confirmation_inventory.py` clean.

## Problem
The document states that a removed command is an active audit consumer, and that sentence is the evidence for
the claim that every writer in the consumer inventory reaches the store through the client, so an incorrect
member weakens a claim the reader relies on. The hand-maintained list is also incomplete, which is how the
stale member arose.

## Reason for Change
It is a non-critical documentation and code mismatch that misleads a reader about which commands emit audit
events and does not cause a wrong operation; the checker warning stays open until it is fixed. Medium.

## Implementation Intent
Rewrite only the Agent-side clause of the "Consumer inventory outcome" paragraph: state the rule — every
Agent-side writer appends through `append_event()` in `scripts/agent/tool_audit.py`, which is the single
append entry point the Agent layer uses — instead of enumerating consumer files, so the claim stays
verifiable without a hand-maintained list. Keep the paragraph's other sentences, the audit contract, the
outcome vocabulary, and the write policy unchanged. English.

## Requirements
- `REQ-001`: The document no longer names `scripts/agent/commands/cmd_memory.py`, and every `scripts/` path
  it names exists.
- `REQ-002`: The consumer statement matches current source: the rule is stated through the single append
  entry point, and no member is asserted that does not exist.
- `REQ-003`: The audit contract, the outcome vocabulary, and the write policy in the document are unchanged;
  only the Agent-side clause of the consumer paragraph is edited, and the document stays in English.
- `REQ-004`: The `--domain mcp` warning for this file is gone, the docs checkers pass for the changed file,
  and the report-only findings of `REQ-005` are recorded in the completion report.
- `REQ-005`: The findings that cannot be fixed by editing this paragraph are reported, not edited: the stale
  target-file row in the archived auditsql003 plan, and the corrected cause of the stale reference.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8's Implementation Target Files Validation
passed for the single row: path exists, requires modification, cites a checkable location, and
links to `REQ-001`–`REQ-005` and `AC-1`–`AC-5` — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify (the Agent-side clause of the "Consumer inventory outcome" paragraph only) | The clause names `scripts/agent/commands/cmd_memory.py`, which does not exist, and asserts a file list that is not exhaustive; the clause must state the rule and the single append entry point instead | REQ-001, REQ-002, REQ-003, REQ-004, REQ-005; AC-1–AC-5 | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` line 33 (the paragraph), checked in Steps 2 and 3; `scripts/agent/tool_audit.py` line 212 (`append_event()`) and line 233 (the only `client.append` in `scripts/agent/`) | `N/A: no test asserts the content of this document; the docs gates are the validation item` | Verified |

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
| `scripts/agent/tool_audit.py` | `append_event()` (line 212) is the single Agent-side append entry point and the pointer the reworded clause uses; `count_and_report()` (line 92) is the shared counter the same sentence states | REQ-002; checked in Step 3 |
| `scripts/agent/audit_event_emitter.py` | Named consumer; imports `append_event` at line 20 — existence confirmed in Step 2 | REQ-001, REQ-002 |
| `scripts/agent/tool_approval.py` | Named consumer; imports `audit_approval` from `agent.tool_audit` at line 28 | REQ-001, REQ-002 |
| `scripts/agent/tool_result_audit.py` | Named consumer; imports `append_event` and `audit_tool_exec` at lines 29-32 (line 17 at the evidence revision) and calls `append_event()` at line 63, which states that it appends through the client | REQ-001, REQ-002 |
| `scripts/agent/commands/session_title.py` | Named consumer; imports `append_event` at line 15 | REQ-001, REQ-002 |
| `tools/check_docs_consistency.py` | Produces the warning this Plan closes and defines the path-existence grammar that decides whether a named path resolves | REQ-004; AC-4 |
| `skills/DESIGN.md` | "Avoid implementation-reference duplication" (line 120) and the Docs content policy are the basis for stating the rule instead of the file list | REQ-002, REQ-003 |
| `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` | Open Frozen Plan that also modifies the target file; its edits to the same document must be preserved, so the file must be re-read before editing | REQ-003; `Assumptions` overlap record |
| `plans/done/20261203-092459_auditsql003_audit-emission-migration.md` | The archived plan whose row 194 named the deleted file as a Modify target; read to confirm the cause of the stale reference and to report it without editing | REQ-005; AC-5 |

## Acceptance Criteria
- `AC-1`: The document names no path that does not exist, and `scripts/agent/commands/cmd_memory.py` is not
  named (`REQ-001`).
- `AC-2`: The consumer clause states the rule through the single append entry point and agrees with the
  consumers found in current source (`REQ-002`).
- `AC-3`: The audit contract, the outcome vocabulary, and the write policy in the document are unchanged, and
  the edit is limited to the Agent-side clause of the consumer paragraph (`REQ-003`).
- `AC-4`: `uv run python tools/check_docs_consistency.py --domain mcp` reports no warning for this file, and
  the docs checkers pass for it (`REQ-004`).
- `AC-5`: The report-only findings are stated in the completion report and nothing outside the paragraph is
  edited (`REQ-005`).

## Tests
Documentation-only; no test asserts the content of the changed document.
- Gate run for `REQ-004` on row 1: `uv run python tools/check_docs_consistency.py --domain mcp`,
  `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`,
  `uv run python tools/check_docs_quality.py`,
  `uv run python tools/check_docs_content_policy.py`.
- `uv run python tools/run_validation_gates.py` after the change (`git add -N` the changed file first).
- Report the exact commands run and the exact results, including the warning that remains for
  `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md`, which is issue id `adrfu002`.

## Documentation Impact
Yes, limited to the Agent-side clause of the consumer paragraph in
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`. No other document changes. Report-only findings:
- The archived plan row that named `scripts/agent/commands/cmd_memory.py` as a Modify target is now stale
  (`plans/done/20261203-092459_auditsql003_audit-emission-migration.md` row 194); archived plans are not
  checked for stale references, so it stays as written and is reported.
- The cause recorded in the issue is corrected: the stale reference was introduced by the auditsql003
  execution commit `80e35a511` (2026-12-06), after the file was already removed by `34e285b12` (2026-12-05).
- No `Needs confirmation` marker is added: the consumer status of every named module was confirmed, so the
  governance registration rule does not apply.

## Assumptions
- The overlap with plan id `auditsql004` is judged **compatible**: it changes the audit record shape, the
  outcome vocabulary, and the no-auto-retry rule, while this Plan changes the consumer clause, and the two
  designs do not contradict each other on the file. Whichever change lands second re-reads the document and
  keeps the other's edits. This is the Step 8b judgment for the overlap the post-freeze report lists
  (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, targeted by 2 Frozen Plans).
- The reworded clause states the rule and points to `append_event()` in `scripts/agent/tool_audit.py`; it does
  not enumerate consumer files, because there is no registered canonical source for the consumer inventory
  (`config/documentation_canonical_sources.toml` has no audit entry), so the code entry point is the canonical
  source.
- The first sentence of the paragraph ("Every writer in the consumer inventory reaches the store through the
  client") and the MCP-side sentences stay as written; only the Agent-side clause changes.

## Unknowns
Resolved in this cycle (2026-12-06): no other document under `docs/` lists the Agent-side audit consumers
with a removed member in a form the `cmd_memory` search would not catch. Method and result: `grep` over
`docs/` for `cmd_memory` (path form) and for `memory command`, `memory consumer`, `memory module`
(module-name form) returns only the paragraph itself and `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md`,
which correctly states that the legacy memory commands are not registered; and the path-existence check run
over all eight docs domains reports only the two warnings belonging to this issue and issue id `adrfu002`. No
open unknown remains.

## Affected areas
`rules/tool-gates.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Medium (Path A scope, one paragraph clause, but the file is also a Modify target of an open Frozen Plan, so the second edit must preserve the first; no test asserts the document's content) | N/A (Path A) | N/A (Path A) | not applicable (`docs/` is rsynced as a tree by `deploy/deploy.sh`) |

## Design
- Replace the enumerated Agent-side consumer list with the rule and its pointer: the Agent layer appends
  through `append_event()` in `scripts/agent/tool_audit.py`, and every Agent-side writer that imports it
  reaches the store through the client. A rule plus a code pointer cannot go stale when a module is removed,
  which is the failure mode this issue documents; a corrected file list would keep that failure mode.
- No test is added: the claim is a documentation statement about the import path, and the existing
  import-layer contract test `tests/audit_store/test_package_contract.py` already pins the direction that the
  sentence relies on. The docs consistency path check is the machine check for `AC-1`.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.
Declare a release unit (see `### Release units` below) when a phase breaks existing callers or
tests until another phase lands (for example a `NOT NULL` column added before its write path):
one line per unit, `**Unit**: {name} | **Phases**: {N, N} | **Reason**: {why the members cannot be
validated alone}`. Phases that land together in one commit cannot be validated alone: declare them
as a unit; `N/A` is only for a Plan whose every phase passes validation alone.

1. **Phase 1: Consumer clause rewrite**
   - [ ] Re-read `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` before editing, because plan id
     `auditsql004` also modifies it, and keep any edit of that plan that has already landed (REQ-003; row 1).
   - [ ] Rewrite the Agent-side clause of the "Consumer inventory outcome" paragraph in
     `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`: drop `scripts/agent/commands/cmd_memory.py`, state
     the rule through `append_event()` in `scripts/agent/tool_audit.py`, and keep the shared-counter statement
     (REQ-001, REQ-002, REQ-003; row 1).

2. **Phase 2: Verification and report**
   - [ ] Run the docs gates for `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` and confirm the
     `--domain mcp` warning for this file is gone; report the exact commands and results, including the
     warning that remains for `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` (REQ-004; row 1).
   - [ ] Report the `REQ-005` findings without editing them: the stale archived plan row and the corrected
     cause (REQ-005; row 1).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `docs/` sync: the change must be committed and pushed
     first, and deploying is the user's decision (approval gate). `deploy/deploy.sh` rsyncs `docs/` as a tree,
     so no `cp` line change is needed (REQ-004; row 1).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Docs consistency gate | `uv run python tools/check_docs_consistency.py --domain mcp` | Baseline at HEAD `dd1f2260f`: 2 warnings, one for this file. After the change the warning for this file is gone and the warning for `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` remains (issue id `adrfu002`) |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Docs structure gate | `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Passes; baseline `All checks passed` at HEAD `dd1f2260f` |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Docs quality and content policy gates | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_content_policy.py` | Passes; baseline clean at HEAD `dd1f2260f`. The reworded clause must not introduce implementation-detail content that the content-policy checker flags |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Needs-confirmation inventory | `uv run python tools/check_needs_confirmation_inventory.py` | Passes; no marker is added or removed |
| Changed files | Gate mapping | `git add -N` the changed file, then `uv run python tools/run_validation_gates.py` | Reports the docs gates for the changed file; no other `docs/` file changes |
| Static analysis | Not applicable | `uv run radon cc`, `uv run vulture`, `uv run bandit` | N/A: no Python file changes, so the quality baseline recorded by plan id `adrfu001` is unchanged by this Plan |
| Diff coverage | Coverage gate | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, then `uv run coverage xml` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | N/A for the changed line: a Markdown clause adds no executable line, so diff-cover reports no coverage information for this diff; the gate is reported as executed rather than as a coverage gain |

## Risks
- **Risk**: the reworded clause asserts that every Agent-side writer appends through `append_event()`, and a
  later module could append through the client directly, which no test pins. → **Mitigation**: the claim is
  checked against current source in Step 3 (`client.append` appears only at `scripts/agent/tool_audit.py`
  line 233), and the import-layer contract test `tests/audit_store/test_package_contract.py` keeps `agent`
  from importing a lower layer; the reviewer re-runs the grep at implementation time.
- **Risk**: the same file is a Modify target of an open Frozen Plan, so a rewrite made in the same window can
  overwrite that plan's edits. → **Mitigation**: Phase 1 re-reads the file before editing and keeps the other
  plan's edits; `uv run python tools/finalize_plan.py {plan_path} --stage post-freeze` reports the overlap,
  and the judgment is recorded in `Assumptions` as compatible.
- **Risk**: replacing the file list removes the names a reader may have used as an inventory. →
  **Mitigation**: the rule plus the pointer to the single append entry point is the verifiable inventory; the
  issue's own fourth required change asks for that form.
- **Risk**: the content-policy checker can flag a rewrite that names implementation detail. →
  **Mitigation**: run `uv run python tools/check_docs_content_policy.py` after the change; the baseline is
  clean, so a finding means the wording must point to the source instead of restating it.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Consumer clause rewrite | Completed | — | 20261207-090544 | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` |
| 2 | Phase 2: Verification and report | Completed | — | 20261207-090544 | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`; deploy is the user's decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker; the issue's claims were verified against current source, and its Background cause statement was corrected | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261206-201141_01_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261206-115701_adrfu003_mcp-audit-stale-reference.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261206-192143
- **Evidence revision**: dd1f2260f3c941002c9d69457858dc369647d08d
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary, Required Changes, Acceptance Criteria; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` line 33 names `scripts/agent/commands/cmd_memory.py`, which does not exist, and the `--domain mcp` run reports it as a warning (checked in Steps 2 and 3) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 1 | AC-1 | `uv run python tools/check_docs_consistency.py --domain mcp` (Validation plan, docs consistency row) | Confirmed by repository evidence |
| REQ-002 | Implementation Intent and Required Changes; the consumers found in code — `append_event()` at `scripts/agent/tool_audit.py` line 212 and the only `client.append` at line 233, and the seven Agent modules that import it (checked in Step 3) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 1 | AC-2 | `tests/audit_store/test_package_contract.py` (import-layer direction the clause relies on); `Design` section grep re-run at implementation time | Confirmed by repository evidence |
| REQ-003 | Constraints and AI Implementation Instruction; the paragraph's other sentences, the audit contract, the outcome vocabulary, and the write policy are read at line 33 and the surrounding section | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 1 | AC-3 | `uv run python tools/check_docs_quality.py` (Validation plan, docs quality row) | Confirmed by repository evidence |
| REQ-004 | Testing Expectations; baseline gates measured at HEAD `dd1f2260f`: `check_docs_quality.py` clean, `check_docs_structure.py` passed, `check_docs_content_policy.py` clean, `check_needs_confirmation_inventory.py` clean, `check_docs_consistency.py --domain mcp` 2 warnings | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 2 | AC-4 | `uv run python tools/run_validation_gates.py` after `git add -N` (Validation plan, gate mapping row) | Confirmed by repository evidence |
| REQ-005 | Documentation Impact; `plans/done/20261203-092459_auditsql003_audit-emission-migration.md` row 194 named the deleted file, and `git log -S` shows the paragraph was introduced by `80e35a511` after `34e285b12` removed the file (checked in Step 3) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 2 | AC-5 | report in the completion report; no tool gate applies to an archived plan (archived documents are not checked for stale references) | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261206-201141 -->
