# Plan: Investigate xdist worker survival after test runs

## Goal
- Establish why a pytest-xdist worker survived its 2026-12-07 test run for eleven days on the production host, reproduce or rule out the survival mechanism under bounded scratch scenarios, and record an operator-facing leftover-worker detection procedure in a test-operations document, filing a follow-up issue instead of implementing any repository-side fix.

## Priority
Medium

## Scope
- **In-Scope**: read-only evidence capture of the surviving worker (PID 446111) and the pinned xdist identity; three bounded reproduction scenarios in a scratch workspace with targeted test selections (normal completion, controller SIGINT, controller SIGKILL) against the repository's pinned pytest-xdist 3.8.0; a root-cause statement with evidence labels, or an explicit Needs-confirmation with the next check; a concise leftover-worker detection note in `docs/90_deployment/deployment_01_deployment.md`; a follow-up issue file if — and only if — the root cause indicates a repository-side fix.
- **Out-of-Scope**: killing or signaling the surviving worker or any production process (operator cleanup); changing xdist worker-count policy or CI parallelism; any change to `pyproject.toml`, `tox.ini`, or `tests/conftest.py` (candidate follow-up files only); the testflaky002 flake repairs and its UNK-01 diagnostic procedure; automated tests for the lifecycle (manual verification only).
- **Dependencies**: the testflaky002 plan (closed, in `plans/done/`) is the scope record for this question — it fixed the shared-worker state-bleed path and left the worker lifecycle here; its shipped `tests/eventbus/conftest.py` repair must not be disturbed (this Plan edits no test file).
  - **Depends on**: N/A: none

## Background
- Live capture this cycle (Step 2, 2026-12-19): PID 446111 `[pytest-xdist running] tests/eventbus/test_eventbus_dlq_index.py::test_dlq_index_plan_matches_production_sql`, `PS` elapsed 11 days 18:38, accumulated CPU 07:48:40 rising to 07:48:41 across consecutive samples; `/proc/446111/status`: `State: S` (sleeping), `PPid: 1` (orphaned to init — its controlling pytest session is gone), multi-threaded (`Sl`). The process title names the test it was running when the controller disappeared.
- The 2026-12-07 run was representative of the current pins: `git show 485816540:uv.lock` (HEAD as of 2026-12-07) pins pytest-xdist 3.8.0, identical to the current `uv.lock` (`version = "3.8.0"`, line 3603); `pyproject.toml` requires `pytest-xdist>=3.5` (line 69) and `tox.ini` runs `uv run pytest tests/ -n logical` in the cov environment (line 26). Nothing in the repository configures daemonized or detached workers.
- The testflaky002 plan attributes cross-test contamination to shared worker processes and fixes the state-bleed path, and its recorded scope contains no worker-lifecycle step (`plans/done/20261219-092618_testflaky002_parallel-run-flakes.md`, checked in Step 2); the worker lifecycle question is tracked here.

## Problem
A test-run worker outlived its run by eleven days on a host that also runs production services, accumulating CPU time. The mechanism is unknown, so the same leak can recur invisibly after any interrupted or timed-out parallel run.

## Reason for Change
The leak is concrete and long-lived, was produced by normal repository test work (the 2026-12-07 run), and its unknown mechanism makes every future parallel run a candidate. The testflaky002 plan explicitly leaves this lifecycle question outside its scope, so this issue is the tracked home for it.

## Implementation Intent
Root-cause investigation first, then an operational procedure. Complete the read-only evidence capture of the orphaned worker, reproduce worker survival under three bounded scratch scenarios with the repository's pinned xdist configuration and targeted selections, name the mechanism with an evidence label (or record the specific next check when confidence is below Medium), then record the operator-visible detection procedure in the deployment operations document. A repository-side change is only proposed — as a follow-up issue — if the root cause supports it.

