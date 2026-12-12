## Goal
- Give every authenticated Git call exactly one audit record through the shared exactly-once guard, including an unexpected exception during dispatch and a failing post-snapshot, and set the completion-audit failure behavior for an applied Git write to the value the owner chose.

## Priority
Medium

## Scope
- **In-Scope**: one shared `AuditEmission` guard created at the start of `call_tool` and emitted from one `finally` path that covers every outcome; the unexpected-exception branch that today leaves the block before any record is written; the completion-audit failure policy for applied Git writes, decided as `applied_audit_failed` per the recommended option; the named Git test modules and the two documents in the Documentation Impact section.
- **Out-of-Scope**: the audit payload fields and the identity helpers, which are already implemented; the Audit Writer and the event contract; other servers' emission paths; the retired per-server wrapper, whose name is pinned by `tests/mcp_servers/test_no_legacy_audit_files.py` and is not reintroduced; `_sanitize_for_audit`, which stays as defense-in-depth because it is the layer that keeps a raw path out of the record before the single value-normalization authority sees it; that authority hashes only a value already in path or URL shape, which the masked output is not; outcome attribution and the per-tool evidence set, which the earlier attribution unit owns.
- **Dependencies**: the outcome value this Plan reports on a completion failure is the attributed one, and the condition codes it carries are registered by the completed policy-config-contract plan.
  - **Depends on**: `plans/20261211-075616_gitreview002_git-write-outcome-evidence.md` | phase 4 | the record and the response carry the outcome that plan's single attribution point decides; the `applied_audit_failed` reporting this Plan adds reads that same value.

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `31b542d65`.

