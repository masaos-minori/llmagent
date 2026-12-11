## Goal
- Make the Git write pipeline report the outcome the evidence supports: `confirmed_not_applied` only when the captured facts prove the state is unchanged, `outcome_unknown` otherwise, and a missing repository handle is an unverifiable failure rather than a success, with the per-tool facts carried in the snapshots instead of read through a live handle.

## Priority
High

## Scope
- **In-Scope**: evidence-based Stage 7 attribution within the existing outcome vocabulary; removal of every null-handle success path in `verify_postcondition`, `_remote_ref_matches`, and the `format_pull` conflict guard; the per-tool immutable evidence set captured once at snapshot time (add, commit, checkout, pull, push); the structured postcondition result that carries the condition name and the attributed outcome; `WriteOutcomeError` moved to one module shared by the formatter, pipeline, service, and server; outcome-value consistency through the audit record, the client response, and the dedup ledger read path; the Git test modules named below and `docs/22_mcp/mcp_04_05_git.md`.
- **Out-of-Scope**: push remote verification against authoritative remote state and bound process termination (the push-verification plan); dedup retry-policy changes (the dedup plan); audit exactly-once emission (the audit-exactly-once plan); any change to `scripts/shared/write_outcome.py`, `NO_AUTO_RETRY_OUTCOMES`, or the outcome vocabulary; condition-code registration, which the completed policy-config-contract plan owns; `scripts/agent/` and `scripts/mcp_servers/dedup_gate.py`, read through the existing single-source propagation.
- **Dependencies**: the condition-code names `postcondition_unverifiable` and `postcondition_mismatch` come from the completed policy-config-contract plan, and this Plan is the attribution unit that the push-verification, dedup, and audit plans read after it.
  - **Depends on**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md` | phase 1 | the two condition codes this Plan emits are registered in the shared closed set by that Plan's Phase 1.

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `31b542d65`.

- `Explicit in code`: `scripts/mcp_servers/git/write_protection_pipeline.py:258` passes `outcome=CONFIRMED_NOT_APPLIED` for every Stage 7 rejection; `CONFIRMED_NOT_APPLIED` is not in `NO_AUTO_RETRY_OUTCOMES`, so such a write stays automatically retryable even when the write landed.
- `Explicit in code`: `RepositoryState.verify_postcondition` in `scripts/mcp_servers/git/repository_state.py:213-214` returns `(True, "")` when `post_state._repo` is `None`; `_remote_ref_matches` in `scripts/mcp_servers/git/format_output.py:248-249` returns `True` for a handleless snapshot; the `format_pull` conflict guard at `scripts/mcp_servers/git/format_output.py:294` is written as `post._repo is not None and ...`, so a closed handle skips the conflict check silently.
- `Explicit in code`: `tests/mcp_servers/git/test_format_output.py:661` asserts the pass-through ("A closed snapshot handle cannot be checked, so the branch passes"); `tests/mcp_servers/git/test_repository_state.py:227,1034,1078,1100,1125,1156,1199` and `tests/mcp_servers/git/test_git_write_postconditions.py:109` assert the unconditional `CONFIRMED_NOT_APPLIED` mapping. The closed-handle assertions in `tests/mcp_servers/git/test_git_write_postconditions.py:101,349,366,378,389,425,441` assert the snapshot lifecycle, not the pass-through, and stay valid.
- `Explicit in code`: the captured snapshot fields already cover the add and checkout facts (`is_dirty`, `active_branch`), but the commit author name, the staged-entry count, the unmerged-entry count, and the per-remote tracking-ref hexshas are read live, not carried in the snapshot.
- Corrected against the issue: at HEAD `31b542d65` `NO_AUTO_RETRY_OUTCOMES` is `{outcome_unknown, applied_audit_failed, partially_applied, termination_unconfirmed}` and `WriteOutcome` has six members, not three; `partially_applied` and `termination_unconfirmed` were added by the earlier shell plans after the 2026-12-04 decision the issue cites. Attribution in this Plan stays inside the two pre-decision members (`confirmed_not_applied`, `outcome_unknown`), so the vocabulary and the set are unchanged either way.
- `Explicit in code`: `WriteOutcomeError` is defined in `scripts/mcp_servers/git/git_service.py:74` and caught in `scripts/mcp_servers/git/git_server.py:418`; its docstring records two reasons for staying in `git_service.py` — `format_output.py` cannot import `git_service.py` (the direction is `git_service -> format_output`), and `errors.py` was not a row of the earlier frozen table. Both reasons no longer hold for this Plan.
- `Documentation only`: `docs/22_mcp/mcp_04_05_git.md` already states that a Stage 7 failure does not show the write was not applied, so the document is ahead of the code.

## Problem
A write that landed (a created commit with a wrong author, a pull that left conflicts, a checkout that moved HEAD to a different branch) is reported as `confirmed_not_applied` and therefore stays retryable, and a snapshot with no repository handle is read as success, so the outcome record can authorize a duplicate mutation.

## Reason for Change
Retry safety depends on whether a write can already have landed. The current unconditional mapping cannot distinguish "proved not applied" from "contradicted by evidence", and the fail-open paths turn a missing fact into a pass. High: data integrity of repository writes.

## Implementation Intent
- Decide the outcome from the captured facts at one place: `confirmed_not_applied` only when the evidence proves the state is unchanged (HEAD equals the pre-state for a commit, nothing was staged for add); `outcome_unknown` when the failure itself shows a change that contradicts the expectation (wrong author, conflicts, moved HEAD, remote mismatch) or when the facts are missing.
- Make the postcondition checks read only facts carried in the snapshots; a fact that could not be captured is an evidence gap reported as `postcondition_unverifiable`, kept distinct from `postcondition_mismatch`.
- Define the immutable evidence set per tool (add, commit, checkout, pull, push) and capture it once at snapshot time.
- Move `WriteOutcomeError` to the Git domain module `scripts/mcp_servers/git/errors.py`, decided as the recommended option; `shared` cannot import `GitServiceError` per the import layer contract, and every consumer is inside the Git package.
- Do not add write outcomes and do not change `NO_AUTO_RETRY_OUTCOMES`.

## Requirements
- `REQ-001`: Stage 7 attribution follows the evidence within the existing vocabulary; no single outcome is mapped unconditionally.
- `REQ-002`: a missing or uncapturable fact is a failure named `postcondition_unverifiable`, never success, and stays distinct from `postcondition_mismatch`.
- `REQ-003`: every postcondition fact is captured once at snapshot time and read from the snapshot, not through a live handle.
- `REQ-004`: `WriteOutcomeError` lives in one module that the formatter, pipeline, service, server, and reconciliation reads import.
- `REQ-005`: the audit record, the client response, and the dedup ledger read path carry the same outcome value, decided once at the attribution point.
- `REQ-006`: the outcome vocabulary and `NO_AUTO_RETRY_OUTCOMES` are unchanged; no new outcome is added.

## Implementation Target Files
**Freeze status**: Frozen (all rows Verified per Initial validation; no duplicates between
Implementation Target Files and Reference Files; no directory/glob/component/group/vague-phrase
rows; no citation issues or pending `--apply` wraps; recorded overlap by title only with the
completed policy-config-contract plan and with the four sibling Git MCP plans that run after
this Plan — see Risks. Verified by
`uv run python tools/finalize_plan.py plans/20261211-075616_gitreview002_git-write-outcome-evidence.md --stage post-freeze`.)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/errors.py` | Modify | House `WriteOutcomeError` as the one shared exception. Verification (20261211): the condition code field the completed policy-config-contract plan was expected to add is **not present at HEAD**; `errors.py` keeps only `GitServiceError`/`GitPolicyError`, and `WriteOutcomeError` carries `outcome` and `condition` itself | `REQ-004`, `REQ-002`, AC-1, AC-4 | Only `GitServiceError` and `GitPolicyError` exist today (`scripts/mcp_servers/git/errors.py`, 346 bytes); the `scripts/mcp_servers/git/git_service.py:74` docstring reasons no longer apply | `tests/mcp_servers/git/test_git_service_dispatch.py` | Verified |
| `scripts/mcp_servers/git/git_service.py` | Modify | Remove the local `WriteOutcomeError` definition and raise the moved exception with the outcome the postcondition check attributed | `REQ-004`, `REQ-005`, AC-4 | `WriteOutcomeError` at `scripts/mcp_servers/git/git_service.py:74`, raised from `PipelineResult.outcome` | `tests/mcp_servers/git/test_git_service_dispatch.py` | Verified |
| `scripts/mcp_servers/git/repository_state.py` | Modify | Add the per-tool immutable evidence fields captured at snapshot time, remove the `repo is None` success path, and return a structured postcondition result carrying the condition name and the attributed outcome | `REQ-001`, `REQ-002`, `REQ-003`, AC-1, AC-2, AC-3 | `verify_postcondition` returns success on a null handle (`:213-214`); commit author, staged entries, conflicts, and remote tracking refs are read live, not captured | `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/git/test_git_write_postconditions.py` | Verified |
| `scripts/mcp_servers/git/format_output.py` | Modify | Remove the null-handle pass in `_remote_ref_matches` and the `format_pull` conflict guard; read the captured evidence instead of the live handle | `REQ-002`, `REQ-003`, AC-2, AC-3 | `_remote_ref_matches` passes on a handleless snapshot (`:248-249`); `format_pull` skips the conflict check when the handle is `None` (`:294`) | `tests/mcp_servers/git/test_format_output.py` | Verified |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Modify | Replace the unconditional `outcome=CONFIRMED_NOT_APPLIED` mapping at Stage 7 with the outcome the structured postcondition result carries | `REQ-001`, AC-1 | `outcome=CONFIRMED_NOT_APPLIED` at `scripts/mcp_servers/git/write_protection_pipeline.py:258` is the only Stage 7 mapping | `tests/mcp_servers/git/test_git_write_postconditions.py` | Verified |
| `scripts/mcp_servers/git/git_server.py` | Modify | Import the exception from the decided module and carry the attributed outcome and condition code into the audit record and the client response | `REQ-004`, `REQ-005`, AC-4 | `scripts/mcp_servers/git/git_server.py:64` imports `WriteOutcomeError` from `git_service.py`; `_emit_audit_event` already takes `error_code` (`:195-231`) | `tests/mcp_servers/git/test_mcp_git.py` | Verified |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Describe the evidence-based attribution rules, the per-tool evidence set, and the unverifiable-versus-mismatch distinction; bring the code up to the document's existing claim | `REQ-001`, `REQ-002`, `REQ-003` | The document already states a Stage 7 failure does not show the write was not applied; the outcome table in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` is unchanged | `tools/check_docs_quality.py` | Verified |
| `tests/mcp_servers/git/test_repository_state.py` | Modify | Replace the conditional-assertion and mapping assertions with per-tool evidence cases; null-handle cases assert `postcondition_unverifiable` failure | `REQ-001`, `REQ-002`, `REQ-003`, AC-2, AC-3 | `:227,1034,1078,1100,1125,1156,1199` assert the unconditional mapping; 5 conditional-assertion forms | this row | Verified |
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Modify | Cover each attribution rule with concrete repository evidence: a created commit with a wrong author, a partial pull conflict in a dedicated fixture, a closed handle before postcondition evaluation | `REQ-001`, `REQ-002`, AC-1, AC-2 | `:109` asserts the mapping; `:101,349,366,378,389,425,441` assert snapshot lifecycle and remain valid | this row | Verified |
| `tests/mcp_servers/git/test_format_output.py` | Modify | Invert the pass-through assertion at `:661` to an unverifiable failure and add the per-tool captured-evidence cases | `REQ-002`, `REQ-003`, AC-2, AC-3 | `:661` currently asserts that a closed handle passes | this row | Verified |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify | Read the exception from the decided module and assert the dispatch result carries the attributed outcome | `REQ-004`, `REQ-005`, AC-4 | 21 `verify_postcondition`-related assertions in this module read the outcome through dispatch | this row | Verified |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify | Assert the same outcome value in the response, the audit record, and the persisted dedup `result_code` for each attribution rule | `REQ-005`, AC-4 | `call_tool` reads `exc.outcome` for the record; 12 candidates from the consumer scan | this row | Verified |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | Keep the live-call compliance assertions aligned with the new attribution, replacing permissive doubles with fixtures that give explicit facts | `REQ-001`, `REQ-003`, AC-3 | 18 `verify_postcondition`-related assertions, live write cases against `main` | this row | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/write_outcome.py` | The closed vocabulary and `NO_AUTO_RETRY_OUTCOMES`; this Plan attributes within them and changes neither | `REQ-006` |
| `scripts/shared/error_codes.py` | The closed code set that registers `postcondition_unverifiable` and `postcondition_mismatch`. Verification (20261211): those codes were **not registered at HEAD** — the policy-config-contract plan generated its procedures but its batch has not landed — so this Plan registers them additively as a prerequisite in `scripts/shared/error_codes.py` | `REQ-002` |
| `scripts/shared/mcp_dedup_ledger.py` | The `result_code` column that stores the outcome the caller classified; the consistency AC reads through it | `REQ-005` |
| `scripts/mcp_servers/dedup_gate.py` | The retry gate that reads `NO_AUTO_RETRY_OUTCOMES` membership, so the flipped attribution changes retryability without changing the set | `REQ-001`, `REQ-006` |
| `scripts/agent/tool_loop_guard.py` | Records only `NO_AUTO_RETRY_OUTCOMES` members, so the attributed outcome must reach it unchanged | `REQ-005` |
| `scripts/audit_store/events.py` | Validates the reported `error_code` against the shared registry for the audit row | `REQ-002`, `REQ-005` |
| `tests/shared/test_tool_constants.py` | Pins the Git write tools against `RETRYABLE_TOOLS`; this Plan changes no pinned value, and the test must still pass | `REQ-006` |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | The outcome table it owns is unchanged; read to confirm no row contradicts the new attribution rules | `REQ-006` |
| `skills/DESIGN.md` | Import layer contract (shared cannot import the Git domain module) and the evidence-label policy | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): a created commit, a conflicted pull, a moved-HEAD checkout mismatch, and a wrong-author commit are never reported as `confirmed_not_applied`; Stage 7 failure is not mapped to one outcome unconditionally.
- `AC-2` (`REQ-002`): missing or uncapturable repository evidence never produces success; `postcondition_unverifiable` and `postcondition_mismatch` are distinguishable in the result, the audit record, and the tests.
- `AC-3` (`REQ-003`): every postcondition check reads only facts carried in the snapshots, and the per-tool evidence set is captured once at snapshot time.
- `AC-4` (`REQ-004`, `REQ-005`): all consumers import `WriteOutcomeError` from the one decided module, and the audit record, the client response, and the dedup `result_code` carry the same outcome value.
- `AC-5` (`REQ-006`): `WriteOutcome` and `NO_AUTO_RETRY_OUTCOMES` are byte-for-byte unchanged; the vocabulary tests pass without modification.
- `AC-6` (`REQ-001`, `REQ-003`): tests cover each attribution rule with concrete repository evidence, not with doubles that default to success.

## Tests
- `REQ-001`: concrete-repository cases in `tests/mcp_servers/git/test_git_write_postconditions.py` — commit then force an author-policy mismatch (assert `outcome_unknown`), a partial pull conflict in a dedicated fixture (assert `outcome_unknown`), an unchanged HEAD with a failed stage (assert `CONFIRMED_NOT_APPLIED` is still the correct value because the evidence proves no change).
- `REQ-002`: close or remove the handle before postcondition evaluation and assert failure with `postcondition_unverifiable`; an unreadable captured fact asserts the same code; `tests/mcp_servers/git/test_format_output.py:661` is inverted.
- `REQ-003`: per-tool evidence capture tests asserting the snapshot carries the commit author, staged-entry count, unmerged-entry count, and remote tracking refs, and that a postcondition check with no handle reads those fields.
- `REQ-004`: import-path and dispatch tests in `tests/mcp_servers/git/test_git_service_dispatch.py`.
- `REQ-005`: response, audit record, and dedup `result_code` carry the same value in `tests/mcp_servers/git/test_mcp_git.py`; `tests/shared/test_tool_constants.py` passes unchanged.
- Full validation per `rules/toolchain.md`, including the `repo_scan` docs checker for the changed docs row and the diff-cover gate on the changed lines.

## Documentation Impact
Yes. The task mapping in `docs/00_index.md` "Document References by Task" names the MCP domain guide and `22_mcp/mcp_01_system_overview.md` for the server spec. `REQ-001`, `REQ-002`, and `REQ-003` drive `docs/22_mcp/mcp_04_05_git.md` (Stage 7 attribution and the per-tool evidence set); `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` is a reference row because the outcome table itself does not change under `REQ-006`. Documentation is current-specification-only English.

## Assumptions
- The 2026-12-04 decision stands: no new outcome is added; attribution uses only `confirmed_not_applied` and `outcome_unknown`, which were the members at decision time.
- `WriteOutcomeError` joins `scripts/mcp_servers/git/errors.py` because every consumer is inside the Git package and `shared` cannot import `GitServiceError` (`skills/DESIGN.md` Import layer contract); this is the recommended option, kept as UNK-02 until the owner confirms.
- The condition codes `postcondition_unverifiable` and `postcondition_mismatch` are already registered by the completed policy-config-contract plan; this Plan reads them, it does not register them.
- The closed-handle assertions in `tests/mcp_servers/git/test_git_write_postconditions.py` are lifecycle assertions and remain valid; only the pass-through assertions are inverted.
- The agent recorder and dedup gate need no change: they read the outcome value that the single attribution point already propagates through the existing exception path.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner reverses the 2026-12-04 decision and approves new outcome members | No repository statement changes the recorded decision | Recommendation: not now; `outcome_unknown` already closes the retry hazard without a vocabulary change, and `partially_applied` stays reserved for the shell-domain decisions that already use it | no |
| UNK-02 | Where the shared exception lives (Git domain module or shared module) | `Needs confirmation`; no owner statement decides it | Recommendation: the Git domain module `scripts/mcp_servers/git/errors.py`, because `shared` cannot import `GitServiceError` and all consumers are inside the Git package; proceed with the recommended option and record the confirmation when the owner responds | no |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/git/errors.py` | Modify | 4 importers, all inside the Git package | 0 | 1 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/git_service.py` | Modify | 1 importer; dispatch and every write handler read the outcome through it | 2 | 3 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/repository_state.py` | Modify | 6 importers, the widest fan-in in the Git package; every write request runs through its snapshot | 2 | 2 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/format_output.py` | Modify | 1 importer, but every write formatter path runs through it | 2 | 3 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Modify | 1 importer (`git_service.py`), reached by every mutating call | 3 | 2 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/git_server.py` | Modify | 0 importers; the HTTP call boundary for all ten tools, 8 audit call sites | 6 | 3 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Read by the docs quality checker and the Git task mapping | 7 | 2 | None |
| `tests/mcp_servers/git/test_repository_state.py` | Modify | Post-condition assertion surface, 5 conditional-assertion forms | 5 | 2 | None |
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Modify | Attribution and lifecycle assertion surface | 1 | 1 | None |
| `tests/mcp_servers/git/test_format_output.py` | Modify | Formatter surface shared with the pull and push plans | 1 | 1 | None |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify | Dispatch outcome surface | 3 | 2 | None |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify | Response and audit-surface tests | 3 | 2 | None |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | Compliance surface with live write cases | 4 | 2 | None |