## Requirements
- `REQ-001`: Complete the read-only evidence record of the surviving worker: repeated `ps` CPU-time samples, `/proc/446111/status`, `cmdline`, and `fd`/`wchan` snapshots, the `PPid: 1` orphan fact, and the pinned-xdist identity at the 2026-12-07 commit, stored in a scratch log under `/tmp/opencode/xdistl001/`. MUST NOT signal or kill any process (issue Constraint).
- `REQ-002`: Run at least three distinct scenarios in a scratch workspace (`/tmp/opencode/xdistl001/`) with targeted test selections (the surviving test file `tests/eventbus/test_eventbus_dlq_index.py` plus two small test files, never a full-suite loop) against pinned pytest-xdist 3.8.0: normal completion, controller killed by SIGINT mid-run, controller killed by SIGKILL mid-run; scan `ps` for leftover scratch workers after each scenario and record per-scenario results; reproduce survival in at least one scenario or record a documented negative result across all three. Cleanup is allowed only for workers the scenarios themselves spawned, with their pre-cleanup state recorded.
- `REQ-003`: State the root cause with a `skills/DESIGN.md` evidence label in the Plan's Execution Status notes; where confidence is below Medium after the bounded scenarios, record an explicit Needs confirmation naming the specific next check (read-only `/proc` inspection of the surviving PID, execnet teardown behavior on controller death) instead of a theory.
- `REQ-004`: Add a concise leftover-worker detection note to `docs/90_deployment/deployment_01_deployment.md` in the service-management area: a post-run `ps` check command, what a healthy post-run state looks like, the orphan marker (`PPid: 1`), and escalation to the operator for cleanup. Operational note only, no implementation-location mapping.
- `REQ-005`: If the root cause indicates a repository-side fix (for example a timeout or shutdown configuration), file a follow-up issue per the issue-creator conventions and cite it in this Plan's Execution Status notes; this Plan implements no code or test-configuration change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/90_deployment/deployment_01_deployment.md` | Modify: add a concise post-run leftover-worker detection note in the service-management (§2) area | Host operations home for operator-visible checks (Decision D1); the doc's section 2 already carries service start/health operations (`docs/90_deployment/deployment_01_deployment.md:77`, checked in Step 2) | REQ-004 / AC-3 | `docs/90_deployment/deployment_01_deployment.md` (section headings at lines 29/77/281), surviving-worker evidence (`ps`/`/proc` capture of PID 446111, checked in Step 2) | N/A: docs gate via `tools/check_docs_consistency.py` and `tools/check_docs_quality.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `pyproject.toml` | Pinned test-run configuration for the scratch scenarios (`pytest-xdist>=3.5` at line 69, the `-n logical` benchmark/xdist notes); candidate follow-up file, not edited here | REQ-002, REQ-005 |
| `tox.ini` | The repository's parallel-run invocation form (`cov` env line 26) the scenarios mirror; candidate follow-up file, not edited here | REQ-002, REQ-005 |
| `tests/conftest.py` | Session fixtures are a candidate survival contributor (long-lived handles); read only, not edited (testflaky002's shipped conftest repairs stay untouched) | REQ-002, REQ-003 |
| `tests/eventbus/test_eventbus_dlq_index.py` | The test named in the surviving worker's title; one scenario selection target (read/run only) | REQ-002 |
| `uv.lock` | Pins pytest-xdist 3.8.0 today and at the 2026-12-07 commit `485816540`; the scenario harness must match this version (issue Constraint) | REQ-002 |
| `plans/done/20261219-092618_testflaky002_parallel-run-flakes.md` | The frozen scope record that excludes the worker lifecycle and shipped the conftest repairs this Plan must not disturb | Scope, REQ-002 |

## Acceptance Criteria
- AC-1: The Plan's Execution Status notes name a reproduced survival scenario (exact command and condition) or a documented negative result over three distinct scenarios (`REQ-002`).
- AC-2: A root-cause statement exists with an evidence label, or an explicit Needs confirmation with the next check (`REQ-003`).
- AC-3: The detection procedure is recorded in `docs/90_deployment/deployment_01_deployment.md` (`REQ-004`).
- AC-4: If a code fix is indicated, a follow-up issue file exists and this Plan's notes cite it (`REQ-005`).

## Tests
- Manual verification during reproduction: per-scenario `ps` leftover-worker scans recorded in the scratch log under `/tmp/opencode/xdistl001/` (REQ-002, AC-1); no new automated tests in this Plan (issue Testing Expectations).
- Docs gates validate the note row: `uv run python tools/run_validation_gates.py` (includes `check_docs_consistency.py` and `check_docs_quality.py`).

## Documentation Impact
- `docs/90_deployment/deployment_01_deployment.md`: one concise operational note (leftover-worker detection after a parallel run, orphan marker `PPid: 1`, operator escalation). No implementation-location mapping; no key tables.

## Assumptions
- The 2026-12-07 run used pytest-xdist 3.8.0 (`uv.lock` verified at commit `485816540`, identical to today), so scenarios on the current pin are representative (Operationally observed, Step 2).
- The surviving worker is orphaned (`PPid: 1`) and sleeping, accumulating CPU slowly (07:48:41 over 11.8 days elapsed); the scenarios therefore model controller death paths (SIGINT, SIGKILL), not worker spinning (Step 2 capture).
- Scratch scenario processes are the investigation's own processes and may be cleaned up with their state recorded first; the prohibition covers production-host and `/opt/llm` processes only (issue Constraint).
- The chosen operations document is the deployment guide (Decision D1); if its gate feedback shows the note belongs under a different existing section, the note placement moves within the same file — the file row does not change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? |
|---|---|---|---|---|
| UNK-01 | How the 2026-12-07 run terminated (interrupt, controller timeout, crash) was not recorded | No run log survives | Resolved only to the orphan fact (`PPid: 1`) this cycle; the scenario matrix (REQ-002) tests which termination paths leave workers; if no scenario reproduces, the next check is read-only `/proc/446111/fd` and `wchan` inspection to identify what the live worker is waiting on | False |
| UNK-02 | Whether survival is specific to interrupted runs or systematic for the repository's fixture shape (long-lived handles in workers) | Mechanism evidence | Resolved by the scenario matrix plus `tests/conftest.py` fixture inspection (REQ-002, REQ-003); a reproduced survival under SIGINT/SIGKILL with normal-completion clean names the class | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/90_deployment/deployment_01_deployment.md` | Modify | Low (operational note) | 3 | High | N/A: not deployed |

