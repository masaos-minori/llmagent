## Goal
- Record the maintainer decision on whether ADR-002 INV-04 needs a behavioral consumption test, and file exactly one follow-on issue carrying the payload-only assertion and its mutation-proof acceptance criteria.

## Priority
Medium

## Scope
- **In-Scope**:
  - The recorded decision (behavioral test needed) and its reasoning, recorded in this Plan's Background as the approval-trail entry closing UNK-03 of the closed adrr007 Plan.
  - Exactly one follow-on issue document with the payload-only test and mutation-proof criteria (its own implementation happens in that issue's later cycle).
- **Out-of-Scope**:
  - Implementing the behavioral test itself (the follow-on issue's own cycle).
  - The INV-04 gate-value decision (the gate-promotion issue, GitHub #18, resolved earlier this cycle as Blocking / Partial) and the governance ledger decision (GitHub #20).
  - Any change to `scripts/` or `tests/`.
- **Dependencies**: The gate decision (GitHub #18, resolved 2026-11-29 as Blocking / Partial) preceded this decision as its source issue anticipated; the follow-on issue records a downstream ordering dependency on that Plan in its own Dependencies section.
  - **Depends on**: N/A: none

## Background
- The source issue is the UNK-03 follow-on of `plans/done/20261128-200358_adrr007_adr002-inv04-coverage.md`. It asked whether the landed REQ-001/REQ-002 boundary tests fully prove the Agent half of ADR-002 INV-04, or whether a behavioral test showing the Agent decision path never consumes an MCP-server-owned value is also required.
- **Decision (recorded 2026-11-29 by the maintainer in this Plan cycle; approval trail per `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)**: behavioral test needed. The follow-on path of the issue's Implementation Intent was chosen: the follow-on issue `issues/20261129-180723_adrr016_adr002-inv04-payload-test.md` was created in this cycle (created this session; `tools/check_workitem_structure.py` reports no findings).
- Evidence verified against current source (2026-11-29):
  - `scripts/agent/config_builders.py:238-250` (`agent_config_payload` docstring: only the declared `_MCP_SERVER_KEYS` are configuration input; `McpServerConfig.key` and `McpServerConfig.fields` are not rendered) and `:264-266` (per-server payload built strictly from `_MCP_SERVER_KEYS` via `getattr`).
  - `scripts/shared/mcp_config.py:59-75` (`_MCP_SERVER_KEYS`, 16 connection-owned names) and `:100` (`McpServerConfig` carries more than the declared keys).
  - `tests/agent/test_config_builders.py` has section-builder tests (defaults, overrides, unknown-key rejection) but no payload-only assertion (grep-verified).
  - `tests/agent/test_security_audit_config_isolation.py` proves the config-file key set and startup aborts but never calls the payload-construction path.
- Consistency: the gate decision chose Blocking / Partial with `Expected evidence: coverage proving the remaining Agent-side MCP transports carry no server-owned settings`; this decision supplies exactly that coverage, so the two recorded decisions do not contradict.

## Problem
- Until now no test exercised the payload-construction consumption path: a server-owned value reaching the validated config through a permissive field would flow into the Agent payload while every current test still passed. The decision gap (UNK-03) left the evidential basis of the gate decision open.

## Reason for Change
- The gate-promotion Plan froze the INV-04 row as Partial with a named Expected evidence; recording this decision and filing the follow-on closes the UNK-03 unknown and schedules the evidence the Partial row names.

## Implementation Intent
- Decision-only cycle: record the judgment with its evidence, create one follow-on issue document carrying the test design (payload-only exact-set assertion) and the mutation proof as acceptance criteria, and archive the source issue. No code, no ADR text, no test is written in this Plan.

## Requirements
- `REQ-001`: File exactly one follow-on issue document at the frozen target path whose acceptance criteria include a test that fails when a server-owned value is injected into the payload-construction path and passes unchanged on current source (source issue Acceptance Criteria bullet 2).

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 Implementation Target Files Validation
passed 2026-11-29: `tools/audit_plan_target_paths.py` 0 findings, all rows `Verified`,
`tools/check_plan_target_overlaps.py` exit 0 — see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `issues/20261129-180723_adrr016_adr002-inv04-payload-test.md` | Create (follow-on issue document, created this session via `tools/generate_issue_batch.py`) | The recorded decision chose the follow-on path; the source issue allows at most one follow-on issue file | REQ-001 / AC-001 | File exists; `tools/check_workitem_structure.py` no findings at creation | `tools/check_workitem_structure.py` (document gate, not a pytest target) | Verified |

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
| `scripts/agent/config_builders.py` | Payload-construction evidence for the decision record (`:238-250`, `:264-266`) | Background decision evidence |
| `scripts/shared/mcp_config.py` | `_MCP_SERVER_KEYS` (`:59-75`) and `McpServerConfig` (`:100`) facts quoted in the follow-on issue | Background decision evidence |
| `tests/agent/test_config_builders.py` | Confirms no existing payload-only assertion (the gap the follow-on issue fills) | REQ-001 (follow-on scope) |
| `tests/agent/test_security_audit_config_isolation.py` | The landed boundary tests whose sufficiency was the question | Background decision evidence |
| `plans/done/20261128-200358_adrr007_adr002-inv04-coverage.md` | The UNK-03 entry this Plan closes (its done document is not edited; the record lives here) | Background decision evidence |

## Acceptance Criteria
- `AC-001` (REQ-001): the follow-on issue exists at the frozen path, `uv run python tools/check_workitem_structure.py` reports no findings for it, and its Acceptance Criteria carry both the payload-only passing test and the mutation-fails-it proof.
- `AC-002`: this Plan's Background records the decision (behavioral test needed) with its verified evidence and the consistency note against the gate decision's Expected evidence.
- `AC-003`: the source issue is closed to `issues/done/` by `tools/manage_workitem_stage.py close-issue`.

## Tests
- No pytest target: the source issue states testing is not required for the decision itself, and no code changes in this Plan. The follow-on issue carries its own testing expectations (unit test plus mutation proof) for its later cycle.
- Document gates only: `uv run python tools/check_workitem_structure.py` on the created issue file and this Plan; `uv run python tools/run_validation_gates.py` fast mode before commit.

## Documentation Impact
- N/A: no `docs/*.md` is updated. The follow-on issue is a work item under `issues/`, not documentation; the INV-04 row text is owned by the gate-promotion Plan, not this one.

## Assumptions
- The decision record in this Plan plus the follow-on issue file satisfies the source issue's "recorded decision with its reasoning" acceptance criterion; the closed adrr007 Plan's `plans/done/` entry is not edited (done documents are immutable).
- The follow-on issue's test-owned literal key set will need intentional widening if a future legitimate connection key is added; that is the intended review trigger, recorded in the follow-on issue's Constraints.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | None: the sufficiency question was the gate and was answered by the maintainer 2026-11-29 | N/A | N/A | False |

## Affected areas
`skills/DESIGN.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `issues/20261129-180723_adrr016_adr002-inv04-payload-test.md` | create | none (work-item document; consumed only by its own later issue-to-plan cycle) | N/A (new file) | 1 (assumed) | not applicable (rsynced) |

## Design
- **Classification: Path A.** One document artifact, no code, no cross-file consistency mechanism; the source decision issue prescribed the exact deliverable ("ends at a recorded decision plus, at most, one follow-on issue file").
- **Decision rationale (recorded)**: the landed static tests prove the configuration key set and the startup fail-closed gates, but neither touches `build_agent_config` / `agent_config_payload`, the path that renders server payloads. The maintainer chose the behavioral-test path so the Partial row's Expected evidence gets a concrete deliverable.
- **Predictable fallout check** (workflow-edge Step 3, 2026-11-29): the Plan adds one file under `issues/` only — not a `scripts/`/`tools/` code gain (module-size row: not affected), not a covered instruction file (skill-size row: not affected), no list or inventory change and no tool added (pinned-count rows: not affected — nothing in `tests/` pins issue-file inventory).
- **Follow-on issue design**: the test asserts the per-server payload section equals a test-owned literal key set (deliberately NOT `_MCP_SERVER_KEYS` itself, so the mutation that widens the source key set fails the test); mutation proof is a temporary `scripts/agent/config_builders.py` edit reverted before commit, with commands and outputs recorded in the procedure report.
- **Id allocation**: `adrr016` is the next free work-item id after `adrr008`-`adrr015` (verified against `issues/`, `issues/done/`, `plans/`, `plans/done/` listings); the follow-on was created with `tools/generate_issue_batch.py` (slug limit enforced, structure checker clean).

## Implementation steps
1. **Phase 1: Record the decision** (Background section of this Plan; no target file)
   - [x] Record the maintainer decision (behavioral test needed) with verified source evidence and the consistency note against the gate decision's Expected evidence. (Completed in this cycle.)
2. **Phase 2: File the follow-on issue** (REQ-001; `issues/20261129-180723_adrr016_adr002-inv04-payload-test.md`)
   - [x] Create the follow-on issue via `tools/generate_issue_batch.py` from a spec carrying the payload-only assertion and mutation-proof acceptance criteria; checker printed "No findings" at creation. (Created this session.)
3. **Phase 3: Validate and archive**
   - [x] Run the Validation plan below; close the source issue with `tools/manage_workitem_stage.py close-issue` and archive this Plan with `tools/manage_workitem_stage.py close-plan`. Deploy/scripts check: N/A (no deployed file changes; work-item documents are rsynced content). (Completed in this cycle.)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `issues/20261129-180723_adrr016_adr002-inv04-payload-test.md` | Document gate | `uv run python tools/check_workitem_structure.py --file issues/20261129-180723_adrr016_adr002-inv04-payload-test.md` | no findings (AC-001) |
| this Plan | Freeze audit + overlap scan | `uv run python tools/audit_plan_target_paths.py plans/20261129-180726_adrr014_adr002-inv04-behavioral-test.md`; `uv run python tools/check_plan_target_overlaps.py` | 0 findings; no new overlap (target file is unique to this Plan) |
| Repository diff | Fast gate suite before commit | `uv run python tools/run_validation_gates.py` | all gates Pass |

## Risks
- **Risk**: the follow-on test's test-owned key-set literal goes stale when a legitimate new connection key is added to `_MCP_SERVER_KEYS` → **Mitigation**: intended review trigger — the stale literal forces an explicit, reviewed update of the test; recorded in the follow-on issue's Constraints and Assumptions.
- **Risk**: the decision lives only in this Plan and the follow-on issue, not in the closed adrr007 Plan's UNK-03 row → **Mitigation**: `plans/done/` documents are immutable; traceability runs forward — the follow-on issue's Background and Traceability name both the UNK-03 source and this Plan.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: record the decision | Completed | 2026-11-29 | 2026-11-29 | Background section |
| 2 | Phase 2: file the follow-on issue (REQ-001) | Completed | 2026-11-29 | 2026-11-29 | `issues/20261129-180723_adrr016_adr002-inv04-payload-test.md` created this session; checker clean |
| 3 | Phase 3: validate and archive | Completed | 2026-11-29 | 2026-11-29 | source issue and this Plan archived to done/ |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| adrr016 | 2 | Issue | Open | Repository owner | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261129-170032_adrr014_adr002-inv04-behavioral-test.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261128-200358_adrr007_adr002-inv04-coverage.md (this issue is its UNK-03 follow-on)
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-180726
- **Evidence revision**: 9d79f9c44a3324109458c34f9b7f838817a8309c
- **Related target files**: `issues/20261129-180723_adrr016_adr002-inv04-payload-test.md` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent + Acceptance Criteria bullet 2 | `issues/20261129-180723_adrr016_adr002-inv04-payload-test.md` | Phase 2 | AC-001 | `tools/check_workitem_structure.py` | Done (created this session) |