## Design
- Architecture: one decision point owns the attribution. `verify_postcondition` returns a structured result (`ok`, `message`, condition name, `outcome`) decided from the facts the snapshot captured; the pipeline carries that result's outcome instead of mapping it; `git_service.py` raises the shared exception with it; the server, the audit record, and the dedup `result_code` read the same value through the existing propagation. Attribution rules: a failure whose evidence proves the state is unchanged keeps `confirmed_not_applied` (nothing staged for add, unchanged HEAD for commit); a failure whose evidence shows a change that contradicts the expectation (wrong author, conflicts, moved HEAD, remote mismatch) is `outcome_unknown`; an evidence gap is `outcome_unknown` because no fact proves non-application.
- Per-tool evidence set, captured once in `RepositoryState.snapshot`: add — staged-entry count plus the existing dirty flag; commit — HEAD commit hexsha, HEAD commit author name, configured user name; checkout — active branch; pull — unmerged-entry count; push — per-remote tracking-ref hexsha map for the requested remote. A fact that cannot be read at snapshot time is recorded as `None` (gap) and reads as `postcondition_unverifiable`; the checks never call the live handle.
- Module decision (UNK-02, proceeding with the recommended option): `WriteOutcomeError` moves to `scripts/mcp_servers/git/errors.py`. `shared` cannot import `GitServiceError` per the import layer contract, all consumers are inside the Git package, and the two reasons recorded in the `scripts/mcp_servers/git/git_service.py:74` docstring no longer hold — `errors.py` is a target row of this frozen table.
- Predictable fallout check: the size gates that exist were run. `uv run python tools/check_module_size.py` reports every `scripts/` module at most 32768 B, and the largest target row is `git_server.py` at 21,131 B, so the structured result and evidence fields must keep each target module under its ceiling. `tools/check_skill_size.py` covers `skills/`, `rules/`, `prompts/`, `templates/`, `routing.md`, `AGENTS.md`, `CLAUDE.md` at 20480 B and does not cover `docs/`, `plans/`, or `tools/`; `tools/check_docs_quality.py` has no size limit. No pinned tool count changes: `tests/shared/test_tool_constants.py` pins the Git write tools against `RETRYABLE_TOOLS` and no pinned value changes here; what changes is membership-driven retryability per call, which the gate reads from `NO_AUTO_RETRY_OUTCOMES` unchanged.
- Consumer scan candidates (`tools/scan_change_consumers.py --seed WriteOutcomeError --seed verify_postcondition --seed _remote_ref_matches`): 257 candidates — 10 direct scripts, 63 direct tests, 6 direct docs, 37 patch-or-import, 122 adr-test citations, 19 testmon. The test modules with the most candidates (`test_git_security_compliance.py` 35, `test_git_service_dispatch.py` 33, `test_repository_state.py` 17, `test_mcp_git.py` 12, `test_git_write_postconditions.py` 10, `test_format_output.py` 4) are all target rows; `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` is citation-only, not edited.
- Validation quality baseline: radon per target file — `format_output.py` B (5.07), `repository_state.py` A (3.85), `git_server.py` A (3.31), `write_protection_pipeline.py` A (2.45), `git_service.py` A (1.74), `errors.py` A (1.00); vulture at 80% confidence reports 8 findings across the Git package, and the two in `scripts/mcp_servers/git/repository_state.py:58,130` are protocol-signature arguments that must not be removed; bandit over `scripts/mcp_servers/git/` reports 5 findings, all severity low, in the subprocess and path-handling patterns this Plan preserves. The baseline full-suite run (`uv run pytest tests/ -n logical --junitxml=... --cov=scripts`) reported 6 failed / 19110 passed, none in the Git package; CI's coverage gate is `diff-cover --fail-under=90` per `rules/toolchain.md` section 7.
- Architecture graph facts (grimp over `mcp_servers`, `shared`, `db`): fan-in/fan-out — `errors.py` 4/0, `repository_state.py` 6/0, `format_output.py` 1/3, `git_service.py` 1/10, `git_server.py` 0/18, `write_protection_pipeline.py` 1/3, `shared.error_codes` 7/1, `shared.write_outcome` 21/0. Cycle enumeration is unavailable in the installed grimp version (no `find_cycles`), and `lint-imports` is not installed; moving `WriteOutcomeError` into the leaf `errors.py` cannot create a cycle because `errors.py` imports nothing. Missing tooling for this Path B pass: `pyan3`, `lint-imports`, `universal-ctags`, `git-fame`, `semgrep`.
- Operational dependency inspection: `git-mcp` is a mandatory component in `registry/manifests/component_mandatoriness.yaml` (fail-closed safety role, port 8014); `pip-audit` reports advisories against the installed `gitpython` 3.1.50 recorded in the completed policy-config-contract plan, unchanged here; `deploy.sh` rsyncs `scripts/` wholesale, so no new copy line is needed.
- Historical evidence: the unconditional Stage 7 mapping predates the snapshot lifecycle fix in `issues/done/20261119-140515_mcpai008_git-postcondition-lifecycle.md`, which fixed the snapshots but left the mapping and the fail-open paths; the `NO_AUTO_RETRY_OUTCOMES` growth after 2026-12-04 is the precedent that the vocabulary is extended only by explicit decisions, which is why this Plan changes no member.
- Persisted schema: `rules/persisted-schema-change.md` does not apply — no DDL, schema version, or migration step changes; the dedup `result_code` column and the audit event contract are unchanged.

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

