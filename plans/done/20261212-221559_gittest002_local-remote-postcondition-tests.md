## Goal
- Rebuild the three concrete-repository cases in `tests/mcp_servers/git/test_git_write_postconditions.py` so the Stage 7 postcondition evidence is proven without patching out the remote-authorization gate, add exactly one passing case that composes the unpatched gate with a real repository and an accepted-form remote URL, and stop the fixture from declaring a refused remote form as an allowed remote.

## Priority
Medium

## Scope
- **In-Scope**: rebuild `test_passes_without_conflicts`, `test_passes_when_the_remote_ref_equals_local_head`, and `test_timeout_path_releases_the_handle` in `tests/mcp_servers/git/test_git_write_postconditions.py` per shapes (a)/(b) of the Issue; delete the three `patch("mcp_servers.git.format_output._authorize_remote")` sites and rewrite the two rationale comments; change `_config` so no refused remote form is written into `allowed_remote_urls`; add exactly one new passing composition case that names its owning module; record the before/after census and the ownership handover in this Plan.
- **Out-of-Scope**: production code under `scripts/mcp_servers/git/` (mutation checks only edit `scripts/mcp_servers/git/format_output.py` temporarily and revert it via `git checkout`); the accepted-remote-form policy recorded at `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md:99`; `tests/mcp_servers/git/test_format_output.py` as a modification target (composition case placement resolves to the target module, see UNK-03); the other `[DENIED]`-pin migrations already landed from the gitreview006 sibling procedures; `tests/mcp_servers/git/test_git_security.py` and `tests/mcp_servers/git/test_git_approval_independence.py`, owned by the already-landed gittest001 cycle; reopening or re-freezing the archived gitreview002 and gitreview003 Plans; `tools/known_test_failures_baseline.txt` as a modification target (no entry is added or removed by this Plan).
- **Dependencies**: N/A: none. Every Dependency the Issue names was closed before this Plan was created: the Pending sibling procedure on the same module landed (`c9e4b424f` / `62ca1c1a4`, module now holds 22 passing cases and the three guard patches shifted to `:277,:335,:521`), the sibling gittest001 Issue completed through its own Plan, and the two completed Plans whose cases this Plan takes over remain archived and closed.
  - **Depends on**: N/A: no open Plan or Issue dependency.

## Background
- `e1190b048` replaced raw-string allowlist membership with canonical-identity comparison. `_ACCEPTED_REMOTE_SCHEMES` (`scripts/mcp_servers/git/format_output.py:54`) admits `https` and `ssh` only, so a schemeless local path yields identity `None` and `_authorize_remote` (`scripts/mcp_servers/git/format_output.py:281`) raises `remote_not_allowed`; the gate is called at `scripts/mcp_servers/git/format_output.py:393` (`format_pull`) and `:438` (`format_push`) before any mutating call. Explicit in code, re-verified at HEAD `3d4600774`.
- The accepted-forms decision is recorded: `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md:99` states a `file://` URL and a schemeless local path are refused at authorization and that an entry in a refused form never matches; `docs/22_mcp/mcp_04_05_git.md:130` records `remote_not_allowed` as covering "its form is not one of the accepted forms". Documentation and code agree (checked in Step 2).
- `f1a36ca17` made the three concrete-repository cases pass by wrapping them in `patch("mcp_servers.git.format_output._authorize_remote")`; the rationale exists only in test comments (`:274-276`, `:331-334`, `:515-516`). No Plan, procedure, or `docs/` page records that decision. Operationally observed (checked in Step 2).
- Measured at HEAD `3d4600774` (the Issue measured at `196bf584a`): `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py -q` reports 22 passed / 0 failed; `uv run pytest tests/mcp_servers/git/ -q -p no:randomly` reports 580 passed / 0 failed (after the gittest001 landing); `tools/known_test_failures_baseline.txt` holds 0 entries for this module (`grep -c`), and `grep -n "_authorize_remote"` finds exactly 3 patch sites at `tests/mcp_servers/git/test_git_write_postconditions.py:277,:335,:521`. Operationally observed (checked in Step 2).