## Design
Path A: a scratch-side investigation with one repository-visible artifact (the docs note). Investigation design:

- Decision D1 (operations-doc location): `docs/90_deployment/deployment_01_deployment.md` carries the detection note because a leftover worker is host hygiene an operator acts on, and section 2 already holds service start/health operations. Alternatives rejected: `docs/test_audit_report.md` is a point-in-time audit artifact, not an operations document; `rules/toolchain.md` is a rules file and the Issue names a `docs/` document; a new testing-domain doc would need a new domain registration for a single note.
- Decision D2 (scenario matrix): three scenarios — S1 normal completion (baseline: workers should exit), S2 controller SIGINT mid-run, S3 controller SIGKILL mid-run — each with the same targeted selection (`tests/eventbus/test_eventbus_dlq_index.py` plus two small test files) under pinned xdist 3.8.0 via `uv run pytest ... -n logical` inside `/tmp/opencode/xdistl001/` scratch copies. Selections, not full-suite loops (issue Constraint). After each scenario: a 60 s settle, then `ps -eo pid,ppid,etime,time,args` filtered to the scratch workspace's python processes; leftover workers get their state recorded (`/proc/<pid>/status` read) before cleanup of scenario-spawned processes only.
- Decision D3 (evidence discipline): the root-cause statement carries a `skills/DESIGN.md` evidence label; below-Medium confidence records the next check instead of a theory (issue instruction). Read-only `/proc` inspection (`status`, `cmdline`, `fd`, `wchan`) of PID 446111 is permitted investigation; signaling is not. The multi-threaded `Sl` state of the orphan is a live hint to test in the scenarios (worker threads that outlive the controller's teardown channel).

Consumer scan: N/A beyond the docs row — the Plan touches no code symbol; the reference-file set above covers the investigation inputs.

## Implementation steps
1. **Phase 1: Complete the evidence capture**
   - [x] Finish the read-only record for PID 446111 (REQ-001): two more CPU samples, `/proc/446111/status`, `cmdline`, `fd`, `wchan`; store everything in `/tmp/opencode/xdistl001/evidence.log`. No signal to any process.
2. **Phase 2: Run the bounded scenarios**
   - [x] Build the scratch workspace and run S1/S2/S3 with the fixed selection under pinned 3.8.0 (REQ-002); record per-scenario leftover-worker scan results in `/tmp/opencode/xdistl001/scenarios.log`; clean up only scenario-spawned workers after recording their state.
3. **Phase 3: State the root cause**
   - [x] Write the root-cause statement (or the Needs-confirmation with the next check) into this Plan's Execution Status notes with its evidence label (REQ-003).
4. **Phase 4: Record the procedure and decide on a follow-up**
   - [x] Add the detection note to `docs/90_deployment/deployment_01_deployment.md` and pass the docs gates (REQ-004).
   - [x] If the root cause indicates a repository-side fix, file the follow-up issue and cite it here (REQ-005); commit the docs change (and the follow-up issue file if created).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Surviving worker (PID 446111) | Read-only inspection | `ps -o pid,ppid,stat,etime,time -p 446111`; `cat /proc/446111/status`; `ls -l /proc/446111/fd` | Evidence log records the orphan (`PPid: 1`), state, and what it waits on |
| Scratch scenarios | Manual reproduction matrix | `uv run pytest <targeted selection> -n logical` in `/tmp/opencode/xdistl001/` per S1/S2/S3, then `ps -eo pid,ppid,etime,time,args` | Each scenario's leftover-worker outcome recorded; AC-1 satisfied by one reproduction or a three-scenario negative record |
| `docs/90_deployment/deployment_01_deployment.md` | Docs gate | `uv run python tools/run_validation_gates.py` | No consistency or quality finding; note present in the service-management area |
| Follow-up decision | Record check | Plan Execution Status notes | A cited follow-up issue path, or an explicit record that the root cause indicated none |

## Risks
- **Risk**: none of the three scenarios reproduces survival and the mechanism stays unnamed → **Mitigation**: AC-1 explicitly accepts a documented three-scenario negative result, and REQ-003's Needs-confirmation path names the next concrete check (read-only `/proc/446111/fd`/`wchan` of the live orphan) rather than leaving the investigation empty.
- **Risk**: a scenario leaves its own leftover workers running on the shared host → **Mitigation**: per-scenario scans catch them; cleanup of scenario-spawned processes is permitted after their state is recorded, and selections are small so CPU cost is bounded.
- **Risk**: investigation activity disturbs production services on the same host → **Mitigation**: targeted selections only (never full-suite loops), single `-n logical` runs, no process under `/opt/llm` is signaled (issue Constraint).
- **Risk**: concluding a repository-side fix too eagerly from one reproduced scenario → **Mitigation**: evidence-label discipline (Decision D3) plus REQ-005's follow-up-issue channel keeps any code change out of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Complete the evidence capture | Completed | 2026-12-19 | 2026-12-19 | Deviation recorded: PID 446111 was gone before execution (host scan: zero pytest/xdist processes; `/proc/446111` absent). `/tmp/opencode/xdistl001/evidence.log` records the live negative scan, the retained 2026-12-19 Background capture, and the identical xdist 3.8.0 pin (`git diff 485816540 HEAD -- uv.lock`: empty). The planned CPU samples and `/proc/446111` fd/wchan inspection are not executable |
| 2 | Phase 2: Run the bounded scenarios | Completed | 2026-12-19 | 2026-12-19 | Valid scenarios S1 (normal), S2 (controller SIGINT), S3 (controller SIGKILL mid-run), S6 (controller SIGKILL mid-run over `tests/integration`, the primary probe); S4/S5 recorded as invalid kill attempts (controller had exited naturally first). Zero leftover workers in every valid scenario after the 60 s settle; no cleanup kill was needed. Records: `/tmp/opencode/xdistl001/scenarios.log` |
| 3 | Phase 3: State the root cause | Completed | 2026-12-19 | 2026-12-19 | Root-cause statement recorded below (AC-1: documented negative result; AC-2: Needs confirmation with the replacement next check) |
| 4 | Phase 4: Record the procedure and decide on a follow-up | Completed | 2026-12-19 | 2026-12-19 | Detection note added as `docs/90_deployment/deployment_01_deployment.md` section 2.7; docs gates pass (see procedure Execution Status). REQ-005: the root cause indicated no repository-side fix; no follow-up issue filed |

Root-cause statement (REQ-003): worker survival was NOT reproduced in any valid scenario (S1 normal completion, S2 controller SIGINT, S3 and S6 controller SIGKILL while workers were mid-test; `/tmp/opencode/xdistl001/scenarios.log`). On the pinned pytest-xdist 3.8.0 every spawned worker terminated within the 60 s settle after its controller exited or died; S6's captured output shows a worker outliving the SIGKILLed controller only through its own `pytest_sessionfinish` teardown, failing to send on the closed channel ("OSError: cannot send (already closed?)") and exiting (Operationally observed; Strongly implied by code — `execnet/gateway_base.py` receive-thread EOF path ends the receive loop, closes read/write, and shuts down the receive pool, lines 1167-1182). The 2026-12-07 run's 11-day survivor remains unexplained: `Needs confirmation`. The originally named next check (read-only `/proc/446111` wchan/fd inspection) is moot — PID 446111 was already absent at execution time. The replacement check is stated in the Phase 1/2 records: on the next appearance of a leftover worker, capture `/proc/<pid>/wchan`, `/proc/<pid>/fd`, and `/proc/<pid>/status` before cleanup; the operator-visible detection procedure is now `docs/90_deployment/deployment_01_deployment.md` section 2.7. REQ-005 decision: the root cause indicated no repository-side fix (no reproduction; all tested controller-death paths self-terminate workers on the pinned version); no follow-up issue filed.

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-182809_1_docs_90_deployment_deployment_01_deployment.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-110553_xdistl001_investigate-xdist-worker-survival.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261219-092618_testflaky002_parallel-run-flakes.md` (worker lifecycle left out of its scope)
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-162854
- **Evidence revision**: 23e9375d569b1e6e7556eb7ab9b0b45b260e54e9
- **Related target files**: `docs/90_deployment/deployment_01_deployment.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background (Operationally observed); AI Implementation Instruction (read-only) | N/A: scratch-side evidence log; no repository file | Phase 1 | AC-2 | `/tmp/opencode/xdistl001/evidence.log` records | Explicit in issue |
| REQ-002 | Required Changes item 1; Constraints (bounded, scratch) | N/A: scratch-side scenarios; no repository file | Phase 2 | AC-1 | `/tmp/opencode/xdistl001/scenarios.log` per-scenario `ps` scans | Explicit in issue |
| REQ-003 | Required Changes item 2; Unresolved Questions | N/A: statement recorded in this Plan's Execution Status notes | Phase 3 | AC-2 | Evidence-label review at Phase 3 close | Explicit in issue |
| REQ-004 | Required Changes item 3; Documentation Impact | `docs/90_deployment/deployment_01_deployment.md` | Phase 4 | AC-3 | docs gates via `tools/run_validation_gates.py` | Explicit in issue |
| REQ-005 | Required Changes item 4; Acceptance Criteria | N/A: follow-up issue file only if indicated | Phase 4 | AC-4 | follow-up issue citation in Execution Status notes | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-182809 -->