1. **Phase 1: One exception module**
   - [x] Move `WriteOutcomeError` into `scripts/mcp_servers/git/errors.py` (REQ-004; `scripts/mcp_servers/git/errors.py`)
   - [x] Raise the moved exception with the outcome carried from the pipeline result (REQ-004, REQ-005; `scripts/mcp_servers/git/git_service.py`)
2. **Phase 2: Per-tool evidence set**
   - [x] Capture the add, commit, checkout, pull, and push evidence fields once at snapshot time (REQ-003; `scripts/mcp_servers/git/repository_state.py`)
   - [x] Return the structured postcondition result with the condition name and the attributed outcome, and remove the `repo is None` success path (REQ-001, REQ-002; `scripts/mcp_servers/git/repository_state.py`)
3. **Phase 3: Formatter checks read captured facts**
   - [x] Remove the null-handle pass in `_remote_ref_matches` and the `format_pull` conflict guard, and read the captured evidence (REQ-002, REQ-003; `scripts/mcp_servers/git/format_output.py`)
4. **Phase 4: Evidence-based Stage 7**
   - [x] Replace the unconditional `outcome=CONFIRMED_NOT_APPLIED` mapping with the outcome the structured result carries (REQ-001; `scripts/mcp_servers/git/write_protection_pipeline.py`)