## Problem
- The module's only cases that run against real Git objects never exercise the authorization gate that guards those mutations: three cases neutralize it with `patch(...)` (`:277,:335,:521` at HEAD `3d4600774`). Deleting the gate call at `scripts/mcp_servers/git/format_output.py:393` or `:438` would leave this module green. Confirmed by repository evidence.
- The fixture contradicts the shipped policy: `origin_remote` (`:74-79`) registers a local bare repository as `origin`, and `_config` (`:82-88`, entry at `:87`) puts that path in `allowed_remote_urls` — an entry that can never authorize anything under the current policy. Confirmed by repository evidence.
- The two halves are each covered, never together: `tests/mcp_servers/git/test_format_output.py` runs the gate for real but mocks the repository (64 passing cases at HEAD `3d4600774`), and `tests/mcp_servers/git/test_git_security_compliance.py` `TestRemoteAuthorizationViaHTTP` (`:2741` at HEAD `3d4600774`; the Issue's `:2482` is stale) proves refusals through the HTTP route. No passing case composes an accepted-form remote with a real repository and the Stage 7 evidence check. Confirmed by repository evidence.
- Adversarial finding: `test_pull_raises_when_the_merge_conflicts` (`tests/mcp_servers/git/test_git_write_postconditions.py:313`) already passes vacuously today — it calls `format_pull` with the local-path remote in `allowed_remote_urls`, so the gate raises `GitPolicyError` (`scripts/mcp_servers/git/errors.py:62` subclasses `GitServiceError` at `:58`) and `pytest.raises(GitServiceError)` is satisfied by the refusal, not by the conflicted merge (checked in Step 2). Its rebuild is not a Required Change of the Issue; it is recorded as UNK-04.

## Reason for Change
- The Stage 7 write-outcome contract was delivered by the completed gitreview002 row and the reconciliation behavior by gitreview003; this module is the regression guard for both, and a guard that patches out the gate cannot detect a gate regression on the paths it guards. Explicit in issue.
- The neutralization was decided inside a test commit with no owner-facing record; this Plan records the accepted split and replaces the fixture arrangement the production policy refuses. Explicit in issue.
- Nothing is red: the exposure is coverage of a security-relevant call site. Explicit in issue.

## Implementation Intent
- Keep the policy where the decision put it: `https` and `ssh` stay the only accepted remote forms; no case may pass by widening `_ACCEPTED_REMOTE_SCHEMES` or by adding a production seam. Confirmed by repository evidence.
- Owner-approved shape (UNK-01 resolved per the Issue's recommendation and the standing instruction to take recommended options): shape (a) — drive the real local Git operation through the snapshot's repository, never entering the gate — for `test_passes_without_conflicts` and `test_passes_when_the_remote_ref_equals_local_head`; shape (b) — keep `format_pull`/`format_push` and let the real gate authorize an accepted-form URL registered on a real repository, mocking only the mutating Git CLI call and the remote-ref query — for exactly one new composition case. Derived from confirmed evidence.
- Stop declaring a refused form as allowed: `_config` must not put the local bare-remote path in `allowed_remote_urls`; the fixture keeps using a local repository with no network access. Explicit in issue.
- Assert condition codes and outcomes, never message text, in every rebuilt case. Explicit in issue.

## Requirements
- `REQ-001`: Rebuild `test_passes_without_conflicts` (`tests/mcp_servers/git/test_git_write_postconditions.py:268`) in shape (a): the clean-pull postcondition is proven through a real local pull driven on the snapshot's repository (`_reconcile_pull` reads local pre/post facts only, `scripts/mcp_servers/git/repository_state.py:544-545`), with no guard patch and the same `result.ok` and fresh-post-state assertions.
- `REQ-002`: Rebuild `test_passes_when_the_remote_ref_equals_local_head` (`tests/mcp_servers/git/test_git_write_postconditions.py:326`) in shape (a): a real local push through the snapshot's repository, asserting the captured remote-ref evidence the push postcondition reads (`_reconcile_push`, `scripts/mcp_servers/git/repository_state.py:591-645`, queries `git ls-remote` against the local bare remote — already proven offline by `test_fails_when_the_remote_ref_differs_from_local_head`).
- `REQ-003`: Rebuild `test_timeout_path_releases_the_handle` (`tests/mcp_servers/git/test_git_write_postconditions.py:492`) so the deadline path reaches the pipeline with an operation the local policy allows — the case's `origin` remote is registered in an accepted form whose identity is an exact entry in `allowed_remote_urls`, the mocked `subprocess.Popen`/`os.killpg` stand-ins stay, the gate patch is removed, and the pre-operation handle-release, `killpg`, outcome, and condition assertions are preserved.
- `REQ-004`: Change `_config` (`tests/mcp_servers/git/test_git_write_postconditions.py:82-88`) so `allowed_remote_urls` contains no refused remote form; cases that never enter the gate pass an empty list (`scripts/mcp_servers/git/git_models.py:149` defaults it to `[]`).
- `REQ-005`: Delete the guard patches at `tests/mcp_servers/git/test_git_write_postconditions.py:277,:335,:521` and rewrite the rationale comments at `:274-276`, `:331-334`, `:515-516` to name where authorization coverage lives (`tests/mcp_servers/git/test_format_output.py` for gate unit semantics, the new composition case here for gate wiring on real repositories).
- `REQ-006`: Add exactly one passing composition case in `tests/mcp_servers/git/test_git_write_postconditions.py` that composes the unpatched `_authorize_remote` gate with a real repository and an accepted-form remote URL (`https://` on a host under the RFC 2606 reserved `.invalid` TLD, registered on the real repository so the gate reads it from repository configuration): an authorized pull leg and an authorized push leg run through the full pipeline with only `scripts/mcp_servers/git/format_output.py`'s `subprocess.Popen` mocked and, for the push leg, `mcp_servers.git.repository_state.query_remote_ref_shas` patched at its defining module; unauthorized accepted-form legs for pull and push assert the `remote_not_allowed` condition code and that no mocked mutating call ran. The case fails when the gate call at `scripts/mcp_servers/git/format_output.py:393` or `:438` is temporarily removed (AC-4).
- `REQ-007`: Record in this Plan the module-ownership split (no rule asserted by both modules), the ownership handover of the three concrete-repository cases from the completed gitreview002 procedure, and the before/after census in `Execution Status`.

## Implementation Target Files
**Freeze status**: Frozen
Frozen at: 2026-12-12

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Modify | Rebuild the three concrete-repository cases without the guard patch, delete the patches at `:277,:335,:521`, rewrite the rationale comments at `:274-276,:331-334,:515-516`, stop `_config` (`:82-88`) writing the local bare-remote path into `allowed_remote_urls`, and add the one composition case | REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007; AC-1, AC-2, AC-3, AC-4, AC-5, AC-6 | 3 patch sites at `:277,:335,:521` and the `_config` entry at `:87` confirmed by `grep -n` at HEAD `3d4600774`; the module is 22 passed / 0 failed and the directory is 580 passed / 0 failed (checked in Step 2) | this row | Verified |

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
| `scripts/mcp_servers/git/format_output.py` | Gate definition `_authorize_remote` (`:281`), call sites (`:393`, `:438`), `_ACCEPTED_REMOTE_SCHEMES` (`:54`), and the mock seams `_run_git_write`/`_fast_forward_ancestor` (`:306-377`); read-only except the AC-4 mutation check, which comments out a gate call and is reverted with `git checkout` | REQ-006 |
| `scripts/mcp_servers/git/repository_state.py` | `reconcile_write` (`:522`), the remote-query-free pull branch (`:544-545`), the push branch with the bounded `ls-remote` query (`:591-645`), and `query_remote_ref_shas` (`:491`), the patch target for the composition case's push leg | REQ-002, REQ-006 |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Pipeline semantics the rebuilt cases drive: `requested_remote` plumbing, Stage 6 timeout reconciliation under the lock, Stage 7 verdict wiring | REQ-003, REQ-006 |
| `scripts/mcp_servers/git/errors.py` | `GitServiceError` (`:58`), `GitPolicyError` subclassing it (`:62`), and `GitWriteTimeout` (`:122`): the assertion shapes the rebuilt cases read | REQ-001, REQ-003, REQ-006 |
| `scripts/mcp_servers/git/git_models.py` | `GitConfig.allowed_remote_urls` default (`:149`): the rebuilt `_config` passes the empty or accepted-form list explicitly | REQ-004 |
| `tests/mcp_servers/git/test_format_output.py` | The module that owns gate unit semantics (64 passing cases at HEAD `3d4600774`); it is the regression guard and must stay green | REQ-005, REQ-007 |
| `tests/mcp_servers/git/test_git_security_compliance.py` | `TestRemoteAuthorizationViaHTTP` (`:2741` at HEAD `3d4600774`): refusal-side authorization coverage outside the target module | REQ-007 |
| `docs/22_mcp/mcp_04_05_git.md` | The `remote_not_allowed` row (`:130`) and the Stage 7 per-tool evidence paragraph (which cites seven preserved failing-case names of the target module) must be re-verified against the rebuilt cases; no edit is expected | Documentation Impact |
| `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` | The accepted-forms decision (`:99`) that fixes the policy boundary this Plan must not widen | Assumption |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002, REQ-003, REQ-005): `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py` reports 0 failed (baseline at HEAD `3d4600774`: 22 passed), and `grep -c "format_output._authorize_remote" tests/mcp_servers/git/test_git_write_postconditions.py` reports 0 (baseline at HEAD `3d4600774`: 3).
- `AC-2` (REQ-004): no fixture or case writes a refused remote form into `allowed_remote_urls`; `_config` at `:87` today does.
- `AC-3` (REQ-001, REQ-002, REQ-003): each postcondition fact is still proven by a named passing test: a clean pull passes its postcondition, a push whose remote ref equals local HEAD passes its postcondition, and the pre-operation handle is released on the timeout path.
- `AC-4` (REQ-006): the one new passing case composes the unpatched `_authorize_remote` gate with a real repository and an accepted-form remote URL, and it fails when the gate call at `scripts/mcp_servers/git/format_output.py:393` or `:438` is temporarily removed.
- `AC-5` (REQ-007): this Plan names the module owning authorized-remote formatter coverage (`tests/mcp_servers/git/test_format_output.py`: gate unit semantics on a mocked repository) and states that no rule is asserted by both modules (the composition case here asserts gate wiring plus Stage 7 composition on real repositories, not the identity-comparison semantics).
- `AC-6` (REQ-007): this Plan records the ownership handover (see Background and `Design`): the exclusion of the concrete-repository cases in the completed procedure `implementations/done/20261211-131037_4_tests_mcp_servers_git_test_git_write_postconditions.py.md` (`Assumptions`, `Out of Scope`) is superseded by this Plan; the archived procedure file is not edited.

## Tests
- Unit/integration: `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py -v` after each phase (REQ-001..REQ-006).
- Directory census: `uv run pytest tests/mcp_servers/git/ -q -p no:randomly` before and after (REQ-007); determinism: repeat the module run with `-p no:randomly` and the result set must not change (REQ-001..REQ-006).
- Mutation check 1 (REQ-001, REQ-002): temporarily relax the push postcondition's ref-equality verdict in `scripts/mcp_servers/git/repository_state.py` so a stale remote ref is accepted, confirm the designed stale-ref case `test_fails_when_the_remote_ref_differs_from_local_head` turns red (the rebuilt passing case cannot show the flip — a relaxation keeps it green — so the failing case is the detector), then revert with `git checkout` (checked in Step 5).
- Mutation check 2 (REQ-006): temporarily comment out the gate call at `scripts/mcp_servers/git/format_output.py:393` and confirm the composition case fails; repeat at `:438`; revert both with `git checkout`.
- Regression guard (REQ-005, REQ-007): `uv run pytest tests/mcp_servers/git/test_format_output.py` stays green (64 passed / 0 failed at HEAD `3d4600774`).
- Baseline (REQ-007): `uv run python tools/compare_test_baseline.py <junit_xml>` reports no new entry and no fixed entry for this module; the baseline file is not edited by hand.
- Full sequence per `rules/toolchain.md`, including `uv run python tools/run_validation_gates.py`.

## Documentation Impact
N/A expected: the two statements named in the Issue — the `remote_not_allowed` row and the per-tool Stage 7 evidence description on the MCP Git server page reached through `docs/00_index.md`'s MCP-server task mapping (currently `docs/22_mcp/mcp_04_05_git.md`) — are re-verified against the rebuilt cases rather than assumed; production behavior does not change, so no doc edit is planned. No test-hook behavior may be documented.

## Assumptions
- The policy refusal for local-path remotes is intended production behavior, not a regression (`docs/22_mcp/mcp_05_01_access-control-and-allowlists.md:99`, `scripts/mcp_servers/git/format_output.py:54`).
- Hosts under the reserved `.invalid` TLD (RFC 2606) are unroutable, so even an accidental dial of the composition case's accepted-form URL cannot reach a real host; the rebuilt cases still mock every remote-side call.
- Each phase below leaves the module green on its own: while a rebuild has not yet landed, the still-present guard patch keeps that case green, so the phases are independently revertable.
- The rebuilt cases keep their current names; the seven failing-case names cited by `docs/22_mcp/mcp_04_05_git.md` stay byte-identical (frozen-table note, checked in Step 3).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Issue UNK-01 (owner decision): which rebuild shape — (a), (b), or (c) | None left: the Issue's own recommendation (shape (b) for one composition case plus shape (a) for the two remaining cases) was taken under the standing owner instruction to proceed with recommended options | Recorded in `Design` and `Implementation Intent`; resolved in Step 5 | False |
| UNK-02 | Issue UNK-02: which allowlist entries the rebuilt cases need after `_config` drops the local path | None left: shape (a) cases need none (`_reconcile_pull` runs no remote query, `scripts/mcp_servers/git/repository_state.py:544-545`; the push failing case's `ls-remote` runs against the local bare path); the composition and timeout cases need one exact accepted-form entry equal to the registered URL (`remote_identity`, `scripts/mcp_servers/git/format_output.py:92-127`) | Confirm by running the first rebuilt composition case during implementation | False |
| UNK-03 | Issue UNK-03: whether the AC-4 composition case belongs in `tests/mcp_servers/git/test_git_write_postconditions.py` or `tests/mcp_servers/git/test_format_output.py` | None left: AC-4's mutation criterion requires gate + real repository + Stage 7 in one case, which is the target module's subject; `tests/mcp_servers/git/test_format_output.py` keeps the mocked-repository gate unit semantics | Resolved in Step 5: the target module; `tests/mcp_servers/git/test_format_output.py` stays out of `Implementation Target Files` | False |
| UNK-04 | New finding: `test_pull_raises_when_the_merge_conflicts` (`tests/mcp_servers/git/test_git_write_postconditions.py:313`) passes vacuously today (gate refusal satisfies `pytest.raises`); does it get rebuilt in a follow-up cycle? | Owner decision on follow-up scope; the case stays green under this Plan either way | Record for the owner in this Plan's `Design`; a follow-up Issue can be filed after this Plan lands | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Modify | Low | N/A | N/A | No deploy impact (tests only, not synced) |

## Design
- Shape (a) for the two postcondition cases: the case body drives the real local Git operation through the snapshot's repository (the pattern the module already uses at `tests/mcp_servers/git/test_git_write_postconditions.py:246-266` and `:346-366`), so the case never enters `format_pull`/`format_push` and no gate is involved; the Stage 7 verdict still runs on the real fresh snapshot.
- Shape (b) for the single composition case (REQ-006): a real repository with two accepted-form remotes registered (`origin` authorized, `mirror` unauthorized, both `https://` on `.invalid` hosts); authorized pull and push legs run `format_pull`/`format_push` through the pipeline with only `scripts/mcp_servers/git/format_output.py`'s `subprocess.Popen` mocked (fetch/merge/push CLI and the ff-ancestor exit code come from the stand-in) and, for the push leg, `mcp_servers.git.repository_state.query_remote_ref_shas` patched at its defining module to answer with the pushed SHA; the unauthorized legs assert the `remote_not_allowed` condition code and that no mutating stand-in was called. Removing the gate call at `:393` or `:438` lets the corresponding unauthorized leg proceed and fail its assertion — that is what makes AC-4's mutation check detect the deletion.
- Timeout rebuild (REQ-003): register the case's `origin` remote with the same accepted-form URL scheme, put the matching identity in the case's own `allowed_remote_urls`, keep the existing `subprocess.Popen`/`os.killpg` stand-ins and every assertion (`killpg` pid, `CONFIRMED_NOT_APPLIED`, `_MISMATCH`, handle recorded), and drop the gate patch. The pull branch reconciles from local pre/post facts only (`scripts/mcp_servers/git/repository_state.py:544-545`), so no remote query is reached.
- `_config` (REQ-004): `allowed_remote_urls=[]` for cases that never enter the gate; the composition and timeout cases build their own config with the exact accepted-form entry. Only `_authorize_remote` reads `allowed_remote_urls` for authorization (`scripts/mcp_servers/git/format_output.py:283-299`); `scripts/mcp_servers/git/git_server.py:107` counts entries for telemetry only (checked in Step 3).
- Module ownership split (AC-5): `tests/mcp_servers/git/test_format_output.py` owns the gate's unit semantics (URL resolution, equivalent spellings, scp-like entries — 64 cases on a mocked repository); `tests/mcp_servers/git/test_git_write_postconditions.py` owns real-repository Stage 7 evidence and, with the composition case, the wiring fact that the gate runs before any mutating call. No rule is asserted by both modules.
- Ownership handover (AC-6): the three concrete-repository cases were added by the completed gitreview002 procedure; that procedure's exclusion of the concrete-repository authorization question is superseded by this Plan. The archived procedure file `implementations/done/20261211-131037_4_tests_mcp_servers_git_test_git_write_postconditions.py.md` is not edited (archived documents stay immutable; the pointer lives here).
- Predictable fallout check (checked in Step 3): module size — not affected (the 32768 B gate applies to `scripts/` and `tools/` only, `rules/tool-gates.md:21-22`; the target file is 26022 B); skill size — not affected (no covered instruction file gains text); pinned counts — `docs/22_mcp/mcp_04_05_git.md` cites seven failing-case names of the target module (all preserved) and no test or `.github/` file references this module (`grep -rn` at HEAD `3d4600774` returned only that doc); tool inventory — not affected (no tool added or removed); generated blocks — not affected (no generated-reference domain touched).
- Consumer scan: not applicable — no persisted schema, public API, shared constant, or cross-module symbol changes; `allowed_remote_urls` consumers are only the gate and telemetry, both recorded above.

## Implementation steps
1. **Phase 1: Fixture and config correction**
   - [ ] Change `_config` in `tests/mcp_servers/git/test_git_write_postconditions.py` so `allowed_remote_urls` never contains the local bare-remote path (empty list for non-gate cases), and update its call sites; the three guard patches are still in place at this phase, so the module stays green (REQ-004; row 1).
2. **Phase 2: Shape (a) rebuilds**
   - [ ] Rebuild `test_passes_without_conflicts` in `tests/mcp_servers/git/test_git_write_postconditions.py` driving the real local pull on the snapshot's repository and delete its guard patch and comment (REQ-001, REQ-005; row 1).
   - [ ] Rebuild `test_passes_when_the_remote_ref_equals_local_head` in `tests/mcp_servers/git/test_git_write_postconditions.py` driving the real local push on the snapshot's repository, assert the captured remote-ref evidence the push postcondition reads, and delete its guard patch and comment (REQ-002, REQ-005; row 1).
3. **Phase 3: Timeout-path rebuild**
   - [ ] Rebuild `test_timeout_path_releases_the_handle` in `tests/mcp_servers/git/test_git_write_postconditions.py` with an accepted-form registered remote and matching allowlist entry, delete its guard patch and rewrite its comment, and preserve the handle-release, `killpg`, outcome, and condition assertions (REQ-003, REQ-005; row 1).
4. **Phase 4: Composition case**
   - [ ] Add the single composition case to `tests/mcp_servers/git/test_git_write_postconditions.py` per the `Design` section: unpatched gate, real repository, accepted-form URLs, mocked mutating CLI and patched `mcp_servers.git.repository_state.query_remote_ref_shas` for the push leg, unauthorized legs asserting `remote_not_allowed`, no new `patch("mcp_servers.git.format_output._authorize_remote")` site (REQ-006; row 1).
5. **Phase 5: Verification and records**
   - [ ] Run the `Validation plan` commands, including mutation check 2 at `scripts/mcp_servers/git/format_output.py:393` and `:438` (revert with `git checkout`) and the `tests/mcp_servers/git/` census; no deploy step applies (no `scripts/` or `config/` change — the deploy hand-off is N/A for a tests-only Plan) (REQ-001..REQ-007; row 1).
   - [ ] Record the after-census and the baseline comparison outcome in this Plan's `Execution Status`, and confirm the `docs/22_mcp/mcp_04_05_git.md` statements still match what the tests prove (REQ-007; row 1).

### Release units
N/A: no release unit — every phase leaves the target module's suite green and can be validated (and reverted) alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Integration (real temporary repositories, mocked CLI subprocesses only) | `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py -v` (twice, once with `-p no:randomly`) | 23 passed / 0 failed, identical result sets |
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Guard-removal grep gate | `grep -c "format_output._authorize_remote" tests/mcp_servers/git/test_git_write_postconditions.py` | 0 |
| `tests/mcp_servers/git/test_format_output.py` | Regression guard (read-only) | `uv run pytest tests/mcp_servers/git/test_format_output.py -q` | 64 passed / 0 failed |
| `scripts/mcp_servers/git/format_output.py` | Mutation check 2 (temporary edit, reverted) | comment out the `_authorize_remote` call at `:393`, run the composition case, `git checkout scripts/mcp_servers/git/format_output.py`; repeat at `:438` | composition case fails with each edit; module green again after each revert |
| `scripts/mcp_servers/git/repository_state.py` | Mutation check 1 (temporary edit, reverted) | relax the push ref-equality verdict, run `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py -k test_fails_when_the_remote_ref_differs_from_local_head`, `git checkout scripts/mcp_servers/git/repository_state.py` | the designed stale-ref case fails under the relaxation, passes after revert |
| `tests/mcp_servers/git/` | Directory census | `uv run pytest tests/mcp_servers/git/ -q -p no:randomly` | 581 passed / 0 failed (before: 580, checked in Step 5) |
| `tools/known_test_failures_baseline.txt` | Baseline comparison | `uv run pytest tests/ -n logical -m "not repo_scan" --junitxml=<path>` then `uv run python tools/compare_test_baseline.py <path>` | no new entry and no fixed entry for this module; baseline unchanged |
| whole change | Repository gates | `uv run python tools/run_validation_gates.py` (includes `check_mock_patch_targets` and `check_test_taxonomy`) | Pass |

## Risks
- **Risk**: the composition case could accidentally dial a real network through the accepted-form URL → **Mitigation**: every mutating CLI call runs through the mocked `subprocess.Popen`, the push ref query is patched at its defining module, hosts sit under the unroutable reserved `.invalid` TLD, and the target module's no-network posture is asserted by its docstring and fixtures.
- **Risk**: the shape (a) rebuilds capture different evidence than the formatter path they replace (GitPython operation vs `git` CLI subprocess) → **Mitigation**: the assertions pin the Stage 7 verdict on the real fresh snapshot (`result.ok`, fresh post-state, captured remote-ref equality), not the transport; mutation checks 1 and 2 prove the cases read the verdict, not incidental text.
- **Risk**: dropping the `_config` allowlist entry could turn a currently green case red → **Mitigation**: Step 3 confirmed `_authorize_remote` is the only authorization consumer of `allowed_remote_urls` and the only cases that entered the gate are the three patched ones, each rebuilt in this Plan; the full module run after every phase catches any residual case.
- **Risk**: patching `mcp_servers.git.repository_state.query_remote_ref_shas` could trip the mock-patch-target gate → **Mitigation**: the patch names the defining module (the caller `_reconcile_push` resolves it through module globals at call time), which is what `tools/check_mock_patch_targets.py` accepts; if it reports a false positive, the gate's documented `# mock-patch-ok: <reason>` dismissal is the recorded remedy, checked by `uv run python tools/run_validation_gates.py`.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Fixture and config correction in `tests/mcp_servers/git/test_git_write_postconditions.py` | Completed | — | 20261212-232608 | Cycle completed 20261212-232608: module 23 passed / 0 failed; census 581 passed / 0 failed; test_format_output.py 64 passed; grep gate 0; mutation checks 1/2a/2b all detected and reverted via git checkout; baseline unchanged (4 known failures, 2 not run, 0 new, 0 fixed) |
| 2 | Shape (a) rebuilds in `tests/mcp_servers/git/test_git_write_postconditions.py` | Completed | — | 20261212-232608 | Cycle completed 20261212-232608: module 23 passed / 0 failed; census 581 passed / 0 failed; test_format_output.py 64 passed; grep gate 0; mutation checks 1/2a/2b all detected and reverted via git checkout; baseline unchanged (4 known failures, 2 not run, 0 new, 0 fixed) |
| 3 | Timeout-path rebuild in `tests/mcp_servers/git/test_git_write_postconditions.py` | Completed | — | 20261212-232608 | Cycle completed 20261212-232608: module 23 passed / 0 failed; census 581 passed / 0 failed; test_format_output.py 64 passed; grep gate 0; mutation checks 1/2a/2b all detected and reverted via git checkout; baseline unchanged (4 known failures, 2 not run, 0 new, 0 fixed) |
| 4 | Composition case in `tests/mcp_servers/git/test_git_write_postconditions.py` | Completed | — | 20261212-232608 | Cycle completed 20261212-232608: module 23 passed / 0 failed; census 581 passed / 0 failed; test_format_output.py 64 passed; grep gate 0; mutation checks 1/2a/2b all detected and reverted via git checkout; baseline unchanged (4 known failures, 2 not run, 0 new, 0 fixed) |
| 5 | Verification and records (`tests/mcp_servers/git/test_git_write_postconditions.py`) | Completed | — | 20261212-232608 | Before census at HEAD `3d4600774`: `tests/mcp_servers/git/` 580 passed / 0 failed; target module 22 passed / 0 failed; `tests/mcp_servers/git/test_format_output.py` 64 passed / 0 failed; baseline holds 0 entries for the target module Cycle completed 20261212-232608: module 23 passed / 0 failed; census 581 passed / 0 failed; test_format_output.py 64 passed; grep gate 0; mutation checks 1/2a/2b all detected and reverted via git checkout; baseline unchanged (4 known failures, 2 not run, 0 new, 0 fixed) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261212-222232_01_tests_mcp_servers_git_test_git_write_postconditions.py.md | 1,2,3,4 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261211-230212_gittest002_local-remote-postcondition-tests.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261212-221559
- **Evidence revision**: 3d4600774c0b98a58b0c6c7a4f04e5676eb2ef7b
- **Related target files**: `tests/mcp_servers/git/test_git_write_postconditions.py`

### Requirement Traceability
| Requirement ID | Source Issue Section or Evidence | Target File | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (`test_passes_without_conflicts` rebuild), Problem | `tests/mcp_servers/git/test_git_write_postconditions.py` | 2 | AC-1, AC-3 | module run + census | Explicit in issue |
| REQ-002 | Required Changes (`test_passes_when_the_remote_ref_equals_local_head` rebuild), Problem | `tests/mcp_servers/git/test_git_write_postconditions.py` | 2 | AC-1, AC-3 | module run + mutation check 1 | Explicit in issue |
| REQ-003 | Required Changes (`test_timeout_path_releases_the_handle` rebuild), Problem | `tests/mcp_servers/git/test_git_write_postconditions.py` | 3 | AC-1, AC-3 | module run with `-p no:randomly` | Explicit in issue |
| REQ-004 | Required Changes (`_config` change), Problem (fixture contradicts policy) | `tests/mcp_servers/git/test_git_write_postconditions.py` | 1 | AC-2 | module run + census | Explicit in issue |
| REQ-005 | Required Changes (delete patches, rewrite comments), Constraints (no test-only hook) | `tests/mcp_servers/git/test_git_write_postconditions.py` | 2, 3 | AC-1 | grep gate `grep -c "format_output._authorize_remote"` = 0 | Explicit in issue |
| REQ-006 | Required Changes (one composition case), Acceptance Criteria AC-4 | `tests/mcp_servers/git/test_git_write_postconditions.py` | 4 | AC-4 | mutation check 2 at `scripts/mcp_servers/git/format_output.py:393` and `:438` | Explicit in issue |
| REQ-007 | Required Changes (census record), Acceptance Criteria AC-5/AC-6, Design (ownership split, handover) | `tests/mcp_servers/git/test_git_write_postconditions.py` | 5 | AC-5, AC-6 | census + `uv run python tools/compare_test_baseline.py` + `uv run python tools/run_validation_gates.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261212-222232 -->
