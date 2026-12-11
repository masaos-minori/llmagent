# Authorization TTL failure policy and readiness contract

## Goal
- Record an approved ADR-013 rule for what happens to expired authorization grants and to readiness when the TTL sweep fails, then pin that approved rule with end-to-end tests, while preserving atomic generation publication and least privilege (no runtime code change is required because the approved rule is the currently implemented, visibility-bounded behavior).

## Priority
High

## Scope
- **In-Scope**: add ADR-013 Decision Detail 19 recording the approved expired-grant-under-sweep-failure rule and the readiness rule, with an Approval Record entry; replace the "not an approved rule" text on the health endpoint page with the approved contract; add the end-to-end sweep-failure/recovery tests and the missing readiness/no-credential-leak assertions.
- **Out-of-Scope**: changing runtime authorization or health code (`scripts/eventbus/auth.py`, `scripts/eventbus/authz_ttl.py`, `scripts/eventbus/health_route.py` are read-only here); request-time expiry checks; flipping `readiness` on `authz_sweep_failing`; retention, archive, and replay behavior.
- **Dependencies**: Blocking prerequisite: an approved ADR-013 decision on expired grants and readiness under sweep failure; it is resolved by this Plan's Phase 1 approval record, which records the repository owner's batch instruction for this issue set (memo1.md: proceed with a detailed recommendation) as the task-level approval, following the `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard. Blocks the retention/archive/WAL health issue (evbc004, TTL-specific health behavior) and the EventBus documentation reconciliation issue (evbc005); both must be planned after this Plan lands.

## Background
- Authorization authority is the single in-force `AuthzGeneration` snapshot (`scripts/eventbus/auth.py:60-80`); consumer access is decided by `Principal.is_granted(consumer_id, topic)` (`scripts/eventbus/auth.py:54-56`) against the generation's principals map. TTL expiry entries live only in `generation.expiries` and are removed only when the sweep publishes a new generation: there is no request-time expiry check (confirmed this cycle).
- The sweep (`scripts/eventbus/authz_ttl.py:58-127`) aborts on a lost compare-and-swap race and on a failed principal build (the previous generation stays in force); `authz_sweep_loop` (`:129-148`) records `failed` on `OSError`/`ValueError` and keeps the task alive. A failed or aborted cycle therefore leaves expired grants usable until the next successful cycle or a restart.
- Health already reports this (`scripts/eventbus/health_route.py:63-70` degraded reasons `authz_sweep_task_stopped` / `authz_sweep_failing`; `:322` `liveness` is false when either loop task is not running; `readiness` flips false only for db/capacity/retention criticals). `docs/24_eventbus/eventbus_10_health_endpoint.md:42` states explicitly: the sweep is the only removal mechanism, expired grants stay effective until a later cycle succeeds, and "neither ADR-013 nor ADR-006 states whether a failing sweep must make the service not ready. The readiness rule for sweep failure below is the implemented behavior, not an approved fail-open or fail-closed rule."
- ADR-013 approves the mechanism (Decision Details 13, 14, 18 approved as written, `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md:105-117,305`) but contains no decision about the expired-grant window under sweep failure or the readiness question. The approval gap claimed by the Issue is confirmed.
- Existing tests prove generation retention on a failed rebuild (`tests/eventbus/test_authz_generation_ttl.py:217-251`), race aborts (`:172-216`, `TestAdminSweepRace`), loop failure recording (`:502-513`), and health degraded reasons (`tests/eventbus/test_eventbus_health.py:887-903`), but none exercises an expired grant through the authorization path after a failed cycle, none asserts `readiness` under `authz_sweep_failing`, and none proves revocation by the next successful cycle through a consumer request. The test gap claimed by the Issue is confirmed.

## Problem
Atomic snapshot safety does not by itself establish the policy for expired grants after a failed sweep: today an expired grant stays usable until the next successful cycle (unbounded if cycles keep failing), and a degraded health response coexists with `readiness` true and the deployment gate passing. The behavior is real and visible but unapproved, so it is a security/deployment-policy gap rather than a code defect.

## Reason for Change
This is a security-sensitive policy with an open approval, and the readiness contract is coupled to the retention and health work planned in the same issue batch (evbc004 and evbc005 read the final health/TTL contract). Recording the decision closes the gap the health page itself flags as unapproved.

## Implementation Intent
Approve the proportionate rule recommended by analysis — a bounded fail-open with mandatory visibility — instead of inventing a stricter mechanism: the sweep stays the only removal mechanism, a failed cycle keeps the previous generation in force until the next successful cycle or restart, `authz_sweep_failing` degrades health (HTTP 503) without changing liveness or readiness, and `authz_sweep_task_stopped` already fails liveness and the gate. Record that contract in ADR-013 with a task-level approval entry, align the health page, and pin the whole behavior with tests so any later change is a deliberate, traceable amendment.

## Requirements
- `REQ-001`: Add ADR-013 Decision Detail 19 under "Authorization TTL and expiry" recording: the expiry sweep is the only removal mechanism; a failed sweep cycle or aborted compare-and-swap race leaves the previous generation in force, so an expired grant remains effective only until the next successful sweep cycle or a restart; a failing cycle adds `authz_sweep_failing` (HTTP 503) and does not change `liveness` or `readiness`; a stopped task fails `liveness` and the deployment gate; sustained `authz_sweep_failing` is an actionable monitoring condition. Add an Approval Record entry (task-level, following the governance ADR Acceptance Evidence Standard) and a Verification-matrix row for the new detail. Do not modify the already-approved Details 9, 13, 14, or 18.
- `REQ-002`: Replace the "implemented behavior, not an approved fail-open or fail-closed rule" sentence in `docs/24_eventbus/eventbus_10_health_endpoint.md` with the approved contract and a pointer to ADR-013 Decision Detail 19; keep the reason table and gate table semantics unchanged.
- `REQ-003`: Add tests that (a) after a grant expires and a sweep cycle fails, an authorized consumer request for the expired pair still succeeds and the in-force generation is unchanged; (b) the next successful sweep cycle revokes it (the same request is then denied) with one `target="ttl_expiry"` audit record and no bearer token or secret appearing in logs, health bodies, or test output; (c) `GET /health` after a failed cycle reports `authz_sweep_failing`, `liveness` true, and `readiness` true.
- `REQ-004`: Introduce no runtime change and no unapproved fail-open/fail-closed choice: `scripts/eventbus/auth.py`, `scripts/eventbus/authz_ttl.py`, and `scripts/eventbus/health_route.py` must be byte-identical after implementation; the approved rule is verified against the existing implementation by REQ-003's tests.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Approval of the expired-grant and readiness contract | Add Decision Detail 19 (sweep-failure policy), an Approval Record entry, and a Verification-matrix row | REQ-001 / AC-1, AC-2 | "Authorization TTL and expiry" details 13-14 at lines 105-117; Detail 18 at line 117; Approval Record lines 298-307 (checked in Step 2) | `tools/check_docs_consistency.py --domain eventbus` | Verified |
| `docs/24_eventbus/eventbus_10_health_endpoint.md` | Health contract wording | Replace the unapproved-rule sentence at line 42 with the approved contract and ADR-013 Detail 19 pointer; keep tables unchanged | REQ-002 / AC-2 | "Current behavior of expired grants ... not an approved fail-open or fail-closed rule" at line 42; reason rows lines 52-53; gate rows lines 72-81 (checked in Step 2) | `tests/eventbus/test_eventbus_health.py` | Verified |
| `tests/eventbus/test_authz_generation_ttl.py` | TTL sweep behavior tests | Add the expired-grant-after-failed-cycle, next-cycle-revocation, and no-credential-leak end-to-end tests | REQ-003 / AC-1, AC-3 | failed-rebuild test lines 217-251 proves generation identity but never uses the expired grant through the authorization path; fixtures `gen_client`/`injectable_clock` already exist (checked in Step 2) | self | Verified |
| `tests/eventbus/test_eventbus_health.py` | Health tier tests | Extend the sweep-failure tier coverage with the `readiness` assertion and a no-secret-in-body assertion | REQ-003 / AC-2, AC-3 | `test_health_503_when_sweep_cycle_failed` lines 887-903 asserts `liveness` true but not `readiness` (checked in Step 2) | self | Verified |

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
| `scripts/eventbus/auth.py` | The one-generation invariant and `Principal.is_granted` are the behavior the ADR text and tests must match; REQ-004 forbids editing it | REQ-001, REQ-003, REQ-004 |
| `scripts/eventbus/authz_ttl.py` | Sweep abort semantics (race, failed build) and loop failure recording that the approved rule describes | REQ-001, REQ-003 |
| `scripts/eventbus/health_route.py` | `_sweep_reasons` and the tier computation the health tests assert against | REQ-002, REQ-003 |
| `scripts/eventbus/config.py` | `authz_max_ttl_seconds` / `authz_sweep_interval_seconds` (`:95-96`, validated `:162-168`) bound the grant lifetime and retry interval quoted in ADR-013 Detail 19 | REQ-001 |
| `tests/eventbus/test_admin_topics_authorization.py` | Existing TTL validation and publish-order coverage the new tests must not duplicate | REQ-003 |
| `docs/00_governance/governance_01_documentation-policy.md` | The ADR Acceptance Evidence Standard that the new Approval Record entry must follow | REQ-001 |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | The sweep-interval and max-TTL configuration wording referenced by the approved rule | REQ-001, REQ-002 |
| `plans/done/20261112-120726_rmcompat004_eventbus-config-auth-audit.md` | Precedent for a task-level ADR-013 approval entry and its wording | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): ADR-013 contains an approved Decision Detail 19 stating the expired-grant-under-sweep-failure rule and the readiness rule; Approved Details 9/13/14/18 are unchanged.
- `AC-2` (REQ-002, REQ-004): The health page no longer describes the sweep-failure readiness rule as unapproved, and the two agree with the implementation: `git diff` shows no change under `scripts/`, and the tests pass against the unchanged code.
- `AC-3` (REQ-003): A failed cycle after expiry keeps the expired grant effective (request 200, generation unchanged); the next successful cycle revokes it (request denied) with one `ttl_expiry` audit record; health reports `authz_sweep_failing` with `liveness` true and `readiness` true; no bearer token or secret appears in logs, health bodies, or test output.
- All Requirements have evidence-backed outcomes; no approved ADR invariant or safety guarantee was changed silently.

## Tests
- `REQ-003` in `tests/eventbus/test_authz_generation_ttl.py`: with the `gen_client` fixture, grant a pair with `ttl_seconds`, advance the injectable clock past expiry, force the next cycle to fail (`_build_principal_map` raises, as in the existing line 237-241 pattern), then issue a consumer request for the pair and assert success with the same in-force generation; restore the writer, advance the clock, run a successful cycle, and assert the same request is denied with exactly one `target="ttl_expiry"` audit record; capture logs and assert no bearer token value appears (INV-05).
- `REQ-003` in `tests/eventbus/test_eventbus_health.py`: extend the `sweep_stub_client` failure tier test set with `body["readiness"] is True` under `authz_sweep_failing`, and assert the health body contains no token material.
- Suite gates: `uv run pytest tests/eventbus -q`; `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) including `tools/check_docs_consistency.py --domain eventbus` and `tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json`.