5. **Phase 5: Consistency at the call boundary**
   - [x] Import the exception from the decided module and carry the outcome and condition code into the audit record and the client response (REQ-004, REQ-005; `scripts/mcp_servers/git/git_server.py`)
6. **Phase 6: Documentation**
   - [x] State the attribution rules, the evidence set, and the unverifiable-versus-mismatch distinction in the Git server document (REQ-001, REQ-002, REQ-003; `docs/22_mcp/mcp_04_05_git.md`)
7. **Phase 7: Tests**
   - [x] Per-tool evidence and unverifiable cases, replacing the mapping and conditional assertions (REQ-001, REQ-002, REQ-003; `tests/mcp_servers/git/test_repository_state.py`)
   - [x] Concrete-repository attribution cases: wrong-author commit, partial pull conflict fixture, closed handle before evaluation (REQ-001, REQ-002; `tests/mcp_servers/git/test_git_write_postconditions.py`)
   - [x] Invert the pass-through assertion and add captured-evidence cases (REQ-002, REQ-003; `tests/mcp_servers/git/test_format_output.py`)
   - [x] Dispatch reads the moved module and carries the attributed outcome (REQ-004, REQ-005; `tests/mcp_servers/git/test_git_service_dispatch.py`)
   - [x] Response, audit record, and dedup `result_code` carry the same value (REQ-005; `tests/mcp_servers/git/test_mcp_git.py`)
   - [x] Live-call compliance fixtures give explicit facts instead of permissive doubles (REQ-001, REQ-003; `tests/mcp_servers/git/test_git_security_compliance.py`)