- Corrected against the issue: `_audit_log_safe` no longer exists in the repository; the retired name is pinned by `tests/audit_store/test_removed_audit_names.py:23`, which fails if it reappears. The Git server emits through `_emit_audit_event()` at `scripts/mcp_servers/git/git_server.py:195-235`, called from 7 sites in `call_tool` (`scripts/mcp_servers/git/git_server.py:312,325,339,356,373,389,440`), so exactly-once is by construction of each branch, not by a guard. The issue's claim that exactly-once is not enforced structurally still holds.
- `Explicit in code`: `_emit_audit_event` no longer swallows silently — a refused append is the typed `AuditUnavailableError` and is reported through `count_and_report()` (`scripts/mcp_servers/git/git_server.py:230-235`), the shared counter the health endpoint publishes. What remains is that a completion-phase failure after an applied write still returns ordinary success to the caller, because the wrapper reports the count instead of the outcome, while file-write, file-delete, GitHub, and shell report `applied_audit_failed` on the structured field. The seven call sites are the six pre-dispatch rejection branches and the one post-snapshot completion branch, so only the completion branch can follow a landed write.
- `Explicit in code`: the dispatch `try` in `call_tool` (`scripts/mcp_servers/git/git_server.py:411-428`) catches only `WriteOutcomeError`, `GitPolicyError`, and `GitServiceError`; the record is appended inside the post-snapshot `with` block at `scripts/mcp_servers/git/git_server.py:440-456`, so an unexpected exception or a failing post-snapshot leaves the block before emission and writes no record. There is no `finally` path.
- `Explicit in code`: the shared guard `AuditEmission` in `scripts/mcp_servers/audit.py:223-300` already implements exactly-once — `emit()` appends once, warns and returns False on a second call, and raises the typed refusal for a bound-but-unreachable client. Every other server that audits at the call boundary uses it (`scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/web_search/web_search_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`); the Git server is the only one that does not.
- `Explicit in code`: `requested_target` is `_sanitize_for_audit(repo_path)` (`scripts/mcp_servers/git/git_server.py:180-192,350`), a partially masked path. The record value passes through `detail_value()` → `carry_value()` in `scripts/audit_store/events.py:267-296`, which carries path-shaped or URL-shaped strings as sha256 hex per the owner decision of 2026-12-04; corrected against the issue, the mask runs before that authority and its output (`***` or `***/<last two segments>`) does not start with `/`, so the persisted `requested_target` at the Git boundary is the masked text, not sha256 hex. The authority hashes a value only when a raw absolute-path-shaped or URL-shaped string reaches it, which is what `tests/mcp_servers/git/test_git_security_compliance.py:726` pins as "no raw path in any string value". The local redaction is the layer that keeps the raw path out; it is not a second hashing rule.
- Already done, unchanged by this Plan: `pre_condition`, `post_condition`, `requested_target`, and `canonical_target` are registered `mcp_tool_exec` detail keys; `path_identifier()` supplies the persisted target identity; every early-return branch already appends a `rejected` record.
- `Documentation only`: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:75` records git-mcp as report-through-the-counter, an approved per-server decision. Changing it to `applied_audit_failed` is an owner decision, recorded as UNK-01; this Plan proceeds with the recommended option.
- Consumer scan (`tools/scan_change_consumers.py --seed _emit_audit_event --seed AuditEmission --seed _sanitize_for_audit`): 533 candidates — 30 direct scripts, 14 direct tests, 6 direct docs, 239 patch-or-import, 142 adr-test citations, 101 testmon, 1 inventory. The largest test consumer is `tests/mcp_servers/git/test_git_security_compliance.py` with 112 candidates; `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` (81) is citation-only and not edited.

## Problem
A record can be missing for an unexpected failure or a failing post-snapshot; exactly-once depends on which branch handled the call; and an applied Git write whose completion record was refused reads as plain success, so the missing record cannot influence the retry decision.

## Reason for Change
Auditability of write calls should not depend on the branch that handled them, and a missing completion record after a write that landed should be the no-auto-retry outcome the vocabulary already defines. Medium: most branches are covered and no evidence of loss in normal operation was found.

## Implementation Intent
- Create one `AuditEmission` guard at the start of each authenticated call and emit from one `finally` path covering every outcome, including an unexpected exception; the seven per-branch calls collapse into that single guard, and no dispatch branch can return before the guard emits.
- Report a completion-phase append failure for an applied Git write as `applied_audit_failed` on the structured field, following the other write servers (the recommended option), while the shared counter continues to report the count; keep the guard's refusal reported rather than raised over an in-flight exception.
- Keep raw arguments, payload text, credentials, and remote URLs out of the record, and keep the single value-normalization authority as the hashing path; do not add a second normalization rule.
- Do not change the event contract, the closed vocabularies, the Audit Writer, or another server's emission path.

## Requirements
- `REQ-001`: one guard per authenticated call, created at the start and emitted from a single `finally` path; exactly-once is enforced structurally rather than by branch construction.
- `REQ-002`: every outcome emits exactly one record — success, every rejection branch, a write outcome, a policy error, a service error, an unexpected exception, and a failing post-snapshot.
- `REQ-003`: no dispatch branch can return before the guard emits.
- `REQ-004`: the completion-audit failure for an applied Git write reports `applied_audit_failed` as the other write servers do, with its response and retry consequences; the count is still reported through the shared counter.
- `REQ-005`: audit records contain no raw arguments, payload text, credentials, or remote URLs; the Git boundary's `requested_target` is the masked form the local redaction produces, and a raw path-shaped or URL-shaped value reaching the single normalization authority stays carried as sha256 hex.
- `REQ-006`: the event contract and the closed vocabularies are unchanged, and no other server's emission path changes.
- `REQ-007`: the documentation states the Git completion-audit failure policy the owner chose and the exactly-once guard at the Git call boundary.

## Implementation Target Files
**Freeze status**: Frozen (all rows Verified per Initial validation; no duplicates between
Implementation Target Files and Reference Files; no directory/glob/component/group/vague-phrase
rows; no citation issues or pending `--apply` wraps; recorded overlap by title only with the
completed policy-config-contract plan and with the sibling Git MCP plans — see Risks. Verified by
`uv run python tools/finalize_plan.py plans/20261211-082427_gitreview005_git-audit-exactly-once.md --stage post-freeze`.)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | Modify | Adopt the shared guard and emit from one `finally` path, add the unexpected-exception and failing-post-snapshot branches, and report `applied_audit_failed` for an applied write whose completion record was refused | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, AC-1, AC-2, AC-3, AC-4 | 7 `_emit_audit_event` call sites in `call_tool` at `scripts/mcp_servers/git/git_server.py:312,325,339,356,373,389,440`; the dispatch `try` at `scripts/mcp_servers/git/git_server.py:411-428` catches only the three Git exceptions and has no `finally` | `tests/mcp_servers/git/test_mcp_git.py` | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | State the Git completion-audit failure policy the owner chose, replacing the best-effort-and-counted statement, and name the exactly-once guard at the Git boundary | `REQ-004`, `REQ-007`, AC-4, AC-7 | The audit-write failure policy paragraph at `:75` records git-mcp as report-through-the-counter | `tools/check_docs_quality.py` | Verified |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | State that every authenticated Git call emits exactly one record through the guard, including an unexpected exception | `REQ-007`, AC-7 | The Git document's audit section at `docs/22_mcp/mcp_04_05_git.md:129` states that a disabled-tool or schema-validation rejection is not audited, which the code contradicts: `call_tool` appends a `rejected` record for both at `scripts/mcp_servers/git/git_server.py:312,325`. This row replaces that sentence; the sibling tests-docs-sync plan reconciles the same file afterwards | `tools/check_docs_quality.py` | Verified |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify | Branch tests for every rejection and exception path, including an unexpected exception and a failing post-snapshot, asserting one record per authenticated call | `REQ-002`, `REQ-003`, `REQ-004`, AC-2, AC-3, AC-4 | The module exercises the call boundary but asserts no second-emission or unexpected-exception case | this row | Verified |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | Keep the 112-candidate compliance surface aligned with the guard, and assert no raw arguments, payload text, credentials, or remote URLs enter the record | `REQ-005`, AC-5 | The largest consumer of the emission surface in the scan; `test_audit_records_no_raw_requested_path` at `tests/mcp_servers/git/test_git_security_compliance.py:726` and `test_rejected_call_audits_session_and_request_in_order` at `:782` assert record content, and the REQ-009 real-audit cases at `:2477` and `:2537` assert one record per live call. The live write cases in `TestLiveCallToolAuthorization` at `:1087` assert only the response shape, so the record-content assertion for a write call is what this row adds | this row | Verified |
| `tests/mcp_servers/test_audit_redaction.py` | Modify | Add the Git boundary case asserting the persisted `requested_target` is the masked form from `_sanitize_for_audit` with no raw path segment, and that a raw absolute-path-shaped value reaching the single normalization authority is carried as sha256 hex | `REQ-005`, AC-5 | `:123,142,172` already pin token-shaped and URL-shaped redaction for other consumers, and `TestPathIdentifier` at `tests/mcp_servers/test_audit_redaction.py:181` pins the hash branch for the MDQ helper, not the Git boundary | this row | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-file discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/audit.py` | `AuditEmission`, `build_event()`, `append_event()`, and `count_and_report()`; the guard is adopted as it exists, so this file is not modified | `REQ-001`, `REQ-004` |
| `scripts/audit_store/events.py` | The event contract, the details allow list, and `detail_value()` with `carry_value()`, the single value-normalization authority that already hashes path-shaped values | `REQ-005`, `REQ-006` |
| `scripts/shared/error_codes.py` | `audit_unavailable` is already a registered code at `:93`; the guard's refusal reports it without registering anything new | `REQ-004` |
| `scripts/shared/write_outcome.py` | `applied_audit_failed` is already a vocabulary member and a `NO_AUTO_RETRY_OUTCOMES` member; unchanged | `REQ-004`, `REQ-006` |
| `scripts/mcp_servers/git/repository_state.py` | The serialized state the record carries; read to confirm no change is needed for the guard path | `REQ-002` |
| `tests/audit_store/test_removed_audit_names.py` | Pins the retired `_audit_log_safe` name, so the guard adoption must not reintroduce the wrapper | `REQ-001` |
| `tests/mcp_servers/cicd/test_cicd_audit.py` | The reference pattern for a guard emitted from `finally` across every path, which the Git tests follow | `REQ-002` |
| `tests/mcp_servers/shell/test_shell_audit_emission.py` | The reference pattern for reporting a refused append through the structured outcome | `REQ-004` |
| `docs/41_db/db_10_audit_store.md` | The audit store task-scope reference named by `docs/00_index.md`; read to confirm the record shape stays the contract | `REQ-006` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): one guard per authenticated Git call emits exactly one record, and a second emission is refused by the guard rather than by branch construction.
- `AC-2` (`REQ-002`): every branch — success, disabled tool, validation error, execution-context error, path resolution, containment, pre-snapshot, write outcome, policy error, service error, unexpected exception, and a failing post-snapshot — produces exactly one record.
- `AC-3` (`REQ-003`): no dispatch branch returns before the guard emits.
- `AC-4` (`REQ-004`): an applied Git write whose completion record cannot be written reports `applied_audit_failed`, is tested, and stays non-retryable through the existing no-auto-retry membership.
- `AC-5` (`REQ-005`): no raw argument, payload text, credential, or remote URL appears in a record; the Git boundary's path-shaped `requested_target` reaches the store in the masked form with no raw segment, and a raw absolute-path-shaped or URL-shaped value reaching the single normalization authority is stored as sha256 hex.
- `AC-6` (`REQ-006`): the event contract, the closed vocabularies, and every other server's emission path are unchanged.
- `AC-7` (`REQ-007`): the two documents state the chosen policy and the guard, and the docs checks pass.

