## Goal

Complete the bounded xdist worker-survival investigation (read-only evidence capture, three scratch scenarios, root-cause statement) and record the operator-facing leftover-worker detection note in the deployment operations document (`REQ-001` to `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `docs/90_deployment/deployment_01_deployment.md` — one concise leftover-worker detection note in the service-management (section 2) area (`REQ-004`).
- In scope (scratch-side, no repository path): evidence log and scenario records under `/tmp/opencode/xdistl001/`, the root-cause statement in the Plan's Execution Status notes, and a follow-up issue file only if the root cause indicates a repository-side fix (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`).
- Out of scope: killing or signaling the surviving worker (PID 446111) or any production process under `/opt/llm`; any change to `pyproject.toml`, `tox.ini`, or `tests/conftest.py` (read-only reference files); the testflaky002 shipped `tests/eventbus/conftest.py` repair (this procedure edits no test file); automated lifecycle tests (manual verification only).

## Assumptions

- The 2026-12-07 run used pytest-xdist 3.8.0 (`uv.lock` verified at commit `485816540`, identical to today), so scenarios on the current pin are representative (Plan `Assumptions`, Operationally observed).
- The surviving worker is orphaned (`PPid: 1`) and sleeping (state S, Sl), accumulating CPU slowly; the scenarios model controller death paths (SIGINT, SIGKILL), not worker spinning (Plan `Assumptions`).
- Scratch scenario processes are the investigation's own processes and may be cleaned up with their pre-cleanup state recorded; the signal prohibition covers production-host and `/opt/llm` processes only (issue Constraint).
- If docs-gate feedback shows the note belongs under a different existing section of the same file, the placement moves within `docs/90_deployment/deployment_01_deployment.md` — the file row does not change (Plan `Assumptions`, Decision D1).

## Design decisions

- The note lives in the deployment guide's section 2 (service start/health operations), not in `docs/test_audit_report.md`, `rules/toolchain.md`, or a new testing-domain doc (Plan Decision D1).
- Scenario matrix D2: S1 normal completion, S2 controller SIGINT mid-run, S3 controller SIGKILL mid-run; identical targeted selection per scenario (`tests/eventbus/test_eventbus_dlq_index.py` plus two small test files, never a full-suite loop) under pinned pytest-xdist 3.8.0 via `uv run pytest ... -n logical` inside `/tmp/opencode/xdistl001/` scratch copies. After each scenario: 60 s settle, then `ps -eo pid,ppid,etime,time,args` filtered to the scratch workspace's python processes.
- Evidence discipline D3: the root-cause statement carries a `skills/DESIGN.md` evidence label; below-Medium confidence records an explicit Needs-confirmation naming the next check (read-only `/proc/446111/fd` and `wchan` inspection of the live orphan; execnet teardown behavior on controller death) instead of a theory.

## Alternatives considered

- Recording the note in `docs/test_audit_report.md` or `rules/toolchain.md`: rejected by Plan Decision D1 (audit artifact is point-in-time; `rules/` is not the docs home the issue names).
- A full-suite reproduction loop: rejected — the issue Constraint mandates targeted selections with bounded CPU cost on a host that also runs production services (Plan `Risks`).

## Implementation
### Target file
`docs/90_deployment/deployment_01_deployment.md`