## Documentation Impact
The `docs/00_index.md` "Document References by Task" mapping for EventBus authorization/health work points to the ADR-013 authorization ADR (row 1) and the health endpoint page in the eventbus documentation domain (row 2), both already named in the frozen table; no other documentation is updated and the generated reference is untouched (no exported symbol changes). REQ-001 and REQ-002 drive the updates.

## Assumptions
- The repository owner's batch instruction for this issue set (proceed with a detailed recommendation for owner-confirmation items) authorizes recording the recommended rule as a task-level ADR-013 approval; the owner reviews this Plan before `plan-to-implementation-procedure` runs, so the approval is reviewed, not assumed.
- The recommended rule is the currently implemented behavior (bounded fail-open with 503 visibility; readiness unchanged; liveness gates stopped tasks). Alternatives considered and rejected in Design; an owner amendment to flip `readiness` on `authz_sweep_failing` remains possible later as a deliberate ADR change.
- `scripts/eventbus/auth.py`, `scripts/eventbus/authz_ttl.py`, and `scripts/eventbus/health_route.py` are listed in the Issue's Target Files or Areas but need no modification: the approved rule matches the implementation, which REQ-003 tests and REQ-004 pins.
- Authorization state is process memory only (`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md:240`): no deployed database or service coordination is affected; a restart republishes the baseline (already approved restart semantics).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner prefers the rejected alternative (flip `readiness` false on sustained `authz_sweep_failing`) over the recommended bounded fail-open | Individual owner statement beyond the batch instruction | Recommended option proceeds per the batch instruction; the ADR Approval Record and Design record the alternatives so an amendment is one deliberate edit | False |
| UNK-02 | Whether an individual-name Approval Record is required in addition to the task-level entry for Decision Detail 19 | Maintainer statement | Task-level approval follows the governance ADR Acceptance Evidence Standard (precedent at ADR-013:305); owner writes individual statements per `governance_05` if required | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Modify | Medium | 14 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_10_health_endpoint.md` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_authz_generation_ttl.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_health.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |

## Design
- **Approved rule (recommended, Path B analysis)**: keep the sweep as the only removal mechanism (approved Detail 14 unchanged) and approve its failure consequence explicitly: a failed or race-aborted cycle keeps the previous generation in force, so an expired grant stays effective only until the next successful cycle (retry every `authz_sweep_interval_seconds`, default 60 s) or a restart; grant lifetime is bounded by `authz_max_ttl_seconds` (default 86400 s) plus the failure window; `authz_sweep_failing` yields HTTP 503 with the reason while `liveness`/`readiness` stay true, and `authz_sweep_task_stopped` fails `liveness` and the gate.
- **Alternatives and compatibility impact**: (A) flip `readiness` false on `authz_sweep_failing` — rejected: it converts one transient cycle error (a single `OSError`) into a deployment-gate failure while the already-running service is exposed identically, so it protects deployments without protecting the runtime state, and it pressures operators to suppress the signal. (B) request-time expiry checks in `resolve_principal`/`is_granted` — rejected: it splits authority between the in-force generation snapshot and a live clock, contradicting the approved one-generation invariant (Details 9/14: "Expiries live only in the in-force generation"), adds clock coupling to every authorized request, and needs an ADR redesign rather than an approval. (C) stop the sweep task on repeated failures — rejected: it converts a degraded state into a liveness failure and a baseline-republishing restart, a larger availability trade than the grant window it closes.
- **No runtime change**: the ADR and health page adopt the implemented behavior; REQ-004 verifies byte-identical `scripts/` after implementation. This keeps atomic generation publication, compare-and-swap, deny-all defaults, and least privilege exactly as approved.
- **Test-first contracts**: the new tests reference ADR-013 Decision Detail 19 in their docstrings so a future policy change must amend both the ADR and the pinned tests. Generation-conflict behavior is already pinned (`TestAdminSweepRace`, `test_sweep_aborts_on_concurrent_generation_bump`) and is not duplicated.
- **Predictable fallout**: no exported symbol changes, so `registry/manifests/eventbus_api.yaml` and the generated reference stay untouched and `tools/generate_reference_table.py --check` is unaffected. ADR-013 gains one numbered detail; `tools/check_docs_consistency.py` and the ADR structure/front-matter checker (`tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json`) cover the edits. Health semantics wording in `docs/24_eventbus/eventbus_06_observability-metrics-and-monitoring.md` reports the same degraded reasons; it already matches the approved rule and needs no edit (verified against the reason rows).
- **Operational inspection**: the authorization subsystem owns no persistent state (ADR-013:240; the sweep is in-memory), and the earlier operational scan this session found no process holding `/opt/llm/db/eventbus.sqlite` and nothing listening on port 8015 — no live coordination is required for this Plan. The deployed tree needs no redeploy for this Plan because it changes no `scripts/` or `config/` file.
- **Validation baseline**: this cycle's recorded baseline (full suite 19106 passed / 1 skipped; diff-cover clean) applies unchanged; this Plan adds tests only.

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

1. **Phase 1: Record the approval in ADR-013**
   - [ ] Add Decision Detail 19 (expired-grant window under sweep failure, retry bound via `authz_sweep_interval_seconds`, 503 visibility, `liveness`/`readiness` semantics, sustained-failure monitoring duty), an Approval Record entry for it (task-level, governance ADR Acceptance Evidence Standard), and a Verification-matrix row (REQ-001; `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`)
2. **Phase 2: Align the health endpoint page**
   - [ ] Replace the unapproved-rule sentence with the approved contract and the ADR-013 Detail 19 pointer; keep the reason and gate tables unchanged (REQ-002; `docs/24_eventbus/eventbus_10_health_endpoint.md`)
3. **Phase 3: Pin the TTL failure and recovery contract with tests**
   - [ ] Add the expired-grant-after-failed-cycle, next-cycle-revocation, audit-count, and no-credential-leak tests referencing Decision Detail 19 (REQ-003, REQ-004; `tests/eventbus/test_authz_generation_ttl.py`)
4. **Phase 4: Pin the health tier assertions**
   - [ ] Add the `readiness`-true assertion under `authz_sweep_failing` and the no-secret-in-body assertion (REQ-003; `tests/eventbus/test_eventbus_health.py`)
5. **Phase 5: Verification and close-out**
   - [ ] Run `uv run pytest tests/eventbus -q`, confirm `git diff` shows no change under `scripts/` (REQ-004), `git add -N` new files, and run `uv run python tools/run_validation_gates.py` including `tools/check_docs_consistency.py --domain eventbus` and `tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` (all Requirements)
   - [ ] Deploy hand-off: `N/A: no scripts/ or config/ change` — document sync to `/opt/llm/docs` rides the next user-deployed change (`skills/deploy/SKILL.md`) (all Requirements)

### Release units
**Unit**: ADR approval and health page | **Phases**: 1, 2 | **Reason**: the health page cites ADR-013 Decision Detail 19; landing it before the ADR amendment leaves a dangling decision reference that `tools/check_docs_consistency.py` reports, so neither phase passes the documentation gate alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Documentation structure and consistency | `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json`; `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0; Detail 19 and the Approval Record entry present |
| `docs/24_eventbus/eventbus_10_health_endpoint.md` | Documentation consistency | `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0; no "unapproved rule" wording remains |
| `tests/eventbus/test_authz_generation_ttl.py` | Unit (injectable clock, monkeypatched failure, TestClient consumer request) | `uv run pytest tests/eventbus/test_authz_generation_ttl.py -q` | Failure-window grant stays effective; next cycle revokes with one audit record; no secret in captured logs |
| `tests/eventbus/test_eventbus_health.py` | Unit (sweep stub) | `uv run pytest tests/eventbus/test_eventbus_health.py -q` | `authz_sweep_failing` with `liveness` true and `readiness` true; body carries no token |
| whole diff | Coverage and gates | `uv run python tools/run_validation_gates.py --full` | diff-cover >= 90 %; all gates exit 0; `git diff scripts/` empty |

## Risks
- **Risk**: approving the bounded fail-open leaves expired grants usable for an unbounded window if sweep cycles fail persistently → **Mitigation**: persistently failing cycles emit HTTP 503 with `authz_sweep_failing` every health check, the ADR and health page state the operator duty to treat sustained failure as actionable, and a stopped task already fails liveness and the deployment gate; a later fail-closed amendment remains one deliberate edit (Design alternatives recorded).
- **Risk**: tests pinning the current behavior make it look permanent and discourage a needed security change → **Mitigation**: test docstrings cite Decision Detail 19 and the Design records the two rejected alternatives with their trade-offs, so an amendment changes the ADR first and the tests follow.
- **Risk**: the task-level approval entry is challenged as insufficient for a security policy → **Mitigation**: the entry follows the governance ADR Acceptance Evidence Standard and the 2026-12-06 precedent (ADR-013:305); individual maintainer statements can be added without changing decision text (UNK-02).
- **Risk**: the new tests duplicate existing race/rebuild coverage and drift → **Mitigation**: the new tests exercise only the unproven path (grant usage through the authorization route plus tier booleans) and reuse the existing `gen_client`/`injectable_clock`/`sweep_stub_client` fixtures.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Record the approval in ADR-013 | Completed | — | 20261211-111314 |  |
| 2 | Phase 2: Align the health endpoint page | Completed | — | 20261211-111314 |  |
| 3 | Phase 3: Pin the TTL failure and recovery contract with tests | Completed | — | 20261211-111314 |  |
| 4 | Phase 4: Pin the health tier assertions | Completed | — | 20261211-111314 |  |
| 5 | Phase 5: Verification and close-out | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-091833_01_docs_10_adr_adr_02_04_013_eventbus-authentication-authorization.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-091833_02_docs_24_eventbus_eventbus_10_health_endpoint.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-091833_03_tests_eventbus_test_authz_generation_ttl.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-091833_04_tests_eventbus_test_eventbus_health.py.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261209-110029_evbc002_authz-ttl-readiness-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-080147
- **Evidence revision**: e0993f03d6b0dd8488dc510afa5ba502f96147c3
- **Related target files**: docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md, docs/24_eventbus/eventbus_10_health_endpoint.md, tests/eventbus/test_authz_generation_ttl.py, tests/eventbus/test_eventbus_health.py

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes and Dependencies; gap confirmed at `docs/24_eventbus/eventbus_10_health_endpoint.md:42` | `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | 1 | AC-1, AC-2 | `tools/check_docs_structure.py`, `tools/check_docs_consistency.py --domain eventbus` | Confirmed by repository evidence |
| REQ-002 | Documentation Impact; `docs/24_eventbus/eventbus_10_health_endpoint.md:42` | `docs/24_eventbus/eventbus_10_health_endpoint.md` | 2 | AC-2 | `tools/check_docs_consistency.py --domain eventbus` | Explicit in issue |
| REQ-003 | Required Changes ("inject a sweep failure after a grant expires ..."); gap at `tests/eventbus/test_eventbus_health.py:887-903`, `tests/eventbus/test_authz_generation_ttl.py:217-251` | `tests/eventbus/test_authz_generation_ttl.py` | 3 | AC-1, AC-3 | New failure-window/recovery tests in `tests/eventbus/test_authz_generation_ttl.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; tier gap in health tests | `tests/eventbus/test_eventbus_health.py` | 4 | AC-2, AC-3 | Extended tier assertions in `tests/eventbus/test_eventbus_health.py` | Confirmed by repository evidence |
| REQ-004 | Constraints ("No runtime authorization behavior may change before the approval is recorded") | `tests/eventbus/test_authz_generation_ttl.py` | 3 | AC-2 | `git diff scripts/` empty check in Phase 5 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-091833 -->