## Tests
- `REQ-001`, `REQ-002`, `REQ-003`: `tests/mcp_servers/git/test_mcp_git.py` — one record per authenticated call for every rejection and exception branch, plus a case that forces the post-snapshot and the dispatch to raise an unexpected exception, and a second-emission case asserting the guard refuses and warns.
- `REQ-004`: `tests/mcp_servers/git/test_mcp_git.py` — a refused completion append for an applied write reports `applied_audit_failed` and the count still increments.
- `REQ-005`: `tests/mcp_servers/test_audit_redaction.py` adds the Git boundary case for the masked `requested_target` form; `tests/mcp_servers/git/test_git_security_compliance.py` asserts the record content for live calls through the boundary.
- `REQ-006`: `tests/audit_store/test_removed_audit_names.py` and the existing contract pins pass unchanged.
- Full validation per `rules/toolchain.md`, including the `repo_scan` docs checker for the changed docs rows and the diff-cover gate on the changed lines.

## Documentation Impact
Yes. The task mapping in `docs/00_index.md` "Document References by Task" names the MCP domain guide and `22_mcp/mcp_01_system_overview.md` for the server spec, and `41_db/db_10_audit_store.md` for the audit store. `REQ-004` and `REQ-007` drive `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (the audit-write failure policy paragraph) and `docs/22_mcp/mcp_04_05_git.md` (exactly-once at the Git boundary). Documentation is current-specification-only English.

## Assumptions
- The completion-audit failure policy follows the other write servers and reports `applied_audit_failed` (UNK-01, the recommended option), because an applied write with a missing record should not read as plain success; the existing approved best-effort-and-counted decision is the alternative and stays recorded until the owner confirms.
- `_sanitize_for_audit` is acceptable as a second redaction layer (UNK-02, proceeding with the recommended option): it runs before the single normalization authority, whose `carry_value()` matches `^/` or a URL scheme, so the masked output is carried as text and the persisted `requested_target` is the masked form rather than a hash. Keep the local redaction and assert the persisted masked form plus the hash branch for a raw path-shaped value.
- The guard's refused append is reported rather than raised over an in-flight exception, following the docstring of `AuditEmission`; the counter continues to report the count, so the health response keeps publishing `audit_failure_count`.
- `scripts/mcp_servers/git/repository_state.py` needs no change: the serialized state already satisfies the record shape, so it stays a reference row.
- The response shape for `applied_audit_failed` at the Git boundary follows the write servers' structured field rather than a new response field.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The completion-audit failure policy for applied Git writes | Confirmed by the owner on 20261212; the recorded decision was the per-server best-effort-and-counted policy, and changing it required owner approval per the issue's own instruction | Recommendation accepted: follow the other write servers and report `applied_audit_failed`, because the member is already in `NO_AUTO_RETRY_OUTCOMES` and a missing record after a landed write should not read as success; implemented in `scripts/mcp_servers/git/git_server.py` and stated in the docs row | no |
| UNK-02 | Whether `_sanitize_for_audit` is acceptable for `requested_target` or a hash is required | Confirmed by the owner on 20261212; no recorded decision re-decided it in this batch. Measured at HEAD `31b542d65`: `carry_value()` matches `^/` or a URL scheme and the mask output (`***`, `***/<two segments>`) matches neither, so the persisted `requested_target` at the Git boundary is masked text, not sha256 hex | Recommendation accepted: acceptable as defense-in-depth, since the mask is what keeps the raw path out; kept, and both forms are asserted in `tests/mcp_servers/test_audit_redaction.py` | no |
| UNK-03 | Whether the Git boundary must propagate the guard's refusal or report it | Confirmed by the owner on 20261212; the guard's contract says a handler emitting from `finally` must report without raising over an in-flight exception, and the other write servers differ | Recommendation accepted: report it on the structured outcome as shell and file-write do, keeping the health counter, so the call never fails over an audit-only failure after the write landed; implemented in `scripts/mcp_servers/git/git_server.py` | no |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | Modify | 0 importers; the HTTP call boundary for all ten Git tools, 7 emission sites collapsing into one guard | 6 | 2 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Audit-write policy paragraph read by the docs checker and every server document that cites the outcome table | 17 | 2 | None |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Git task mapping and docs checker surface | 7 | 2 | None |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify | Call-boundary response and audit surface, shared with sibling Git MCP plans | 3 | 2 | None |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | 112-candidate compliance surface with live write cases | 4 | 2 | None |
| `tests/mcp_servers/test_audit_redaction.py` | Modify | Redaction pins for every audit consumer | 3 | 1 | None |

## Design
- Architecture: the Git call boundary adopts the existing shared guard rather than a Git-specific one. One `AuditEmission` is created after the request context is extracted, and every outcome path emits through the single `finally` block; the seven per-branch calls become argument assembly for that one guard. The guard is not modified: `scripts/mcp_servers/audit.py` already enforces exactly-once and raises the typed refusal, and the retired per-server wrapper stays retired per `tests/audit_store/test_removed_audit_names.py`.
- Completion-failure mapping (UNK-01, proceeding with the recommended option): when the guard's append is refused after the write already landed, the boundary reports `applied_audit_failed` on the structured outcome and keeps the count reported through `count_and_report()`; the refusal is reported, not raised over an in-flight exception, so an audit-only failure never fails a call whose effect is already visible to the caller. The value is already a `NO_AUTO_RETRY_OUTCOMES` member, so the retry consequence follows without a policy change.
- Redaction: no second normalization rule is added. `detail_value()` and `carry_value()` in `scripts/audit_store/events.py` remain the single authority, and `_sanitize_for_audit` stays as the layer that keeps a raw path out of the value before it reaches that authority; the tests assert the persisted form the boundary actually produces, the masked text for `requested_target` and the hash branch for a raw path-shaped value.
- Predictable fallout check: `uv run python tools/check_module_size.py` reports every `scripts/` module at most 32768 B, and the largest target row is `git_server.py` at 21,131 B, so the guard, the `finally` path, and the unexpected-exception branch must keep the module under its ceiling. `tools/check_skill_size.py` does not cover `docs/`, `plans/`, or `tools/`; `tools/check_docs_quality.py` has no size limit. No pinned value changes: the retired-name pin and the details allow list are read, not edited.
- Validation quality baseline: radon per target file — `git_server.py` A (3.31, 16 blocks); the guard adoption should not push the call boundary above grade A, since collapsing seven branches into one emission reduces the branch count that produced the current average. Bandit over `scripts/mcp_servers/audit.py` reports 0 findings, and over `scripts/mcp_servers/git/` reports 5 findings, all severity low, in the subprocess and path-handling patterns this Plan preserves. The baseline full-suite run reported 6 failed / 19110 passed, none in the Git package or the audit-store modules; CI's coverage gate is `diff-cover --fail-under=90` per `rules/toolchain.md` section 7.
- Architecture graph facts (grimp): `mcp_servers.audit` fan-in 11, fan-out 0 — the shared consumer surface every auditing server reads; `audit_store.events` fan-in 12, fan-out 0; `mcp_servers.git.git_server` fan-in 0, fan-out 12; `mcp_servers.git.repository_state` fan-in 6, fan-out 0. Adopting the guard adds an import from the Git boundary to the already-leaf audit module, which cannot create a cycle. Cycle enumeration is unavailable in the installed grimp version and `lint-imports` is not installed. Missing tooling for this Path B pass: `pyan3`, `lint-imports`, `universal-ctags`, `git-fame`, `semgrep`.
- Operational dependency inspection: `git-mcp` is a mandatory component in `registry/manifests/component_mandatoriness.yaml` (fail-closed safety role, port 8014), and its `/health` publishes `audit_failure_count`, which this Plan keeps publishing; no new connection, credential, or remote surface is opened; `pip-audit` advisories recorded in the completed policy-config-contract plan are unchanged; `deploy.sh` rsyncs `scripts/` wholesale, so no new copy line is needed.
- Historical evidence: the retired `_audit_log_safe` wrapper counted failures in a private counter, which is what the shared `count_and_report()` replaced; the plan that made the wrapper stop swallowing is the reason the issue's citation is now stale. The exactly-once guard was introduced for the auditing servers that emit at the call boundary, and Git is the remaining one that does not use it.
- Persisted schema: `rules/persisted-schema-change.md` does not apply — no DDL, schema version, or migration step changes; the audit event contract, the details allow list, and the append-only store shape are unchanged.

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

1. **Phase 1: Exactly-once guard**
   - [ ] Create one `AuditEmission` at the start of the authenticated call and emit from a single `finally` path, replacing the seven per-branch calls (REQ-001, REQ-003; `scripts/mcp_servers/git/git_server.py`)
   - [ ] Add the unexpected-exception and failing-post-snapshot branches so no path leaves the block before emission (REQ-002; `scripts/mcp_servers/git/git_server.py`)
2. **Phase 2: Completion-audit failure policy**
   - [ ] Report `applied_audit_failed` for an applied write whose completion append was refused, keeping the count reported through `count_and_report()` (REQ-004; `scripts/mcp_servers/git/git_server.py`)
3. **Phase 3: Documentation**
   - [ ] State the chosen completion-audit failure policy and the guard at the Git boundary (REQ-004, REQ-007; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`)
   - [ ] State that every authenticated Git call emits exactly one record through the guard (REQ-007; `docs/22_mcp/mcp_04_05_git.md`)