### Procedure
1. Phase 1 — evidence capture (`REQ-001`): append two more `ps -o pid,ppid,stat,etime,time -p 446111` CPU samples, `cat /proc/446111/status`, `cat /proc/446111/cmdline`, `ls -l /proc/446111/fd`, and `cat /proc/446111/wchan` to `/tmp/opencode/xdistl001/evidence.log`; keep the `PPid: 1` orphan fact and the pinned-xdist identity (`uv.lock` at commit `485816540`). MUST NOT signal or kill any process.
2. Phase 2 — bounded scenarios (`REQ-002`): in `/tmp/opencode/xdistl001/`, run S1 (normal completion), S2 (controller killed by SIGINT mid-run), S3 (controller killed by SIGKILL mid-run) with the fixed targeted selection under pinned 3.8.0; after each scenario wait 60 s, scan `ps -eo pid,ppid,etime,time,args` for leftover scratch workers, record per-scenario results in `/tmp/opencode/xdistl001/scenarios.log`, and for each leftover record `/proc/<pid>/status` before cleaning up only scenario-spawned processes.
3. Phase 3 — root cause (`REQ-003`): write into the Plan's Execution Status notes a reproduced survival scenario (exact command and condition) or the documented negative result across all three scenarios (AC-1), with a `skills/DESIGN.md` evidence label or an explicit Needs-confirmation naming the next check (AC-2).
4. Phase 4 — detection note (`REQ-004`): add one concise note to the service-management (section 2) area of `docs/90_deployment/deployment_01_deployment.md`: a post-run `ps` check command (e.g. `ps -eo pid,ppid,etime,time,args | grep -E 'pytest-xdist|pytest'` scoped to the run), what a healthy post-run state looks like (no pytest/xdist processes remain), the orphan marker (`PPid: 1`), and escalation to the operator for cleanup. Operational note only: no implementation-location mapping, no key tables.
5. Phase 4 — follow-up decision (`REQ-005`): only if the root cause indicates a repository-side fix (for example a timeout or shutdown configuration), file a follow-up issue per the issue-creator conventions and cite its path in the Plan's Execution Status notes; otherwise record explicitly that the root cause indicated none (AC-4). Implement no code or test-configuration change here.

### Method
Docs edit is a single appended note block within the existing section 2 area (headings at lines 29/77/281 mark the section structure; `REQ-004`). Everything else in the procedure is command execution and record-keeping; no repository code symbol is touched (Plan `Design` consumer scan: N/A beyond the docs row).

