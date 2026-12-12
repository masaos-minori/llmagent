# Rebuild the local-remote Git postcondition cases without patching the authorization gate out

## Priority
Medium

## Summary
Three cases in `tests/mcp_servers/git/test_git_write_postconditions.py` pass today only because they
patch out the remote-authorization guard (`mcp_servers.git.format_output._authorize_remote`) inside
the case body, and the module's fixture still writes a remote form the shipped policy refuses into
`allowed_remote_urls`. No passing case composes the real gate with a real repository. Rebuild the
three cases so the Stage 7 postcondition evidence is proven with the gate intact, or with the case
never entering it, and stop configuring a refused remote form as an allowed remote.

## Background
- `e1190b048 feat(mcp-git): give the Git server one policy contract and condition codes`
  (2026-12-11) replaced raw-string allowlist membership with canonical-identity comparison.
  `_ACCEPTED_REMOTE_SCHEMES` (`scripts/mcp_servers/git/format_output.py:54`) admits `https` and `ssh`
  only, so a schemeless local path yields identity `None` and the gate raises `remote_not_allowed`.
  Explicit in code.
- The accepted-forms decision is recorded: `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md:99`
  states a `file://` URL and a schemeless local path are refused at authorization and that an entry in
  a refused form never matches, and `docs/22_mcp/mcp_04_05_git.md` records `remote_not_allowed` as
  covering "its form is not one of the accepted forms". Documentation and code agree.