4. **Phase 4: Tests**
   - [ ] Branch tests for every rejection and exception path, including an unexpected exception, a failing post-snapshot, and a refused second emission (REQ-002, REQ-003, REQ-004, AC-2, AC-3, AC-4; `tests/mcp_servers/git/test_mcp_git.py`)
   - [ ] Record-content assertions that no raw argument, payload text, credential, or remote URL enters the record (REQ-005, AC-5; `tests/mcp_servers/git/test_git_security_compliance.py`)
   - [ ] Git boundary case asserting the persisted `requested_target` is the masked form with no raw path segment, and that a raw absolute-path-shaped value reaching the normalization authority is stored as sha256 hex (REQ-005, AC-5; `tests/mcp_servers/test_audit_redaction.py`)
5. **Phase 5: Deployment and verification**
   - [ ] Run the full validation sequence, including the `repo_scan` docs checker for the changed docs rows and the diff-cover gate; confirm `scripts/` is covered by the existing `deploy.sh` rsync with no new copy line (all requirements; `scripts/mcp_servers/git/git_server.py`)

### Release units
**Unit**: guard and branch tests | **Phases**: 1, 4 | **Reason**: the guard changes the emission shape that the existing per-branch assertions read, so the call-boundary tests cannot pass until the branch cases land in the same unit.
**Unit**: completion-failure policy | **Phases**: 2, 3, 4 | **Reason**: the documented policy, the reported outcome, and the test that forces a refused append describe one decision; validating the code without the document and the test leaves the choice unproven.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | Integration | `uv run pytest tests/mcp_servers/git/test_mcp_git.py` | One record per authenticated call for every branch, including an unexpected exception and a failing post-snapshot; a second emission is refused by the guard |
| `scripts/mcp_servers/git/git_server.py` | Integration | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py` | Record content stays free of raw arguments, payload text, credentials, and remote URLs |
| `tests/mcp_servers/test_audit_redaction.py` | Unit | `uv run pytest tests/mcp_servers/test_audit_redaction.py` | The Git boundary stores the masked `requested_target` form with no raw path segment, and a raw absolute-path-shaped value reaching the normalization authority is stored as sha256 hex |
| `tests/audit_store/test_removed_audit_names.py` | Regression | `uv run pytest tests/audit_store/test_removed_audit_names.py` | Passes unchanged: the retired wrapper name is not reintroduced |
| `docs/` rows | Checker | `uv run python tools/run_validation_gates.py` | Markdown, link, and generated-reference checks pass; the audit-write policy paragraph names the chosen Git policy |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` then `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` plus the `repo_scan` docs checker | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Risks
- **Risk**: emitting from `finally` changes the response for branches that currently return before the record is written, so callers that read the record count as the source of truth see different values → **Mitigation**: this is the intended behavior; the branch tests cover every path, and the counter continues to report refusals.
- **Risk**: reporting `applied_audit_failed` changes the outcome operators see for a Git write whose audit append failed, and that member is non-retryable, so such calls stop being retried automatically → **Mitigation**: the value follows the other write servers' approved policy; the owner decision (UNK-01) is recorded in the Blocker Log, and the docs row states the consequence.
- **Risk**: the guard raises the typed refusal, and a handler that emits from `finally` must not raise over an in-flight exception → **Mitigation**: the boundary reports the refusal rather than propagating it, following the guard's documented contract, and the test that forces a refused append asserts the reported outcome.
- **Risk**: overlap with the sibling Git MCP plans on `scripts/mcp_servers/git/git_server.py`, `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, and `docs/22_mcp/mcp_04_05_git.md` (recorded by `tools/check_plan_target_overlaps.py` at freeze time) → **Mitigation**: this Plan runs after the attribution unit in the batch order and re-reads each file before editing; it adds no change to the guard, the event contract, or the details allow list that the earlier plans own.
- **Risk**: the seven emission sites collapse into one, so a value that only one branch assembled today could be lost → **Mitigation**: the branch tests assert the record content per branch, and the condition, target, and outcome values are assembled from the same variables the branches already compute.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: exactly-once guard | Completed | 20261211-113033 | 20261212 | Procedure row 01 executed; guard built at call entry, single `finally` emission, catch-all unexpected-exception and failing-post-snapshot paths. Branch tests in `tests/mcp_servers/git/test_mcp_git.py` (`TestCallToolAuditBranches`, 13 branch cases plus the second-emission refusal case). |
| 2 | Phase 2: completion-audit failure policy | Completed | 20261211-113033 | 20261212 | Procedure row 01 carries this phase; `applied_audit_failed` reported on the structured field for a landed write whose completion append was refused, with `audit_unavailable` as the reported code and the count still reported through `count_and_report()`. Confirmed with the owner (UNK-01, 20261212). |
| 3 | Phase 3: documentation | Completed | 20261211-113033 | 20261212 | Procedure rows 02 and 03 executed; the exactly-once list names git-mcp and the guard, the policy paragraph states the completion-failure reporting, and the Git document's audited-call sentence is replaced. Docs checkers pass on both files. |
| 4 | Phase 4: tests | Completed | 20261211-113033 | 20261212 | Procedure rows 05 and 06 executed; the branch tests for `tests/mcp_servers/git/test_mcp_git.py` are the companion of procedure row 01, which carries the frozen table's row 4 as its single companion, so no standalone procedure document exists for it. |
| 5 | Phase 5: deployment and verification | Completed | 20261212 | 20261212 | Full validation sequence passes: ruff, mypy, lint-imports, bandit (low only), pre-commit, cited-ADR tests, test-taxonomy, module-size. Full suite 22 failed against the 21-line baseline — the extra one is a load-flaky `tests/audit_store/test_writer_server.py::TestQueueAndThreading::test_only_the_worker_thread_touches_the_store` that passes serially and is not baselined; the `repo_scan` run shows only the baselined failure. diff-cover 100% on changed lines. `scripts/` is covered by `deploy/deploy.sh`'s existing `scripts/` rsync with no new copy line, and no new `config/*.toml` was introduced. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | Completion-audit failure policy proceeds with the recommended `applied_audit_failed` pending owner confirmation (UNK-01) | yes | 20261212 |
| 4 | `requested_target` redaction form pending confirmation; proceeding with the defense-in-depth reading (UNK-02) | yes | 20261212 |
| 1 | Guard refusal reported rather than raised over an in-flight exception (UNK-03) | yes | 20261212 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-111758_01_scripts_mcp_servers_git_git_server.py.md | 1,2,5 | Procedure | Completed | — | — |
| implementations/20261211-111758_02_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-111758_03_docs_22_mcp_mcp_04_05_git.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-111758_05_tests_mcp_servers_git_test_git_security_compliance.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261211-111758_06_tests_mcp_servers_test_audit_redaction.py.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261207-121309_gitreview005_git-audit-exactly-once.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-082427
- **Evidence revision**: 31b542d65cfc4f021b667d1451c7c086e1b797d8
- **Related target files**: `scripts/mcp_servers/git/git_server.py`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_04_05_git.md`, `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/test_audit_redaction.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background bullet on the seven emission sites and the unused guard | `scripts/mcp_servers/git/git_server.py` | 1 | AC-1 | `tests/mcp_servers/git/test_mcp_git.py` | Confirmed by repository evidence |
| REQ-001 | Background correction on the retired wrapper name pin | `tests/audit_store/test_removed_audit_names.py` | 5 | AC-6 | `tests/audit_store/test_removed_audit_names.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes bullet on the unexpected-exception branch | `scripts/mcp_servers/git/git_server.py` | 1 | AC-2 | `tests/mcp_servers/git/test_mcp_git.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes bullet on one record per authenticated call | `tests/mcp_servers/git/test_mcp_git.py` | 4 | AC-2 | this row | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria bullet on no branch returning before emission | `scripts/mcp_servers/git/git_server.py` | 1 | AC-3 | `tests/mcp_servers/git/test_mcp_git.py` | Confirmed by repository evidence |
| REQ-004 | Unresolved Questions bullet on the completion-audit failure policy | `scripts/mcp_servers/git/git_server.py` | 2 | AC-4 | `tests/mcp_servers/git/test_mcp_git.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact bullet on the git-mcp audit-write policy | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 3 | AC-7 | `tools/check_docs_quality.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes bullet on record content | `tests/mcp_servers/git/test_git_security_compliance.py` | 4 | AC-5 | this row | Confirmed by repository evidence |
| REQ-005 | Background bullet on `requested_target` and the normalization authority | `tests/mcp_servers/test_audit_redaction.py` | 4 | AC-5 | this row | Confirmed by repository evidence |
| REQ-006 | Constraints bullet on the event contract and other servers | `docs/22_mcp/mcp_04_05_git.md` | 3 | AC-6 | `tools/check_docs_quality.py` | Confirmed by repository evidence |
| REQ-007 | Documentation Impact bullet on the Git boundary statement | `docs/22_mcp/mcp_04_05_git.md` | 3 | AC-7 | `tools/check_docs_quality.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-111758 -->