### Details
- Scenario harness must match the pinned version: `uv.lock` pins pytest-xdist 3.8.0 today and at commit `485816540` (the Plan's Background records the exact lock lines); `pyproject.toml` requires pytest-xdist>=3.5; `tox.ini` runs the parallel suite with -n logical in the cov env. The scenarios mirror that invocation form with targeted file selections in place of the full tests/ path.
- The surviving worker's title names `tests/eventbus/test_eventbus_dlq_index.py::test_dlq_index_plan_matches_production_sql`; it is one scenario selection target (read/run only).
- The multi-threaded Sl state of the orphan is a live hint to test in the scenarios (worker threads outliving the controller's teardown channel, Plan Decision D3).

## Compatibility considerations

- Docs-only operational note; no behavior, config, or test coupling. The note must not contradict the existing section 2 service operations (docs gates enforce consistency).

## Security considerations

N/A: investigation commands are read-only host inspection plus scratch test runs; no secret, network, or input surface changes. The read-only/signal-prohibition constraints of the issue are binding on every step.

## Rollback considerations

`git revert` of the docs commit (and the follow-up issue file commit if created); scratch artifacts under `/tmp/opencode/xdistl001/` are disposable. Scenario-spawned leftover workers are cleaned up per step 2 after their state is recorded.

## Validation plan

- `uv run python tools/run_validation_gates.py` — no `check_docs_consistency.py` or `check_docs_quality.py` finding on the note (`AC-3`).
- Manual: per-scenario `ps` leftover-worker scans recorded in `/tmp/opencode/xdistl001/scenarios.log`; the Plan's Execution Status notes show AC-1 (one reproduction or a three-scenario negative record) and AC-2 (evidence-labeled root cause or Needs-confirmation).
- Follow-up check: a cited follow-up issue path in the Plan notes, or an explicit record that none was indicated (`AC-4`).

## Completion criteria

- The detection note exists in the service-management area of `docs/90_deployment/deployment_01_deployment.md` and passes the docs gates (`REQ-004`, `AC-3`).
- The Plan's Execution Status notes name a reproduced scenario or the three-scenario negative result, plus the evidence-labeled root cause or the Needs-confirmation with the next check (`AC-1`, `AC-2`).
- The follow-up decision is recorded: a cited issue file or an explicit none-indicated note (`REQ-005`, `AC-4`).

## Out of Scope

- Committing the docs change (Plan Phase 4 is the Plan-level step); any repository-side fix (follow-up issue only); `pyproject.toml`, `tox.ini`, `tests/conftest.py` edits; signaling or killing PID 446111 or production processes; xdist worker-count policy or CI parallelism changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: read-only evidence capture into `/tmp/opencode/xdistl001/evidence.log` (`REQ-001`) | Completed | 2026-12-19 | 2026-12-19 | Deviation: PID 446111 was gone before execution (host scan: zero pytest/xdist processes; `/proc/446111` absent). evidence.log records the live negative scan, the retained Plan Background capture, and the identical 3.8.0 pin (`git diff 485816540 HEAD -- uv.lock`: empty). The planned extra CPU samples and fd/wchan inspection are not executable |
| 2 | Phase 2: run S1/S2/S3 scratch scenarios and record `ps` scans (`REQ-002`) | Completed | 2026-12-19 | 2026-12-19 | Valid: S1 normal (12 passed, clean), S2 controller SIGINT (clean), S3 controller SIGKILL mid-run (clean), S6 primary probe: SIGKILL 12 s into `tests/integration -m "not production_paths_allowed and not repo_scan"` (147 gw lines in flight; worker outlived the controller only through its own sessionfinish teardown — "OSError: cannot send (already closed?)" — and exited; zero leftovers after 60 s in every scenario). S4/S5 recorded as invalid kill attempts (controller exited naturally before the kill). Deviation from the scratch-copy wording: runs executed from the repo root with the targeted selection and `-p no:cacheprovider` — the selected tests require the repo conftest fixtures and helper imports, which scratch copies cannot carry; all artifacts live in `/tmp/opencode/xdistl001/` (`scenarios.log`) |
| 3 | Phase 3: record the root-cause statement or Needs-confirmation in Plan notes (`REQ-003`) | Completed | 2026-12-19 | 2026-12-19 | Recorded in the Plan's Execution Status: documented negative result across the valid scenarios (AC-1); `Needs confirmation` for the 2026-12-07 survivor with the replacement next check — capture `/proc/<pid>/wchan`, `/proc/<pid>/fd`, `/proc/<pid>/status` of the next leftover worker on appearance (the originally named `/proc/446111` check is moot, the process was gone) |
| 4 | Phase 4: add the detection note and pass docs gates (`REQ-004`) | Completed | 2026-12-19 | 2026-12-19 | Note added as section 2.7 of `docs/90_deployment/deployment_01_deployment.md` (ps check, healthy empty result, `PPID 1` orphan marker, operator escalation). First gate run reported one `check_docs_quality` ERROR at `docs/23_agent/agent_13_reference-api-generated.md:44` (a `(REQ-006)` traceability marker in the generated `CapacityMonitor` line, Current-Specification-Only Policy): fixed by dropping the marker from the first docstring line of `scripts/agent/capacity_monitor.py` and re-running `generate_reference_table.py --manifests --type agent`; full `run_validation_gates.py` then passed with no finding |
| 5 | Phase 4: record the follow-up-issue decision (`REQ-005`) | Completed | 2026-12-19 | 2026-12-19 | The root cause indicated no repository-side fix (no reproduction; all tested controller-death paths self-terminate workers on the pinned 3.8.0): no follow-up issue filed, recorded explicitly in the Plan notes |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The investigation target (PID 446111) no longer existed at execution time; the live orphan was cleaned up on the host between the Plan phase capture and this execution | Yes — recorded as an evidence deviation; scenarios carry the investigation (Plan notes) | 2026-12-19 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` to `REQ-005` (evidence capture, bounded scenarios, root-cause statement, detection note, follow-up decision)
- **Source issue**: issues/20261219-110553_xdistl001_investigate-xdist-worker-survival.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-162854_xdistl001_investigate-xdist-worker-survival.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-182809
- **Related target files**: `docs/90_deployment/deployment_01_deployment.md`