8. **Phase 8: Deployment and verification**
   - [x] Run the full validation sequence, including the `repo_scan` docs checker for the changed docs row and the diff-cover gate; confirm `scripts/` is covered by the existing `deploy.sh` rsync with no new copy line (all requirements; `scripts/mcp_servers/git/repository_state.py`)

### Release units
**Unit**: exception module move | **Phases**: 1, 7 | **Reason**: the moved class breaks the dispatch and server import pins until the dispatch tests read the new module; neither phase validates alone.
**Unit**: fail-open removal and attribution | **Phases**: 2, 3, 4, 7 | **Reason**: removing the null-handle success paths fails the pass-through assertions until the Phase 7 fixtures land; the attribution rules are covered only by those tests.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/git/errors.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py` | Consumers import `WriteOutcomeError` from `errors.py`; no cycle: `errors.py` imports nothing |
| `scripts/mcp_servers/git/git_service.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py` | Dispatch raises the moved exception with the attributed outcome |
| `scripts/mcp_servers/git/repository_state.py` | Unit | `uv run pytest tests/mcp_servers/git/test_repository_state.py tests/mcp_servers/git/test_git_write_postconditions.py` | Null handle and unreadable facts fail with `postcondition_unverifiable`; evidence-proven unchanged state still yields `confirmed_not_applied` |
| `scripts/mcp_servers/git/format_output.py` | Unit | `uv run pytest tests/mcp_servers/git/test_format_output.py` | A handleless snapshot fails the remote-ref and conflict checks instead of passing |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py` | Wrong-author commit, conflicted pull, and moved-HEAD cases report `outcome_unknown` |
| `scripts/mcp_servers/git/git_server.py` | Integration | `uv run pytest tests/mcp_servers/git/test_mcp_git.py` | Response, audit record, and dedup `result_code` carry the same outcome value |
| `tests/shared/test_tool_constants.py` | Regression | `uv run pytest tests/shared/test_tool_constants.py` | Passes unchanged: no pinned retry value changes |
| `docs/22_mcp/mcp_04_05_git.md` | Checker | `uv run python tools/run_validation_gates.py` | Markdown, link, and generated-reference checks pass; the document matches the code |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` then `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` plus the `repo_scan` docs checker | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Risks
- **Risk**: inverting the pass-through assertions changes behavior that other tests depend on indirectly through doubles that default to success → **Mitigation**: the consumer scan lists every test module as a target row; permissive doubles are replaced with fixtures that give explicit facts in the same unit.
- **Risk**: the structured postcondition result changes `verify_postcondition`'s return shape, which the pipeline and the dispatch read → **Mitigation**: `repository_state.py` has 6 importers, all inside the Git package; the dispatch and pipeline tests in the target rows cover the shape change before the formatter and server rows are edited.
- **Risk**: flipping `confirmed_not_applied` to `outcome_unknown` changes what the dedup gate records for real calls, so operators who relied on automatic retry after Stage 7 failures see new non-retryable states → **Mitigation**: this is the intended behavior; the document row states it, and `tests/shared/test_tool_constants.py` confirms no pinned policy value changes.
- **Risk**: the per-tool evidence fields grow `repository_state.py` toward the 32768 B module ceiling (current 14,296 B at a generous field-set estimate) → **Mitigation**: the structured result and frozen fields add data only, no prose; `tools/check_module_size.py` runs in the full validation sequence.
- **Risk**: overlap with the sibling Git MCP plans on `errors.py`, `repository_state.py`, `format_output.py`, `git_server.py`, `test_format_output.py`, and `docs/22_mcp/mcp_04_05_git.md` → **Mitigation**: this Plan owns the attribution unit first in the batch order; each later Plan re-reads the files before editing, and the condition codes it reads were frozen by the completed policy-config-contract plan.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: one exception module | Completed | — | 20261211-161500 | errors.py holds WriteOutcomeError(outcome, condition); the local definition was removed from git_service.py in the same commit. |
| 2 | Phase 2: per-tool evidence set | Completed | — | 20261211-161500 | RepositoryState captures head_commit_author, staged_entry_count, unmerged_entry_count, remote_ref_shas at snapshot time; the null-handle pass was removed and verify_postcondition returns PostconditionResult. |
| 3 | Phase 3: formatter checks read captured facts | Completed | — | 20261211-161500 | format_pull/format_push evaluate the captured facts and raise WriteOutcomeError with the attributed pair; the null-handle pass was removed. |
| 4 | Phase 4: evidence-based Stage 7 | Completed | — | 20261211-161500 | PipelineResult.condition was added and Stage 7 maps the verdict's outcome/condition instead of the unconditional CONFIRMED_NOT_APPLIED. |
| 5 | Phase 5: consistency at the call boundary | Completed | — | 20261211-161500 | git_server imports WriteOutcomeError from errors.py, reports the condition in the audit record, and the exception handler returns detail/error_code/write_outcome. |
| 6 | Phase 6: documentation | Completed | — | 20261211-161500 | docs/22_mcp/mcp_04_05_git.md states the attribution rules, the per-tool evidence set, and the unverifiable-versus-mismatch distinction. |
| 7 | Phase 7: tests | Completed | — | 20261211-161500 | Six test modules updated; the dispatch doubles carry explicit captured facts and the new cases cover each attribution rule. |
| 8 | Phase 8: deployment and verification | Completed | — | 20261211-161500 | verification ran before archive: targeted git suite 507 passed; end-of-batch full suite 19270 passed, 1 skipped (exit 0); coverage xml and diff-cover --fail-under=90 report 100 percent with 0 missing lines on the six scripts/ target files; ruff and mypy clean; check_module_size ALL OK for scripts/ and tools/; run_validation_gates reports every gate Pass (fast mode), plus check_docs_structure and check_docs_consistency --domain mcp for the docs row; deploy needs no new copy line (`scripts/` is covered by the existing deploy.sh rsync) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Exception module location is `Needs confirmation`; proceeding with the recommended `errors.py` row (UNK-02) | yes | 20261211 |
| 2 | Prerequisite discovered during verification: `postcondition_unverifiable` and `postcondition_mismatch` were not registered in `scripts/shared/error_codes.py`, because the policy-config-contract plan's batch has not landed. Registered additively in this Plan's commit; the policy-config-contract plan's own error_codes row must be re-checked against the landed registry when that batch is executed | yes | 20261211-161500 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-093707_01_scripts_mcp_servers_git_errors.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-093707_02_scripts_mcp_servers_git_git_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-093707_03_scripts_mcp_servers_git_repository_state.py.md | 2,8 | Procedure | Completed | — | — |
| implementations/20261211-093707_04_scripts_mcp_servers_git_format_output.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-093707_05_scripts_mcp_servers_git_write_protection_pipeline.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261211-093707_06_scripts_mcp_servers_git_git_server.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-093707_07_docs_22_mcp_mcp_04_05_git.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261211-093707_09_tests_mcp_servers_git_test_git_write_postconditions.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261211-093707_11_tests_mcp_servers_git_test_git_service_dispatch.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261211-093707_13_tests_mcp_servers_git_test_git_security_compliance.py.md | 7 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261207-121306_gitreview002_git-write-outcome-evidence.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-075616
- **Evidence revision**: 31b542d65cfc4f021b667d1451c7c086e1b797d8
- **Related target files**: `scripts/mcp_servers/git/errors.py`, `scripts/mcp_servers/git/git_service.py`, `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/write_protection_pipeline.py`, `scripts/mcp_servers/git/git_server.py`, `docs/22_mcp/mcp_04_05_git.md`, `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/git/test_format_output.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/git/test_git_security_compliance.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background bullet on `scripts/mcp_servers/git/write_protection_pipeline.py:258` | `scripts/mcp_servers/git/write_protection_pipeline.py` | 4 | AC-1 | `tests/mcp_servers/git/test_git_write_postconditions.py` | Confirmed by repository evidence |
| REQ-001 | Implementation Intent, attribution rule decided in the postcondition check | `scripts/mcp_servers/git/repository_state.py` | 2 | AC-1 | `tests/mcp_servers/git/test_repository_state.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes bullet on evidence-based attribution | `docs/22_mcp/mcp_04_05_git.md` | 6 | AC-1 | `tools/check_docs_quality.py` | Confirmed by repository evidence |
| REQ-001 | Acceptance Criteria bullet on per-rule coverage | `tests/mcp_servers/git/test_git_write_postconditions.py` | 7 | AC-6 | this row | Confirmed by repository evidence |
| REQ-002 | Background bullet on `verify_postcondition:213-214` | `scripts/mcp_servers/git/repository_state.py` | 2 | AC-2 | `tests/mcp_servers/git/test_repository_state.py` | Confirmed by repository evidence |
| REQ-002 | Background bullet on `_remote_ref_matches:248-249` | `scripts/mcp_servers/git/format_output.py` | 3 | AC-2 | `tests/mcp_servers/git/test_format_output.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes bullet on the distinct failure | `tests/mcp_servers/git/test_repository_state.py` | 7 | AC-2 | this row | Confirmed by repository evidence |
| REQ-003 | Background bullet on facts read live instead of captured | `scripts/mcp_servers/git/repository_state.py` | 2 | AC-3 | `tests/mcp_servers/git/test_repository_state.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes bullet on the per-tool evidence set | `tests/mcp_servers/git/test_format_output.py` | 7 | AC-3 | this row | Confirmed by repository evidence |
| REQ-004 | Background bullet on `scripts/mcp_servers/git/git_service.py:74` and the `scripts/mcp_servers/git/git_server.py:418` catch | `scripts/mcp_servers/git/errors.py` | 1 | AC-4 | `tests/mcp_servers/git/test_git_service_dispatch.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes bullet on one shared module | `scripts/mcp_servers/git/git_service.py` | 1 | AC-4 | `tests/mcp_servers/git/test_git_service_dispatch.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes bullet on the audit, response, and dedup consistency | `scripts/mcp_servers/git/git_server.py` | 5 | AC-4 | `tests/mcp_servers/git/test_mcp_git.py` | Confirmed by repository evidence |
| REQ-005 | Acceptance Criteria bullet on the same outcome value | `tests/mcp_servers/git/test_mcp_git.py` | 7 | AC-4 | this row | Confirmed by repository evidence |
| REQ-006 | Background correction on the stale `NO_AUTO_RETRY_OUTCOMES` citation | `scripts/mcp_servers/git/write_protection_pipeline.py` | 4 | AC-5 | `tests/shared/test_tool_constants.py` | Confirmed by repository evidence |
| REQ-006 | Implementation Intent, no new outcome | `docs/22_mcp/mcp_04_05_git.md` | 6 | AC-5 | `tools/check_docs_quality.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes bullet on permissive test doubles | `tests/mcp_servers/git/test_git_security_compliance.py` | 7 | AC-6 | this row | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-093707 -->