- `f1a36ca17 test(mcp-git): code-based pins, window and query cases, and two dispatch-pin
  stabilizations` (2026-12-12), the companion test commit of the gitreview003 landing, converted the
  module's stale string assertions and made the three concrete-repository cases pass by wrapping them
  in `patch("mcp_servers.git.format_output._authorize_remote")` (`:278`, `:336`, `:510`). The rationale
  is recorded only in the test comments ("the accepted-remote-form policy rejects this fixture's
  local-path remote and that policy is pinned out of this file's scope", `:275-277`, `:332-335`). No
  Plan, procedure document, or `docs/` page records that decision: `plans/done/
  20261211-080921_gitreview003_git-push-timeout-reconcile.md` lists the module as a target row
  (`:76`) but generated no procedure document for it, and no file under `implementations/done/`
  mentions neutralizing the guard. Operationally observed (`git log -S`, `grep -rl`).
- The gate is a pre-mutation guard with two production call sites: `_authorize_remote` is defined at
  `scripts/mcp_servers/git/format_output.py:281` and called at `:367` (`format_pull`) and `:406`
  (`format_push`). Explicit in code.
- Measured at HEAD `196bf584a` on 2026-12-12: `uv run pytest tests/mcp_servers/git
  tests/audit_store` reports `17 failed, 1066 passed`; `tests/mcp_servers/git/
  test_git_write_postconditions.py` is `0 failed / 22 passed`, and
  `tools/compare_test_baseline.py` reports `known failures: 17`, `new failures: 0`. The 17 are the
  two modules `issues/20261211-225748_gittest001_git-guard-test-assertions.md` migrates. This Issue
  owns no red baseline entry. Operationally observed.

## Problem
- The module's only cases that run against real Git objects never exercise the authorization gate
  that guards those mutations: three cases neutralize it with `patch(...)` (`:278`, `:336`, `:510`).
  Deleting the call at `scripts/mcp_servers/git/format_output.py:367` or `:406` would leave this
  module green.
- The fixture contradicts the shipped policy: `origin_remote` (`:74-79`) registers a local bare
  repository as `origin`, and `_config` (`:82-88`) puts that path in `allowed_remote_urls` (`:87`).
  Under the current policy that entry can never authorize anything, so the config a reader sees in
  the module documents an arrangement production refuses.
- The two halves are each covered, never together: `tests/mcp_servers/git/test_format_output.py` runs
  the gate for real but mocks the repository and the Git subprocess (`_mock_remote` `:67`,
  `_make_state(_repo=MagicMock())` `:125`, `:141`), and its authorized-remote cases
  (`test_authorized_remote_proceeds` `:1099`, `test_equivalent_config_spelling_authorizes_the_same_remote`
  `:1112`, `test_scp_like_config_entry_authorizes_the_same_remote` `:1128`) assert only that a mocked
  pull returns its mocked output. `tests/mcp_servers/git/test_git_security_compliance.py`
  `TestRemoteAuthorizationViaHTTP` (`:2482`) proves refusals through the HTTP route. No passing case
  composes an accepted-form remote with a real repository and the Stage 7 evidence check.
- Consequence: the module is the documented owner of the per-tool Stage 7 postconditions
  (`docs/22_mcp/mcp_04_05_git.md`), yet its real-repository proof of the pull-clean and
  push-ref-equals-head verdicts runs with the security guard removed, and the timeout case does too
  (`test_timeout_path_releases_the_handle` `:481`, `:510`).
- The patch is the kind of test-only hook the project's own constraint forbids for making a test pass
  (see `Constraints` here and the same rule in the sibling Issue), so the current green state is not
  a settled design recorded anywhere but in test comments.

## Reason for Change
- The Stage 7 write-outcome contract was delivered by the completed gitreview002 row
  (`plans/done/20261211-075616_gitreview002_git-write-outcome-evidence.md`,
  `implementations/done/20261211-093707_09_tests_mcp_servers_git_test_git_write_postconditions.py.md`)
  and the reconciliation behavior by gitreview003; this module is the regression guard for both, and a
  guard that patches out the gate cannot detect a gate regression on the paths it guards.
- The neutralization was decided inside a test commit with no owner-facing record. Filing it as an
  Issue makes the split explicit so the owner can accept it, or replace it with the composition case
  described in `Implementation Intent`.
- Not time-critical: nothing is red. The exposure is coverage of a security-relevant call site.

## Implementation Intent
- Keep the policy where the decision put it: `https` and `ssh` stay the only accepted remote forms,
  and no case may pass by widening them or by adding a production seam.
- Make each real-repository case either
  - (a) prove the Stage 7 verdict without entering the gate, following the pattern the same module
     already uses in `test_fails_when_the_remote_ref_differs_from_local_head`, which drives the real
     local `git push` through the snapshot's repository and asserts the captured evidence, or
  - (b) keep `format_pull`/`format_push` and let the real gate run against a real repository whose
     registered remote URL is an accepted form (`https://` or `ssh://`), mocking only the mutating Git
     call and the remote-ref query, so gate and postcondition are composed in one case.
- Stop declaring a refused form as allowed: `_config` (`:82-88`) must not put the local bare-remote
  path in `allowed_remote_urls`, and the fixture keeps using a local repository with no network access.
- Remove the three `patch("mcp_servers.git.format_output._authorize_remote")` sites once their cases
  follow (a) or (b), and update the two rationale comments (`:275-277`, `:332-335`) to name where the
  authorization coverage lives.
- Record in the Plan which module owns authorized-remote formatter coverage
  (`tests/mcp_servers/git/test_format_output.py`) and which owns real-repository Stage 7 evidence
  (`tests/mcp_servers/git/test_git_write_postconditions.py`), so the two do not duplicate the rule.

## Target Files or Areas
- `tests/mcp_servers/git/test_git_write_postconditions.py`
- `tests/mcp_servers/git/test_format_output.py` (only if `UNK-03` resolves toward placing the
  composition case there)

## Required Changes
- Rebuild `test_passes_without_conflicts` (`:269`) so the clean-pull postcondition is proven by shape
  (a) or (b) above, with no guard patch.
- Rebuild `test_passes_when_the_remote_ref_equals_local_head` (`:327`) the same way for `git_push`,
  asserting the captured remote-ref evidence the `git_push` postcondition reads.
- Rebuild `test_timeout_path_releases_the_handle` (`:481`) so the deadline path reaches the pipeline
  with an operation the local policy allows, and still asserts the pre-operation handle is released.
- Change `_config` (`:82-88`) so no refused remote form is written into `allowed_remote_urls`.
- Delete the guard patches at `:278`, `:336`, `:510` and rewrite the comments at `:275-277` and
  `:332-335`.
- Add exactly one passing case that composes the real gate with a real repository and an
  accepted-form remote URL, and name its owning module in the Plan.
- Record the before/after census for `tests/mcp_servers/git/` in the Plan's `Execution Status`.

## Constraints
- MUST NOT relax `_ACCEPTED_REMOTE_SCHEMES` (`scripts/mcp_servers/git/format_output.py:54`) or add a
  policy exception, test-only hook, or environment switch to make a case pass. Reopening the
  accepted-forms decision requires the owner.
- MUST NOT modify production code under `scripts/mcp_servers/git/`. If a case cannot be rebuilt
  without a production seam, stop and report instead of adding one.
- MUST NOT introduce real network access: the module documents a local bare remote and no network use
  (`tests/mcp_servers/git/test_git_write_postconditions.py:74-79`).
- MUST NOT weaken the delivered contracts: the Stage 7 verdict shape and the handle-release behavior
  stay as they are; only tests change.
- MUST NOT add or remove entries in `tools/known_test_failures_baseline.txt`: this Issue owns no
  baseline entry at HEAD `196bf584a`.
- Coordinate with the Pending procedure that edits the same module (`Dependencies`).

## Acceptance Criteria
- `AC-1`: `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py` reports 0 failed
  (baseline at HEAD `196bf584a`: 0 failed, 22 passed), and `grep -c
  "format_output._authorize_remote" tests/mcp_servers/git/test_git_write_postconditions.py` reports 0
  (baseline: 3).
- `AC-2`: no fixture or case writes a refused remote form into `allowed_remote_urls`
  (`_config` `:87` today does).
- `AC-3`: each postcondition fact is still proven by a named passing test: a clean pull passes its
  postcondition, a push whose remote ref equals local HEAD passes its postcondition, and the
  pre-operation handle is released on the timeout path.
- `AC-4`: one passing case composes the unpatched `_authorize_remote` gate with a real repository and
  an accepted-form remote URL, and that case fails when the gate call at
  `scripts/mcp_servers/git/format_output.py:367` or `:406` is temporarily removed.
- `AC-5`: the Plan names the module owning authorized-remote formatter coverage and states that no
  rule is asserted by both modules.
- `AC-6`: the Plan records the ownership handover, and the exclusion sentence in
  `implementations/20261211-131037_4_tests_mcp_servers_git_test_git_write_postconditions.py.md`
  (`Assumptions`, `Out of Scope`) is superseded by a pointer to this Issue's Plan.

## Testing Expectations
- Unit: `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py -v`, plus
  `uv run pytest tests/mcp_servers/git/` for the directory census.
- Determinism: repeat with `-p no:randomly`; the result set must not change.
- Mutation check 1: temporarily relax one Stage 7 check (for example, make the `git_push`
  postcondition accept a stale remote ref) and confirm the rebuilt case fails, then revert.
- Mutation check 2: temporarily comment out the gate call at `scripts/mcp_servers/git/
  format_output.py:367` and confirm `AC-4`'s case fails, then revert (`git checkout`).
- Regression guard: `uv run pytest tests/mcp_servers/git/test_format_output.py` stays green (65 tests,
  0 failed at HEAD `196bf584a`), proving the authorization surface was not weakened.
- Baseline: `uv run python tools/compare_test_baseline.py` reports no new entry and no fixed entry for
  this module.
- Full sequence per `rules/toolchain.md`, including `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Two statements must be re-verified rather than assumed:
- the `remote_not_allowed` row in `docs/22_mcp/mcp_04_05_git.md` still describes what the tests prove;
- the per-tool Stage 7 evidence description in `docs/22_mcp/mcp_04_05_git.md` still matches the
  rebuilt cases.
If `UNK-01` resolves to (b), the composition case becomes the proof that the gate and the postcondition
run together, and `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` needs no change because the
accepted forms are unchanged. No test-hook behavior may be documented.

## Out of Scope
- The accepted-remote-forms policy and every production module under `scripts/mcp_servers/git/`.
- The `[DENIED]`-text pins in the same module, owned by the Pending procedure
  `implementations/20261211-131037_4_tests_mcp_servers_git_test_git_write_postconditions.py.md`.
- `tests/mcp_servers/git/test_git_security.py` and `test_git_approval_independence.py`, owned by
  `issues/20261211-225748_gittest001_git-guard-test-assertions.md`.
- The remaining `[DENIED]` pins in `tests/mcp_servers/git/test_git_service_dispatch.py` (5 literals at
  `:143,198,257,312,500`, all passing at HEAD `196bf584a`), owned by the Pending procedures
  `implementations/20261211-131037_7`, `_3`, `_6`.
- Reopening `plans/done/20261211-075616_gitreview002_git-write-outcome-evidence.md` or
  `plans/done/20261211-080921_gitreview003_git-push-timeout-reconcile.md`.

## Dependencies
- `implementations/20261211-131037_4_tests_mcp_servers_git_test_git_write_postconditions.py.md`
  (`Pending`) — `depends on`: land it first, or record the edit order for the same module in the Plan.
  It owns the module's assertion-style migration and excludes the concrete-repository cases.
- `plans/done/20261211-075616_gitreview002_git-write-outcome-evidence.md` and its procedure
  `implementations/done/20261211-093707_09_tests_mcp_servers_git_test_git_write_postconditions.py.md`
  — `blocks` in ownership terms: that completed row added the three cases, so this Issue's Plan MUST
  state that it takes them over without reopening the completed Plan.
- `issues/20261211-225748_gittest001_git-guard-test-assertions.md` — sibling on the 17 baseline
  failures, different target files; neither blocks the other.
- `plans/done/20261211-080921_gitreview003_git-push-timeout-reconcile.md` — the Plan whose companion
  test commit introduced the guard patches; its decision on accepted remote forms is not reopened.

## Unresolved Questions
- `UNK-01` (不明, owner decision): which rebuild shape to take —
  - (a) drive the real local Git operation through the snapshot's repository so the case never enters
    the gate, keeping authorized-formatter coverage in `tests/mcp_servers/git/test_format_output.py`;
  - (b) keep the `format_pull`/`format_push` call and let the real gate authorize an accepted-form URL
    registered on a real repository, mocking only the mutating Git call and the remote-ref query;
  - (c) accept the current neutralization as the owner's decision, keep the cases, and fix only the
    fixture's `allowed_remote_urls` entry plus the comments.
  Recommendation: (b) for one new composition case plus (a) for the two remaining postcondition cases:
  (a) alone leaves `AC-4` unmet, and (c) alone leaves the gate call site uncovered on real
  repositories. Needs confirmation before implementation.
- `UNK-02` (不明): with `_config` no longer listing the local path, which allowlist entries the
  rebuilt cases need. Cases following (a) need none; a case following (b) needs an accepted-form entry
  that matches the repository's registered remote. Confirm by running one rebuilt case first.
- `UNK-03` (`Needs confirmation`): whether the `AC-4` composition case belongs in
  `tests/mcp_servers/git/test_git_write_postconditions.py` (real repository, owns Stage 7 evidence) or
  in `tests/mcp_servers/git/test_format_output.py` (owns the gate today, mocks the repository).
- Assumption: the policy refusal for local-path remotes is intended production behavior, not a
  regression (`docs/22_mcp/mcp_05_01_access-control-and-allowlists.md:99`,
  `scripts/mcp_servers/git/format_output.py:54`). If the owner wants offline local remotes supported,
  that is a policy change outside this Issue.

## AI Implementation Instruction
- Do not implement until `UNK-01` and `UNK-03` are answered and the Pending procedure `_4` has landed
  or the Plan records the edit order for the same module.
- Change only tests. Do not edit `_authorize_remote`, `remote_identity`, `_ACCEPTED_REMOTE_SCHEMES`, or
  any other production module; stop and report if a case seems to require it.
- Keep the local `origin.git` fixture and the no-network posture; do not reach a real remote host.
- Assert condition codes and outcomes, not message text, in every rebuilt case.
- Keep `TestHandleReleaseOnEveryPath` proving release on every path; a rebuilt timeout case MUST NOT
  drop that assertion.
- Do not add a new `patch("mcp_servers.git.format_output._authorize_remote")` site.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-230212
- **Reverified at**: HEAD `196bf584a`, 2026-12-12
- **Related target files**: `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/git/test_format_output.py`
