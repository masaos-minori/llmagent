# Plan: shellmcp006 — Current-contract wording for the shell module and tests, plus the removals caller analysis proves

## Goal

Make the shell source docstrings, the shell test docstrings and section comments state only the
current contract, remove the one piece of constructor state that caller analysis proves unused, and
confirm that the superseded-behavior test replacements and the duplicate timeout-kill paths are
already owned by the five earlier Plans rather than re-implemented here.

## Priority

Low

## Scope

- **In-Scope**: `REQ-001..REQ-014` — the identifier and provenance cleanup in the three shell source
  modules and the eight shell test modules; the unused `SubprocessRunner` constructor parameter; the
  docstring-baseline sync that follows a rewritten docstring; the rule that a test module docstring
  names the real file it documents; the caller-analysis note for every removal; the verification pass
  over the documentation and generated-reference gates; and the stop condition when an earlier work
  package has not landed.
- **Out-of-Scope**: any behavior change beyond removing proven-dead code, which the Issue forbids;
  the duplicate kill-path removals, the superseded-characterization-test replacements, the audit-event
  content, the preview parity, and the readiness derivation, which the five frozen shell Plans already
  own; every `docs/22_mcp/` shell row, which those Plans also own — this Plan changes no documentation
  file and runs the documentation gates over them; `config/shell_mcp_server.toml`, whose comments
  contain no internal identifier and whose rewrite belongs to the shellmcp001 Plan's row; the Runtime
  Tool Registry diagnostics issue and the MCP-wide dedup re-dispatch issue themselves; the unused
  `tool_name` parameter in `_shell_tool_availability`, which the shellmcp001 Plan's row already owns.
- **Dependencies**: this Plan cannot be executed before the five earlier Plans have landed, because the
  tests it judges are the ones those Plans rewrite; the Issue's AI Implementation Instruction requires
  stopping and reporting when an earlier work package has not landed, so that condition is recorded as
  the blocking direction rather than as a change this Plan makes. The two shared issues the Issue asks
  to link are not filed, so the link cannot be recorded from this Plan; see `UNK-01`.
  - **Depends on**: plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md | phase all | the pass-through and `PATH`-override pins it replaces, and the unused `tool_name` removal, are that Plan's rows
  - **Depends on**: plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md | phase all | the duplicate kill paths on `SubprocessRunner` and the `ShellService` wrapper are that Plan's rows
  - **Depends on**: plans/20261207-091718_shellmcp003_shell-audit-writer-events.md | phase all | the audit-record wording in the shell test docstrings is that Plan's row
  - **Depends on**: plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md | phase all | the dry-run pins and the audit-rewrite assertions are that Plan's rows
  - **Depends on**: plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md | phase all | the `sh` readiness pin, the `subprocess_runner` argument assertions, and the shell documentation rows are that Plan's rows

## Background

Evidence verified at `9623230ea482ea6e6c646ace35fcb34f0217b939` (the shellmcp005 evidence revision;
re-verified for this Plan at the revision recorded in Traceability). Path B analysis in four parts.

Identifier and provenance inventory (full search of the shell source and the shell test directory; the
Issue's "exact set must be found by search" resolves to this set):

- `scripts/mcp_servers/shell/shell_server.py:12` `(plan auditsql003 row 33)`, `:203` `(Plan row 32)`,
  `:256` `(Plan row 24, REQ-009)`, `:274` `(AC-003)`.
- `scripts/mcp_servers/shell/shell_service.py:399` `(Plan row 33, REQ-001)`; the module docstring lines
  6 and 9-11 state a dependency direction with retired module names (`shell_mcp_models`,
  `shell_mcp_service`, `shell_mcp_server`) and a split layout naming `service_static_helpers.py`, while
  the file that exists is `scripts/mcp_servers/shell/shell_service_static_helpers.py`.
- Shell test modules: `tests/mcp_servers/shell/test_shell_command_arg_contract.py:4,57,77,97,139,176`;
  `test_shell_health_posture.py:4,53,91,117` (`:91` cites "view row 42");
  `test_shell_mcp_service.py:49,264,342,350` (`:264` cites "row 07", `:342` cites "row 3");
  `test_shell_security_validation.py:56`; `test_shell_server_auth.py:3`;
  `test_shell_server_endpoints.py:38`; `test_shell_mcp_service.py:2` names `tests/test_shell_mcp_service.py`,
  which is not the file's path.

No date appears in any shell source file or shell test module (search for `2025`/`2026` returned no
match), so the Issue's date item has nothing to remove. `config/shell_mcp_server.toml` comments contain
no plan, requirement, or acceptance identifier.

Documentation and generated output:

- `uv run python tools/check_docs_content_policy.py` and `uv run python tools/check_docs_quality.py`
  report no issue, and `uv run python tools/check_compat_shims.py --check-removed-names
  --check-doc-symbols` passes, so the shell documentation sections already carry no implementation-history
  narrative, internal identifier, or resolved alternative. `uv run python tools/check_docs_consistency.py
  --domain mcp` reports two warnings unrelated to shell.
- The generated regions that can carry a shell fact are the port-tool-reference guard in
  `docs/22_mcp/mcp_01_tool_ownership_matrix.md` (source `registry/manifests/mcp_endpoints.yaml`, written by
  `tools/generate_reference_table.py`) and the ADR graph guards in `docs/10_adr/adr_01_index.md`
  (`tools/generate_adr_authority.py`, whose `invariant_coverage` guard reads
  `registry/manifests/invariant_coverage.yaml`, which names `tests/mcp_servers/shell/test_shell_server_auth.py`
  at line 317). No generator emits a shell test name into a document: shell test names in documentation are
  prose "Proven by" citations. `uv run python tools/generate_reference_table.py --check` reports no drift, so
  the Issue's claim that the shell sections are generator-produced is unconfirmed, and the only surviving
  obligation is "fix at the source manifest and regenerate, never hand-edit a guard region".
- `shell_audit.log` is still stated in `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:92,101,108` and
  in `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md:36`. The `mcp_04_02` row belongs to the shellmcp003
  Plan (its row 10); the `mcp_06_06` row does not — shellmcp003 has no row for that file. It belongs to the
  Frozen auditsql004 Plan (`plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`, row 23) and to the
  documentation-synchronization scope of `issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md`, which
  has no Plan of its own. Corrected in Step 3a on 2026-12-07; this Plan re-runs the search at execution time and
  does not re-decide either row.

Architecture (import graph): `uv run lint-imports` reports 10 contracts kept and 0 broken.
`scripts/mcp_servers/shell/shell_models.py` is named in the `.importlinter` contract group at line 89, and the
shell modules sit in the `mcp_servers` layer. Comment and docstring normalization adds no import; the single
code change (a constructor parameter) adds none either, so no contract is affected.

Dependency graph (caller analysis for the candidate removals):

- `SubprocessRunner.kill_timed_out_process` (`scripts/mcp_servers/shell/subprocess_runner.py:42-52`) has one
  caller: the `ShellService._kill_timed_out_process` wrapper (`scripts/mcp_servers/shell/shell_service.py:435-437`),
  which itself has no caller. The production path is the policy-aware private method
  (`scripts/mcp_servers/shell/subprocess_runner.py:89-113`), called at line 85. Both definitions are already
  assigned to the shellmcp002 Plan, and the pins at `tests/mcp_servers/shell/test_subprocess_runner.py:45-62`
  are removed with them, so this Plan removes neither.
- `SubprocessRunner.__init__` (`scripts/mcp_servers/shell/subprocess_runner.py:22-35`) takes `timeout_sec` at
  line 26 and stores no attribute for it; every timeout value comes from the per-call parameter at line 59
  (used at lines 76 and 82). Construction sites are `scripts/mcp_servers/shell/shell_service.py:309` and
  `tests/mcp_servers/shell/test_subprocess_runner.py:29`. The parameter is the only state the Issue's "unused
  constructor state" claim proves.
- Importers of `scripts/mcp_servers/shell/shell_service.py`: `scripts/mcp_servers/shell/shell_server.py:58`,
  `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py:94`,
  `tests/mcp_servers/shell/test_shell_mcp_service.py:28,716`, `tests/agent/test_security_audit_config_isolation.py:31`.
  Importers of `scripts/mcp_servers/shell/shell_server.py`: `tests/mcp_servers/shell/test_shell_health_posture.py:19`,
  `tests/mcp_servers/shell/test_shell_server_endpoints.py:28`, and the server base class through
  `app_module`. Importers of `scripts/mcp_servers/shell/subprocess_runner.py`: `scripts/mcp_servers/shell/shell_service.py`
  and `tests/mcp_servers/shell/test_subprocess_runner.py:23`.

Historical: 30-day churn for the shell scope is `tools/check_docstrings_baseline.txt` 9,
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` 8, `tests/mcp_servers/shell/test_shell_server_endpoints.py` 6,
`scripts/mcp_servers/shell/shell_server.py` 6, `scripts/mcp_servers/shell/shell_service.py` 2,
`tests/mcp_servers/shell/test_shell_mcp_service.py` 2, one commit each for `test_shell_command_env.py`,
`test_shell_command_arg_contract.py`, and `scripts/mcp_servers/shell/shell_tools.py`; zero for the other test
modules. Bus factor is recorded per row in Affected areas. The two archived cleanups re-verify as: the
subprocess-runner issue's first claim (duplicate kill paths) is still true, its second claim is stale because
`self._timeout_sec` is not stored — the remaining dead part is the unused constructor parameter — and its third
claim is resolved; the `shutil` hoist issue is resolved (`import shutil` is at module level and used at
`scripts/mcp_servers/shell/shell_server.py:153`).

Operational dependency inspection: `http_port = 8009` is declared at
`scripts/mcp_servers/shell/shell_server.py:258` and no process listens on it on this host, so no running
service is affected by a comment change. The audit store uses `PRAGMA journal_mode=WAL` and a bounded
`busy_timeout` (`scripts/audit_store/store.py:162-165`; `scripts/shared/mcp_dedup.py:182`); this Plan changes no
write path, so no lock behavior is affected. No dependency is added or upgraded, so `pip-audit` is not part of
this Plan's pass. `tests/conftest.py:356-364` shims `shutil.which` to report Firejail present, and no test runs
a real sandboxed process; that is the shellmcp005 Plan's scope, not this Plan's.

Baseline validation state for this scope: shell tests 147 passed; coverage of `scripts/mcp_servers/shell/` 96%
(`shell_service.py` 91%, missing lines 432-433, 437, 576, 583 — the two dead definitions and the audit paths);
`radon cc` maximum grade D at `_validate_arg_shape` (score 22); `bandit` 0 Medium, 0 High, 1 Low (B404 at
`scripts/mcp_servers/shell/shell_service.py:55`); `vulture --min-confidence 80` reports only
`scripts/mcp_servers/shell/shell_server.py:113` (already assigned to the shellmcp001 Plan);
`tools/check_test_taxonomy.py` reports no finding for the shell directory.

## Problem

Three shell source comments and eight shell test modules state provenance — a plan row, a requirement
number, or an acceptance-criterion number — instead of the behavior they define, one test docstring names a
file that does not exist, one test section comment points at a plan row that is not this Plan's, and the
`SubprocessRunner` constructor takes a value nothing reads. `tools/check_docstrings_baseline.txt` records the
docstrings this Plan may rewrite, so a rewrite that changes a docstring's conformity leaves a stale entry and
fails the checker. The Issue's other claims are already owned elsewhere, and the two shared issues it asks this
Plan to link have never been filed with evidence.

## Reason for Change

Cleanup is safe only after the behavior it removes has been replaced, so it runs last. The provenance wording
is what makes a shell test read as a record of an old plan rather than as the contract, and the stale docstring
names point at modules that no longer exist. Priority Low: no new capability and no independent risk.

## Implementation Intent

- A shell source comment states the behavior it governs; a plan-row, requirement, or acceptance identifier is
  removed from it.
- A test module docstring names the real path of the module it documents, and a section comment names the
  behavior it pins. Where the module carries the `contract` taxonomy marker, the requirement citation is kept in
  a form `tools/check_test_taxonomy.py` accepts — a requirement number, an Accepted ADR path, an archived
  backlog issue path, or a path registered in the Canonical Source Registry — so the removal of provenance does
  not create a `contract-without-citation` finding.
- A characterization test is replaced only when a frozen Plan has already changed the behavior it pins, and it
  is never deleted without a replacement; where that replacement is already a row of another Plan, this Plan does
  not re-implement it.
- Code is removed only when caller analysis proves no caller, and every removal carries a caller-analysis note.
- Generated documentation is corrected at the manifest or generator and regenerated; no guard region is hand-edited.

## Requirements

- `REQ-001`: the three shell source modules state the current contract in their comments and docstrings, with no
  plan-row, requirement, or acceptance-criterion identifier in them.
- `REQ-002`: a module docstring's dependency-direction and split-layout statement names only files that exist
  today.
- `REQ-003`: every shell test module docstring names the real repository path of the module it documents.
- `REQ-004`: shell test section comments name the behavior they pin; a module marked `contract` keeps a
  requirement citation in a checker-accepted form.
- `REQ-005`: a characterization test is replaced by a fail-closed contract test only when a frozen Plan has
  already changed the behavior it pins, and no characterization test is deleted without a replacement.
- `REQ-006`: code is removed only after caller analysis proves it unused, and each removal records the search
  results as a caller-analysis note.
- `REQ-007`: the unused `SubprocessRunner` constructor parameter is removed, and both construction sites — the
  production call at `scripts/mcp_servers/shell/shell_service.py:309-312` and the test helper — are updated in the
  same commit.
- `REQ-008`: `tools/check_docstrings_baseline.txt` stays consistent with the rewritten docstrings: no stale entry
  remains, and an entry is removed only when the docstring becomes conforming.
- `REQ-009`: current shell documentation contains no implementation-history narrative, date, plan name, or internal
  identifier; the documentation checks are re-run at execution time rather than assumed from the earlier issues'
  results.
- `REQ-010`: generated documentation is corrected at its source manifest or generator and regenerated; no
  generated region is hand-edited.
- `REQ-011`: a removed shell setting or audit-file behavior is absent from current guides and examples, verified by
  a search re-run at execution time against the overlapping audit and editorial-cleanup issues.
- `REQ-012`: current schema versions, stable error codes, state names, and approved ADR invariants are preserved,
  and no behavior changes beyond removing proven-dead code.
- `REQ-013`: the validation gates run over the touched scope: the docstring checker, the test-taxonomy gate, the
  documentation content, quality, structure and consistency checks, the generated-reference drift check, and the
  full `rules/toolchain.md` sequence.
- `REQ-014`: the Runtime Tool Registry diagnostics issue and the MCP-wide dedup re-dispatch issue are filed
  separately with evidence before this Plan links them; until then the link stays Needs-Confirmation and this Plan
  implements no behavior for them.

## Implementation Target Files

**Freeze status**: Frozen (Step 8's Implementation Target Files Validation passed at 20261207-122723: every row
names one existing file path, every Repository Evidence cell cites a location verified at the revision recorded in
Traceability, and every Validation Status cell is `Verified`.)

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/shell/shell_service.py` | Modify: the module docstring states the split layout with the file names that exist today, the audit-append docstring states the behavior instead of a plan-row citation, and the construction call at lines 309-312 stops passing the parameter row 3 removes | Provenance wording is what makes the docstring read as a record of an earlier plan, and the layout statement names modules that no longer exist; the construction site must change with the parameter or the call fails | REQ-001, REQ-002, REQ-006, REQ-007, REQ-012 / AC-2, AC-3 | `(Plan row 33, REQ-001)` at line 399; the docstring lines 6 and 9-11 name `shell_mcp_models`, `shell_mcp_service`, `shell_mcp_server`, and `service_static_helpers.py`; the `timeout_sec` argument is at lines 309-312; the duplicate kill wrapper at 435-437 is the shellmcp002 Plan's row, so it is not removed here | — | Verified |
| `scripts/mcp_servers/shell/shell_server.py` | Modify: the four plan-row, requirement, and acceptance-criterion citations in the module docstring and the dispatch and server-key comments state the behavior instead | Four comments carry a plan row or an acceptance id; the unused `tool_name` parameter is the shellmcp001 Plan's row and is not removed here | REQ-001, REQ-012 / AC-1 | `(plan auditsql003 row 33)` at line 12, `(Plan row 32)` at 203, `(Plan row 24, REQ-009)` at 256, `(AC-003)` at 274 | — | Verified |
| `scripts/mcp_servers/shell/subprocess_runner.py` | Modify: remove the constructor parameter nothing reads; the module docstring's dependency-direction statement is left as the current import fact | Caller analysis shows `timeout_sec` is never stored and every timeout comes from the per-call parameter | REQ-006, REQ-007, REQ-012 / AC-3, AC-4 | `timeout_sec` is a parameter at line 26 with no `self._timeout_sec` assignment; the value is read only from the per-call parameter at line 59 (used at 76, 82); construction sites are `scripts/mcp_servers/shell/shell_service.py:309` and `tests/mcp_servers/shell/test_subprocess_runner.py:29`; the cross-reference narrative at lines 43-47 is inside `kill_timed_out_process`, which the shellmcp002 Plan's row removes, so no wording is changed here | `tests/mcp_servers/shell/test_subprocess_runner.py` | Verified |
| `tests/mcp_servers/shell/test_shell_command_arg_contract.py` | Modify: the module docstring and the six section headings name the contract they enforce instead of requirement ids | The headings carry `(REQ-001)`, `(REQ-002)`, `(REQ-004)` provenance markers | REQ-003, REQ-004 / AC-1, AC-5 | Lines 4, 57, 77, 97, 139, 176; the module carries no taxonomy marker and is outside `tools/check_test_taxonomy.py`'s classified areas, so no citation is required after the ids are removed | — | Verified |
| `tests/mcp_servers/shell/test_shell_command_env.py` | Modify: the module docstring states the environment contract without a provenance marker; the `PATH`-override case is left to the shellmcp001 Plan's row | The file is the shellmcp001 Plan's row for the override assertion, so only its wording is this Plan's work | REQ-003, REQ-004, REQ-005 / AC-1, AC-5 | `test_shell_command_env.py:101` is the override assertion the shellmcp001 Plan replaces; the docstring at line 1 carries no id | — | Verified |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Modify: the docstring names the real module path, and the four row or requirement citations in the section comments state the behavior; the module keeps its `contract` citation in an accepted form | The docstring names `tests/test_shell_mcp_service.py`, which is not the file, and `pytestmark = pytest.mark.contract` at line 39 makes the citation a checker requirement | REQ-003, REQ-004, REQ-005 / AC-1, AC-5, AC-6 | `tests/test_shell_mcp_service.py` at line 2; citations at lines 49, 264 ("row 07"), 342 ("row 3"), 350; `test_no_filters_returns_env_unchanged` at line 118 is the pass-through the Issue names, and no frozen Plan changes the env-filter semantics it pins (see `UNK-02`) | — | Verified |
| `tests/mcp_servers/shell/test_shell_health_posture.py` | Modify: the module docstring and the three cited acceptance or row markers state the behavior | Lines 4, 53, 91, 117 carry `REQ` ids, `AC-002`, `AC-003`, and a reference to "view row 42"; the `sh` readiness pin and the readiness cases are the shellmcp005 Plan's row | REQ-003, REQ-004, REQ-005 / AC-1, AC-5 | Lines 4, 53, 91, 117 as recorded in the Background inventory | — | Verified |
| `tests/mcp_servers/shell/test_shell_security_validation.py` | Modify: the cited requirement id in the docstring states the behavior | Line 56 carries `(REQ-005)`; the startup-support cases are the shellmcp005 Plan's row | REQ-003, REQ-004, REQ-005 / AC-1, AC-5 | Line 56; `tests/conftest.py:356-364` and the patch at line 34 belong to the shellmcp005 Plan | — | Verified |
| `tests/mcp_servers/shell/test_shell_server_auth.py` | Modify: the module docstring states the authentication and startup contract without the requirement ids | The three requirement ids in the docstring are provenance, and this module is the only shell test file no earlier Plan owns | REQ-003, REQ-004 / AC-1, AC-5 | Line 3 `(REQ-003, REQ-004, REQ-006)`; the module is named by `registry/manifests/invariant_coverage.yaml:317`, so the manifest reference stays | — | Verified |
| `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Modify: the module docstring and the audit-fixture docstring state the wiring behavior instead of a plan row and requirement id | Lines 38 and the module docstring carry `(Plan row 24, REQ-001)`; the dispatch payload and schema assertions are the shellmcp001 and shellmcp004 Plans' rows | REQ-003, REQ-004, REQ-005 / AC-1, AC-5 | Line 38; the module is outside the classified areas and carries no taxonomy marker, so no citation is required after removal | — | Verified |
| `tests/mcp_servers/shell/test_subprocess_runner.py` | Modify: the helper that builds the runner stops passing the removed parameter, and the two test-name headings state the behavior they pin | The helper is the only test caller of the constructor, so it must change in the same commit as the parameter; the headings describe the two kill paths, one of which the shellmcp002 Plan removes | REQ-004, REQ-006, REQ-007 / AC-3, AC-4, AC-5 | `_make_runner` passes `timeout_sec=5` at lines 30-36; the public-path pins are at lines 45-62 and are removed with the shellmcp002 Plan's row; the argument-contract assertions are the shellmcp005 Plan's row | — | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: the entries for the two shell source files are updated only if a rewrite changes the docstring's conformity | A baseline entry whose violation no longer exists is stale and fails the checker, so the rewrite and the baseline move together | REQ-008 / AC-7 | Lines 193 and 194 record `mcp_servers/shell/shell_server.py` (`missing separator`) and `mcp_servers/shell/shell_service.py` (`empty description`); `tools/check_docstrings.py` treats a stale entry as a failure | — | Verified |

## Reference Files

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md` | Its rows own the pass-through, `PATH`-override, and unused `tool_name` work this Plan must not re-implement | REQ-005; rows 4, 6, 16, 17, 18 |
| `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md` | Its rows own the duplicate kill-path removals on `scripts/mcp_servers/shell/subprocess_runner.py` and `scripts/mcp_servers/shell/shell_service.py` | REQ-006; rows 6, 7 |
| `plans/20261207-091718_shellmcp003_shell-audit-writer-events.md` | Its rows own the audit-record wording in the shell test docstrings and the shell documentation audit statements | REQ-005, REQ-011 |
| `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md` | Its rows own the dry-run pins and the schema assertions in the shell test files | REQ-005 |
| `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md` | Its rows own the `sh` readiness pin, the `subprocess_runner` argument assertions, the taxonomy marker for the integration module, and every shell documentation row | REQ-005, REQ-009 |
| `skills/DESIGN.md` | The Docs content policy section is the rule that current-specification documentation must not carry implementation-history content | REQ-001, REQ-009 |
| `tools/check_test_taxonomy.py` | The accepted citation forms and the classified-area scope decide which requirement citation a test module may keep | REQ-004 |
| `tools/check_docstrings.py` | The standard docstring format and the stale-entry rule for the baseline | REQ-002, REQ-008 |
| `tools/generate_reference_table.py` | The guard regions that a generated shell fact can enter and the drift check | REQ-010 |
| `registry/manifests/invariant_coverage.yaml` | The manifest that names `tests/mcp_servers/shell/test_shell_server_auth.py` and feeds the generated ADR index region | REQ-010 |
| `config/documentation_canonical_sources.toml` | The Canonical Source Registry the taxonomy checker reads for an accepted citation path | REQ-004 |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Read only: the shell section is the row the five earlier Plans own, and its `shell_audit.log` statements are checked by this Plan without editing | REQ-009, REQ-011 |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Read only: it still names `shell_audit.log`, so the execution-time search must re-check it | REQ-011 |
| `issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md` | The overlapping audit-removal issue whose results must not be assumed | REQ-011 |
| `issues/20261201-180802_editdocs004_docs-editorial-cleanup.md` | The overlapping editorial-cleanup issue whose results must not be assumed | REQ-009, REQ-011 |
| `issues/done/20260816-160000_shell_subprocess_runner_dead_code_cleanup.md` | The archived cleanup whose three claims are re-verified by this Plan | REQ-006, REQ-007 |
| `issues/done/20260816-160000_shell_server_shutil_import_hoist.md` | The archived cleanup re-verified as resolved | REQ-006 |

## Acceptance Criteria

- `AC-1`: no shell test module requires behavior a frozen Plan has superseded, and every characterization test
  still present is either not superseded or is already a row of a frozen Plan (`REQ-005`).
- `AC-2`: the shell source docstrings and comments, and the shell test docstrings and section comments, contain no
  plan name, plan row, requirement id, or acceptance id; every test docstring names a real file, and the module
  docstring's layout statement names only files that exist today (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`).
- `AC-3`: the only shell code removed is the `SubprocessRunner` constructor parameter, and the removal is
  supported by the caller-analysis note in this Plan (`REQ-006`, `REQ-007`).
- `AC-4`: the shell test directory passes with the helper updated in the same commit as the parameter (`REQ-007`).
- `AC-5`: the test-taxonomy gate reports no finding, and the contract-marked shell module keeps an accepted
  requirement citation (`REQ-004`).
- `AC-6`: the docstring checker passes with no stale baseline entry (`REQ-008`).
- `AC-7`: the documentation content, quality, structure and consistency checks, the internal-link check, the
  removed-name check, and the generated-reference drift check pass, with no hand-edited generated region
  (`REQ-009`, `REQ-010`, `REQ-013`).
- `AC-8`: the execution-time search finds no removed shell setting or audit-file behavior in a current guide, or
  reports the finding to the owning Plan instead of editing it (`REQ-011`).
- `AC-9`: current schema versions, stable error codes, state names, and approved ADR invariants are unchanged, and
  `lint-imports` reports no broken contract (`REQ-012`, `REQ-013`).
- `AC-10`: the two shared issues are either filed with evidence and linked, or recorded as Needs-Confirmation with
  no behavior invented for them (`REQ-014`).

## Tests

- `REQ-003`, `REQ-004`, `REQ-007`: `uv run pytest tests/mcp_servers/shell -q` — the eight shell test modules pass
  after the wording change and the helper change, with no assertion weakened; baseline 147 passed.
- `REQ-005`: no test is deleted; for each superseded pin, the replacement is the row of the frozen Plan that owns
  it, and the stop condition is exercised when that Plan has not landed.
- `REQ-006`, `REQ-012`: `uv run vulture scripts/ --min-confidence 80` — no new unused definition; the single
  remaining finding is the shellmcp001 Plan's row.
- `REQ-008`: `uv run python tools/check_docstrings.py` — no stale baseline entry after the rewrite.
- `REQ-004`: `uv run python tools/check_test_taxonomy.py` — no finding; the contract-marked module still carries
  a citation in an accepted form.
- `REQ-009`, `REQ-010`, `REQ-013`: `uv run python tools/check_docs_content_policy.py`,
  `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_consistency.py --domain mcp`,
  `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols`,
  `uv run python tools/generate_reference_table.py --check`.
- `REQ-012`: `uv run lint-imports` — 10 contracts kept, 0 broken; `uv run bandit -r scripts/` — no new Medium or
  High finding; `uv run radon cc scripts/mcp_servers/shell -s` — no new grade.
- `REQ-013`: the full `rules/toolchain.md` sequence, including `uv run diff-cover` against the shell scope.

## Documentation Impact

No `docs/*.md` file is a target row of this Plan. The task-scope mapping in `docs/00_index.md` assigns the shell
tool documentation to the shell MCP entry, whose rows the five earlier Plans already own, and the checks already
pass for the shell sections. This Plan's documentation contribution is the verification pass and the rule that a
generated region is corrected only at its source manifest (`REQ-009`, `REQ-010`, `REQ-011`). Source docstrings
and comments are not `docs/*.md` documents; they are covered by `REQ-001` and `REQ-002`.

## Assumptions

- The five earlier Plans land before this Plan is executed, as the Issue's dependency states; otherwise the
  replacement tests cannot pass and execution stops with a report.
- `tools/check_test_taxonomy.py` reads only the module source text, so a citation that survives must be in one of
  its four accepted forms; a module outside the classified areas needs no citation.
- Comment and docstring normalization changes no runtime behavior, so the coverage baseline for the shell scope
  is unaffected except by the deleted parameter.
- Overlap with the frozen shellmcp001 Plan: it owns the pass-through and `PATH`-override replacement, the unused
  `tool_name` removal, and the allowlist posture wording; this Plan changes only comment and docstring text on the
  shared paths, so the responsibilities are additive.
- Overlap with the frozen shellmcp002 Plan: it owns the duplicate kill paths on `scripts/mcp_servers/shell/subprocess_runner.py`
  and the `ShellService` wrapper and the pins that record them; this Plan removes only the constructor parameter and
  the matching argument, which changes no termination or outcome behavior.
- Overlap with the frozen shellmcp003 Plan: it owns the audit-record content and the audit statements in the shell
  documentation; this Plan restates the wording that describes that content without deciding its fields.
- Overlap with the frozen shellmcp004 Plan: it owns the preview and schema-parity assertions; this Plan changes no
  assertion on those files.
- Overlap with the frozen shellmcp005 Plan: it owns the `sh` readiness removal, the readiness pins, the argument
  construction in `scripts/mcp_servers/shell/subprocess_runner.py`, and every shell documentation row; the parameter
  this Plan removes is not part of that argument construction, so the two compose.
- Post-freeze overlap judgment (`check_plan_target_overlaps.py`, 10 findings naming this Plan, all compatible,
  applied in row order shellmcp001 → shellmcp002 → shellmcp003 → shellmcp004 → shellmcp005 → this Plan): the three
  shell source files and the eight shell test files are shared paths on which this Plan holds one responsibility
  only — comment and docstring text, plus the single parameter removal on `scripts/mcp_servers/shell/subprocess_runner.py`
  and its construction site in `scripts/mcp_servers/shell/shell_service.py`. Each other Plan's responsibility on the
  same file is a behavior change, so no finding contradicts another design. The only ordering requirement is the
  existing dependency that the earlier work packages land first: a wording pass applied before them would be
  overwritten by their rewrites, and the pins this Plan must not delete are theirs. No conflict and no additional
  sequencing dependency.

## Unknowns

| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The Runtime Tool Registry diagnostics issue (a status such as `production` treated as a disabled reason) and the MCP-wide dedup re-dispatch issue are not in `issues/` or `issues/done/`; they are described only in the source note | No standalone issue file exists for either, and no repository evidence names `status="production"` as a disabled reason | File each as a separate issue with evidence before this Plan links them; `tests/mcp_servers/shell/test_shell_server_auth.py` stays referenced by `registry/manifests/invariant_coverage.yaml` until then | False for this Plan's rows; blocking for `REQ-014`'s link, which stays Needs-Confirmation |
| UNK-02 | Whether `test_shell_mcp_service.py:118` `test_no_filters_returns_env_unchanged` is superseded | No frozen Plan changes the environment-filter semantics its module docstring records as pass-through with no requirement source | Re-run the search at execution time; if no Plan has changed the filter, the test stays characterization, because replacing it would require a behavior change the Issue forbids | True for that test's replacement; the module's wording change is not blocked |
| UNK-03 | Whether the shell source docstring rewrite changes a docstring's conformity | The current baseline kinds are `missing separator` for `shell_server.py` and `empty description` for `shell_service.py`; a rewrite that conforms would make the entry stale | Run `uv run python tools/check_docstrings.py` at execution time after the rewrite and update the baseline for the rows that changed | False |
| UNK-04 | Whether a generator produces the shell sections of the MCP aggregate document | The only generator guard regions that can carry a shell fact are the port-tool-reference guard in `docs/22_mcp/mcp_01_tool_ownership_matrix.md` and the ADR graph guards in `docs/10_adr/adr_01_index.md`; no generator emits a shell test name | Resolved by the Background analysis: no shell doc section is generator-produced, so `REQ-010` applies only to a manifest change, and no regeneration is scheduled | False |

## Affected areas

`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor` columns.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/shell/shell_service.py` | Modify | Comment-only; importers are `scripts/mcp_servers/shell/shell_server.py:58`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py:94`, `tests/mcp_servers/shell/test_shell_mcp_service.py:28`, `tests/agent/test_security_audit_config_isolation.py:31` | 2 | High (91% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_server.py` | Modify | Comment-only; importers are `tests/mcp_servers/shell/test_shell_health_posture.py:19`, `tests/mcp_servers/shell/test_shell_server_endpoints.py:28`, and the server base class through `app_module`; the FastAPI app and the bind gate read no changed line | 6 | High (94% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/subprocess_runner.py` | Modify | One parameter removal; callers are `scripts/mcp_servers/shell/shell_service.py:309` and `tests/mcp_servers/shell/test_subprocess_runner.py:29`, both updated in the same commit; no other construction site | 0 | High (83% single author) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_command_arg_contract.py` | Modify | Module-local; the taxonomy gate reads it only when a marker is added | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_command_env.py` | Modify | Module-local; the `PATH`-override assertion is another Plan's row, so this Plan changes only wording | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Modify | Module-local, but it is `contract`-marked, so the taxonomy citation rule applies to its docstring | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_health_posture.py` | Modify | Module-local; the readiness pins are another Plan's row | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_security_validation.py` | Modify | Module-local; the startup-support cases are another Plan's row | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_server_auth.py` | Modify | Module-local; the path is referenced by `registry/manifests/invariant_coverage.yaml:317`, so the manifest is the source of any generated mention | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Modify | Module-local; the dispatch payload and schema assertions are another Plan's row | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_subprocess_runner.py` | Modify | `_make_runner` is the only test caller of the changed constructor; the kill-path pins are another Plan's row | 0 | High (100% single author) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Read by `tools/check_docstrings.py` and `tests/tools/test_check_docstrings.py`; a stale entry fails the checker for every shell module | 9 | High (100% single author) | not applicable (not rsynced) |

## Design

- **Provenance out, citation rule preserved.** The normalization rule distinguishes two things: a plan name or
  plan row, which is provenance and is removed everywhere, and a requirement citation in a test module that the
  taxonomy gate requires, which is kept in one of `tools/check_test_taxonomy.py`'s four accepted forms. Only
  `tests/mcp_servers/shell/test_shell_mcp_service.py` is marker-carrying today, so it is the only test module that
  must retain a citation.
- **Wording, not behavior.** Every target row except the constructor parameter changes comment or docstring text
  only. The Issue's "no behavior change beyond removing dead code proven unused" is the boundary, and the caller
  analysis for the parameter is recorded in the target table.
- **No re-implementation of an owned row.** Each test file is owned by one earlier Plan for its behavioral change;
  this Plan's rows are the wording, and the ownership is recorded per row so the two do not conflict on the same
  lines.
- **Baseline follows the rewrite.** The docstring checker grandfather current violations through the baseline and
  fails on a stale entry, so the baseline row is part of this Plan rather than an afterthought.
- **Generated output stays at its source.** A manifest reference, not a hand edit, is the only way a generated
  region can change; the drift check is the acceptance.

## Implementation steps

Each step cites rows of `Implementation Target Files` in 1-indexed row order; the step sequence matches the
table's row order.

1. **Phase 1: Re-verification before any removal**
   - [ ] Re-run the identifier search across `scripts/mcp_servers/shell/shell_service.py`,
     `scripts/mcp_servers/shell/shell_server.py`, and `scripts/mcp_servers/shell/subprocess_runner.py` to confirm
     the inventory is unchanged, and record any addition before editing (REQ-001, REQ-009; rows 1, 2, 3)
   - [ ] Re-run the caller analysis for the parameter removal on `scripts/mcp_servers/shell/subprocess_runner.py`
     and keep the search results as the caller-analysis note; the duplicate kill paths are not removed here
     because the shellmcp002 Plan's rows own them (REQ-006; rows 3, 2, 1)
   - [ ] Stop and report if work packages 1 to 5 have not landed, because the replacement tests would not pass
     (REQ-005, REQ-012; rows 4-11)
2. **Phase 2: Source wording and the proven-unused parameter**
   - [ ] Rewrite the module docstring of `scripts/mcp_servers/shell/shell_service.py` so the layout names the files
     that exist today, and rewrite the audit-append docstring to state the emission instead of a plan row
     (REQ-001, REQ-002, REQ-012; row 1)
   - [ ] Rewrite the four cited comments in `scripts/mcp_servers/shell/shell_server.py` to state the behavior they
     govern; the unused `tool_name` parameter is not touched here (REQ-001, REQ-012; row 2)
   - [ ] Remove the unused `timeout_sec` parameter from `scripts/mcp_servers/shell/subprocess_runner.py` and the
     argument at `scripts/mcp_servers/shell/shell_service.py:309`, and state the module responsibility without the
     cross-reference narrative (REQ-006, REQ-007; row 3)
3. **Phase 3: Test wording**
   - [ ] Re-run the search across the eight test modules before editing, then rewrite the module docstring and the
     six section headings in `tests/mcp_servers/shell/test_shell_command_arg_contract.py` so they name the contract
     they enforce instead of requirement ids (REQ-003, REQ-004; row 4)
   - [ ] Rewrite the module docstring in `tests/mcp_servers/shell/test_shell_command_env.py` to state the
     environment contract; the `PATH`-override assertion is not changed here (REQ-003, REQ-004, REQ-005; row 5)
   - [ ] Rewrite `tests/mcp_servers/shell/test_shell_mcp_service.py`'s docstring so it names the real module path,
     rewrite the four row or requirement citations so they state the behavior, and keep the `contract` citation in
     an accepted form; `test_no_filters_returns_env_unchanged` stays characterization while `UNK-02` is unresolved
     (REQ-003, REQ-004, REQ-005; row 6)
   - [ ] Rewrite the module docstring and the three cited markers in
     `tests/mcp_servers/shell/test_shell_health_posture.py`, including the "view row 42" reference, without
     touching the readiness pins another Plan owns (REQ-003, REQ-004, REQ-005; row 7)
   - [ ] Rewrite the cited requirement id in `tests/mcp_servers/shell/test_shell_security_validation.py` to state
     the behavior (REQ-003, REQ-004, REQ-005; row 8)
   - [ ] Rewrite `tests/mcp_servers/shell/test_shell_server_auth.py`'s docstring to state the authentication and
     startup contract without the requirement ids; the manifest reference stays (REQ-003, REQ-004; row 9)
   - [ ] Rewrite the module docstring and the audit-fixture docstring in
     `tests/mcp_servers/shell/test_shell_server_endpoints.py` to state the wiring behavior instead of a plan row
     (REQ-003, REQ-004, REQ-005; row 10)
   - [ ] Rewrite the two kill-path headings in `tests/mcp_servers/shell/test_subprocess_runner.py` and update
     `_make_runner` so it no longer passes the removed parameter, in the same commit as row 3, without deleting the
     pins another Plan owns (REQ-004, REQ-006, REQ-007; rows 11, 3)
4. **Phase 4: Baseline sync and the gate pass**
   - [ ] Run `uv run python tools/check_docstrings.py` after the rewrite and update
     `tools/check_docstrings_baseline.txt` for the rows whose conformity changed (REQ-008; rows 1, 2, 12)
   - [ ] Run the shell test directory, the taxonomy gate, `lint-imports`, `bandit`, `radon`, `vulture`, the
     documentation content, quality, structure and consistency checks, the removed-name check, the
     generated-reference drift check, and the full `rules/toolchain.md` sequence over rows 1-12; re-run the search
     for the removed names before and after, and report any documentation finding to its owning Plan instead of
     editing a file this Plan does not own (REQ-004, REQ-006, REQ-009, REQ-010, REQ-011, REQ-013; rows 1-12)

### Release units

**Unit**: runner constructor state | **Phases**: 2, 3 | **Reason**: the parameter removal in `scripts/mcp_servers/shell/subprocess_runner.py` breaks `tests/mcp_servers/shell/test_subprocess_runner.py`'s `_make_runner` until the helper is updated, so the two phases cannot be validated alone
**Unit**: docstring baseline | **Phases**: 2, 4 | **Reason**: a rewritten shell docstring can make its baseline entry stale and fail `tools/check_docstrings.py` until the baseline is updated, so the source rewrite and the baseline row cannot be validated alone

## Validation plan

| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/shell/shell_service.py` | Unit + gate | `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q` and `uv run python tools/check_docstrings.py` | No plan-row citation remains; the checker passes with the baseline entry recorded or removed for the changed kind |
| `scripts/mcp_servers/shell/shell_server.py` | Unit + gate | `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py tests/mcp_servers/shell/test_shell_server_endpoints.py -q` and `uv run python tools/check_docstrings.py` | Four comments state behavior with no plan row or acceptance id; the checker passes |
| `scripts/mcp_servers/shell/subprocess_runner.py` | Unit | `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q` and `uv run vulture scripts/ --min-confidence 80` | The parameter is gone, both construction sites compile, and no new unused definition is reported |
| `tests/mcp_servers/shell/test_shell_command_arg_contract.py` | Gate | `uv run pytest tests/mcp_servers/shell/test_shell_command_arg_contract.py -q` and `uv run python tools/check_test_taxonomy.py` | No requirement id in the headings; no taxonomy finding |
| `tests/mcp_servers/shell/test_shell_command_env.py` | Gate | `uv run pytest tests/mcp_servers/shell/test_shell_command_env.py -q` | The module docstring states the environment contract; the override assertion is unchanged until its owning Plan lands |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Gate | `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q` and `uv run python tools/check_test_taxonomy.py` | The docstring names `tests/mcp_servers/shell/test_shell_mcp_service.py`; the `contract` module still carries an accepted citation |
| `tests/mcp_servers/shell/test_shell_health_posture.py` | Gate | `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py -q` | No plan-row reference remains; the readiness pins are unchanged until their owning Plan lands |
| `tests/mcp_servers/shell/test_shell_security_validation.py` | Gate | `uv run pytest tests/mcp_servers/shell/test_shell_security_validation.py -q` | No requirement id remains in the docstring |
| `tests/mcp_servers/shell/test_shell_server_auth.py` | Gate | `uv run pytest tests/mcp_servers/shell/test_shell_server_auth.py -q` and `uv run python tools/generate_reference_table.py --check` | The docstring states the authentication and startup contract; the manifest reference still resolves |
| `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Gate | `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q` | No plan row or requirement id remains in the docstrings |
| `tests/mcp_servers/shell/test_subprocess_runner.py` | Unit | `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q` | `_make_runner` matches the constructor without the removed parameter; the kill-path pins are unchanged until their owning Plan lands |
| `tools/check_docstrings_baseline.txt` | Gate | `uv run python tools/check_docstrings.py` | No stale entry and no new violation |
| Documentation gates | Gate | `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` | No implementation-history narrative or internal identifier in the shell sections; the two unrelated `mcp` warnings stay unchanged |
| Generated reference | Gate | `uv run python tools/generate_reference_table.py --check` | No drift; no generated region is hand-edited |
| Import contract | Gate | `uv run lint-imports` | 10 contracts kept, 0 broken |

## Risks

- **Risk**: a rewrite of a shell docstring changes its conformity and leaves a stale baseline entry, which fails the
  docstring checker for every shell module. → **Mitigation**: run `tools/check_docstrings.py` after the rewrite in
  the same phase as the baseline row, and change the baseline only for the rows whose kind changed.
- **Risk**: removing the requirement citation from a `contract`-marked test module creates a
  `contract-without-citation` finding. → **Mitigation**: keep the citation in one of the checker's four accepted
  forms; only `tests/mcp_servers/shell/test_shell_mcp_service.py` is affected today.
- **Risk**: deleting a characterization test whose behavior no frozen Plan has changed would remove coverage
  without a replacement, and replacing it would require a behavior change the Issue forbids. → **Mitigation**: the
  stop condition in Phase 1 and `UNK-02`; no test is deleted, and each replacement is executed by the Plan that
  owns the behavior.
- **Risk**: this Plan edits a file another frozen Plan owns and the two conflict on the same lines. →
  **Mitigation**: the ownership is recorded per target row, and the wording pass runs after the owning Plan's rows
  have landed.
- **Risk**: the two shared issues cannot be linked, so the Issue's acceptance criterion about generated
  documentation and diagnostics stays partial. → **Mitigation**: they are filed separately with evidence first; this
  Plan implements no behavior for them and records the state as Needs-Confirmation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: re-verification before any removal | Completed | — | 20261210-134931 | rows 1-3; the stop condition covers rows 4-11 Re-verification ran at execution HEAD (9639ff0d6) against the recorded evidence revision (f2606be795e4): every identifier inventory this plan recorded is stale, because the five landed plans added markers to the target files; the execution-HEAD inventory is recorded in each procedure's Assumptions. The two shared issues recorded as UNK-01 were not found in issues/ or issues/done/, so nothing was implemented for them (REQ-014). |
| 2 | Phase 2: source wording and the proven-unused parameter | Completed | — | 20261210-134931 | rows 1-3 Rows 1-3 executed. Row 3 executed under the conservative reading, its module docstring header unchanged. The second construction site in tests/mcp_servers/shell/test_shell_outcome_mapping.py was found at execution HEAD and updated with the first two, which this plan did not record (REQ-006, REQ-007). |
| 3 | Phase 3: test wording | Completed | — | 20261210-134931 | rows 4-11 Rows 4-11 executed. Per-module gate results are recorded in each procedure's Execution Status. Row 6 retained one citation, the requirement-number line the gate requires for its contract marker; row 10 needed no added citation because the gate accepts the Canonical Source Registry path its docstring names (REQ-003, REQ-004). |
| 4 | Phase 4: baseline sync and the gate pass | Completed | — | 20261210-134931 | rows 1-12 Gate pass at execution HEAD: per-file gates clean for the 12 targets, shell directory 362 passed, full suite 18964 passed with 4 failures in the untracked tests/tools/test_legacy_memory_surface_inventory.py, which is pre-existing unrelated work excluded from this commit, and diff-cover --fail-under=90 exit 0. The docs checks pass for the mcp domain; check_docs_structure reports one size finding in an unrelated ADR file, pre-existing and outside this plan's scope (REQ-009, REQ-010, REQ-013). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261207-203741_01_scripts_mcp_servers_shell_shell_service.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261207-203741_02_scripts_mcp_servers_shell_shell_server.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261207-203741_03_scripts_mcp_servers_shell_subprocess_runner.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261207-203741_04_tests_mcp_servers_shell_test_shell_command_arg_contract.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-203741_05_tests_mcp_servers_shell_test_shell_command_env.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-203741_06_tests_mcp_servers_shell_test_shell_mcp_service.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-203741_07_tests_mcp_servers_shell_test_shell_health_posture.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-203741_08_tests_mcp_servers_shell_test_shell_security_validation.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-203741_09_tests_mcp_servers_shell_test_shell_server_auth.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-203741_10_tests_mcp_servers_shell_test_shell_server_endpoints.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-203741_11_tests_mcp_servers_shell_test_subprocess_runner.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-203741_12_tools_check_docstrings_baseline.txt.md | 4 | Procedure | Completed | — | — |

## Traceability

- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261202-145120_shellmcp006_shell-test-docs-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261207-122723
- **Evidence revision**: f2606be795e416905af5b1a21d9009bee644ef88
- **Related target files**: `scripts/mcp_servers/shell/shell_service.py`,
  `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/shell/subprocess_runner.py`,
  `tests/mcp_servers/shell/test_shell_command_arg_contract.py`, `tests/mcp_servers/shell/test_shell_command_env.py`,
  `tests/mcp_servers/shell/test_shell_mcp_service.py`, `tests/mcp_servers/shell/test_shell_health_posture.py`,
  `tests/mcp_servers/shell/test_shell_security_validation.py`, `tests/mcp_servers/shell/test_shell_server_auth.py`,
  `tests/mcp_servers/shell/test_shell_server_endpoints.py`, `tests/mcp_servers/shell/test_subprocess_runner.py`,
  `tools/check_docstrings_baseline.txt` — the `File Path` values of `Implementation Target Files`, `Frozen`

### Requirement Traceability

See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes A (remove internal requirement and acceptance identifiers, plan names, migration narratives, dates, and resolved alternatives from current documentation, docstrings, and configuration comments); the identifier inventory in Background | `scripts/mcp_servers/shell/shell_service.py` | 1, 2 | AC-2, AC-3 | Phase 1 identifier search re-run and `uv run python tools/check_docstrings.py` | Explicit in issue |
| REQ-002 | Required Changes A applied to docstrings; repository evidence `scripts/mcp_servers/shell/shell_service.py:6,9-11` names `shell_mcp_models`, `shell_mcp_service`, `shell_mcp_server`, and `service_static_helpers.py`, none of which exists today | `scripts/mcp_servers/shell/shell_service.py` | 1, 2 | AC-2, AC-3 | `uv run python tools/check_docstrings.py` | Confirmed by repository evidence |
| REQ-006 | Implementation Intent and Testing Expectations B (a caller-analysis note for every removed helper); Background bullet 2, whose second claim is stale at the evidence revision | `scripts/mcp_servers/shell/shell_service.py` | 1, 2 | AC-2, AC-3 | `uv run vulture scripts/ --min-confidence 80` | Explicit in issue |
| REQ-007 | Required Changes B (unused constructor state); repository evidence `scripts/mcp_servers/shell/subprocess_runner.py:26` stores no attribute, and the construction sites are `scripts/mcp_servers/shell/shell_service.py:309` and `tests/mcp_servers/shell/test_subprocess_runner.py:29` | `scripts/mcp_servers/shell/shell_service.py` | 1, 2 | AC-2, AC-3 | `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q` | Confirmed by repository evidence |
| REQ-012 | Required Changes D and Constraints (no behavior change beyond removing dead code proven unused) | `scripts/mcp_servers/shell/shell_service.py` | 1, 2 | AC-2, AC-3 | `uv run lint-imports` | Explicit in issue |
| REQ-001 | Required Changes A (remove internal requirement and acceptance identifiers, plan names, migration narratives, dates, and resolved alternatives from current documentation, docstrings, and configuration comments); the identifier inventory in Background | `scripts/mcp_servers/shell/shell_server.py` | 1, 2 | AC-1 | Phase 1 identifier search re-run and `uv run python tools/check_docstrings.py` | Explicit in issue |
| REQ-012 | Required Changes D and Constraints (no behavior change beyond removing dead code proven unused) | `scripts/mcp_servers/shell/shell_server.py` | 1, 2 | AC-1 | `uv run lint-imports` | Explicit in issue |
| REQ-006 | Implementation Intent and Testing Expectations B (a caller-analysis note for every removed helper); Background bullet 2, whose second claim is stale at the evidence revision | `scripts/mcp_servers/shell/subprocess_runner.py` | 1, 2 | AC-3, AC-4 | `tests/mcp_servers/shell/test_subprocess_runner.py` | Explicit in issue |
| REQ-007 | Required Changes B (unused constructor state); repository evidence `scripts/mcp_servers/shell/subprocess_runner.py:26` stores no attribute, and the construction sites are `scripts/mcp_servers/shell/shell_service.py:309` and `tests/mcp_servers/shell/test_subprocess_runner.py:29` | `scripts/mcp_servers/shell/subprocess_runner.py` | 1, 2 | AC-3, AC-4 | `tests/mcp_servers/shell/test_subprocess_runner.py` | Confirmed by repository evidence |
| REQ-012 | Required Changes D and Constraints (no behavior change beyond removing dead code proven unused) | `scripts/mcp_servers/shell/subprocess_runner.py` | 1, 2 | AC-3, AC-4 | `tests/mcp_servers/shell/test_subprocess_runner.py` | Explicit in issue |
| REQ-003 | Required Changes A; repository evidence `tests/mcp_servers/shell/test_shell_mcp_service.py:2` names `tests/test_shell_mcp_service.py`, which is not the module's path | `tests/mcp_servers/shell/test_shell_command_arg_contract.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_command_arg_contract.py -q` | Confirmed by repository evidence |
| REQ-004 | Required Changes A and the accepted-citation forms of `tools/check_test_taxonomy.py`; `tests/mcp_servers/shell/test_shell_mcp_service.py:39` carries `pytest.mark.contract` and is the only shell test module carrying a marker | `tests/mcp_servers/shell/test_shell_command_arg_contract.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_command_arg_contract.py -q` and `uv run python tools/check_test_taxonomy.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes A; repository evidence `tests/mcp_servers/shell/test_shell_mcp_service.py:2` names `tests/test_shell_mcp_service.py`, which is not the module's path | `tests/mcp_servers/shell/test_shell_command_env.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_command_env.py -q` | Confirmed by repository evidence |
| REQ-004 | Required Changes A and the accepted-citation forms of `tools/check_test_taxonomy.py`; `tests/mcp_servers/shell/test_shell_mcp_service.py:39` carries `pytest.mark.contract` and is the only shell test module carrying a marker | `tests/mcp_servers/shell/test_shell_command_env.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_command_env.py -q` and `uv run python tools/check_test_taxonomy.py` | Derived from confirmed evidence |
| REQ-005 | Implementation Intent and Acceptance Criteria A (unsafe characterization tests are replaced, not deleted without a replacement); AI Implementation Instruction (remove only what caller analysis proves unused) | `tests/mcp_servers/shell/test_shell_command_env.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_command_env.py -q` (no test is deleted; the replacement is another Plan's row) | Explicit in issue |
| REQ-003 | Required Changes A; repository evidence `tests/mcp_servers/shell/test_shell_mcp_service.py:2` names `tests/test_shell_mcp_service.py`, which is not the module's path | `tests/mcp_servers/shell/test_shell_mcp_service.py` | 3 | AC-1, AC-5, AC-6 | `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q` | Confirmed by repository evidence |
| REQ-004 | Required Changes A and the accepted-citation forms of `tools/check_test_taxonomy.py`; `tests/mcp_servers/shell/test_shell_mcp_service.py:39` carries `pytest.mark.contract` and is the only shell test module carrying a marker | `tests/mcp_servers/shell/test_shell_mcp_service.py` | 3 | AC-1, AC-5, AC-6 | `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q` and `uv run python tools/check_test_taxonomy.py` | Derived from confirmed evidence |
| REQ-005 | Implementation Intent and Acceptance Criteria A (unsafe characterization tests are replaced, not deleted without a replacement); AI Implementation Instruction (remove only what caller analysis proves unused) | `tests/mcp_servers/shell/test_shell_mcp_service.py` | 3 | AC-1, AC-5, AC-6 | `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q` (no test is deleted; the replacement is another Plan's row) | Explicit in issue |
| REQ-003 | Required Changes A; repository evidence `tests/mcp_servers/shell/test_shell_mcp_service.py:2` names `tests/test_shell_mcp_service.py`, which is not the module's path | `tests/mcp_servers/shell/test_shell_health_posture.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py -q` | Confirmed by repository evidence |
| REQ-004 | Required Changes A and the accepted-citation forms of `tools/check_test_taxonomy.py`; `tests/mcp_servers/shell/test_shell_mcp_service.py:39` carries `pytest.mark.contract` and is the only shell test module carrying a marker | `tests/mcp_servers/shell/test_shell_health_posture.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py -q` and `uv run python tools/check_test_taxonomy.py` | Derived from confirmed evidence |
| REQ-005 | Implementation Intent and Acceptance Criteria A (unsafe characterization tests are replaced, not deleted without a replacement); AI Implementation Instruction (remove only what caller analysis proves unused) | `tests/mcp_servers/shell/test_shell_health_posture.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py -q` (no test is deleted; the replacement is another Plan's row) | Explicit in issue |
| REQ-003 | Required Changes A; repository evidence `tests/mcp_servers/shell/test_shell_mcp_service.py:2` names `tests/test_shell_mcp_service.py`, which is not the module's path | `tests/mcp_servers/shell/test_shell_security_validation.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_security_validation.py -q` | Confirmed by repository evidence |
| REQ-004 | Required Changes A and the accepted-citation forms of `tools/check_test_taxonomy.py`; `tests/mcp_servers/shell/test_shell_mcp_service.py:39` carries `pytest.mark.contract` and is the only shell test module carrying a marker | `tests/mcp_servers/shell/test_shell_security_validation.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_security_validation.py -q` and `uv run python tools/check_test_taxonomy.py` | Derived from confirmed evidence |
| REQ-005 | Implementation Intent and Acceptance Criteria A (unsafe characterization tests are replaced, not deleted without a replacement); AI Implementation Instruction (remove only what caller analysis proves unused) | `tests/mcp_servers/shell/test_shell_security_validation.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_security_validation.py -q` (no test is deleted; the replacement is another Plan's row) | Explicit in issue |
| REQ-003 | Required Changes A; repository evidence `tests/mcp_servers/shell/test_shell_mcp_service.py:2` names `tests/test_shell_mcp_service.py`, which is not the module's path | `tests/mcp_servers/shell/test_shell_server_auth.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_server_auth.py -q` | Confirmed by repository evidence |
| REQ-004 | Required Changes A and the accepted-citation forms of `tools/check_test_taxonomy.py`; `tests/mcp_servers/shell/test_shell_mcp_service.py:39` carries `pytest.mark.contract` and is the only shell test module carrying a marker | `tests/mcp_servers/shell/test_shell_server_auth.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_server_auth.py -q` and `uv run python tools/check_test_taxonomy.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes A; repository evidence `tests/mcp_servers/shell/test_shell_mcp_service.py:2` names `tests/test_shell_mcp_service.py`, which is not the module's path | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q` | Confirmed by repository evidence |
| REQ-004 | Required Changes A and the accepted-citation forms of `tools/check_test_taxonomy.py`; `tests/mcp_servers/shell/test_shell_mcp_service.py:39` carries `pytest.mark.contract` and is the only shell test module carrying a marker | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q` and `uv run python tools/check_test_taxonomy.py` | Derived from confirmed evidence |
| REQ-005 | Implementation Intent and Acceptance Criteria A (unsafe characterization tests are replaced, not deleted without a replacement); AI Implementation Instruction (remove only what caller analysis proves unused) | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | 3 | AC-1, AC-5 | `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q` (no test is deleted; the replacement is another Plan's row) | Explicit in issue |
| REQ-004 | Required Changes A and the accepted-citation forms of `tools/check_test_taxonomy.py`; `tests/mcp_servers/shell/test_shell_mcp_service.py:39` carries `pytest.mark.contract` and is the only shell test module carrying a marker | `tests/mcp_servers/shell/test_subprocess_runner.py` | 3 | AC-3, AC-4, AC-5 | `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q` and `uv run python tools/check_test_taxonomy.py` | Derived from confirmed evidence |
| REQ-006 | Implementation Intent and Testing Expectations B (a caller-analysis note for every removed helper); Background bullet 2, whose second claim is stale at the evidence revision | `tests/mcp_servers/shell/test_subprocess_runner.py` | 3 | AC-3, AC-4, AC-5 | `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q` | Explicit in issue |
| REQ-007 | Required Changes B (unused constructor state); repository evidence `scripts/mcp_servers/shell/subprocess_runner.py:26` stores no attribute, and the construction sites are `scripts/mcp_servers/shell/shell_service.py:309` and `tests/mcp_servers/shell/test_subprocess_runner.py:29` | `tests/mcp_servers/shell/test_subprocess_runner.py` | 3 | AC-3, AC-4, AC-5 | `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q` | Confirmed by repository evidence |
| REQ-008 | Derived from `tools/check_docstrings.py`'s stale-baseline rule; baseline lines 193 and 194 record the two shell source docstrings | `tools/check_docstrings_baseline.txt` | 4 | AC-7 | `tests/tools/test_check_docstrings.py` and `uv run python tools/check_docstrings.py` | Derived from confirmed evidence |
| REQ-009 | Required Changes A and Acceptance Criteria C; the content, quality, and removed-name checks pass for the shell sections at the evidence revision | N/A: verification-only requirement; no `docs/*.md` file is a target row of this Plan | 4 | AC-7 | `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-010 | Constraints (do not hand-edit generated documentation) and Acceptance Criteria E | N/A: verification-only requirement; no `docs/*.md` file is a target row of this Plan | 4 | AC-7 | `uv run python tools/generate_reference_table.py --check` | Explicit in issue |
| REQ-011 | Required Changes F and Acceptance Criteria D; Dependencies names `issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md` as an overlap whose results must not be assumed | N/A: verification-only requirement; no `docs/*.md` file is a target row of this Plan | 4 | AC-8 | the search for the removed names before and after the change | Explicit in issue |
| REQ-013 | Testing Expectations A | N/A: verification-only requirement; no `docs/*.md` file is a target row of this Plan | 4 | AC-7, AC-9 | the full `rules/toolchain.md` sequence, including `uv run diff-cover` against the shell scope | Explicit in issue |
| REQ-014 | Unresolved Questions: the two shared issues were not found in `issues/` or `issues/done/` by search; recorded as `UNK-01` | N/A: verification-only requirement; no `docs/*.md` file is a target row of this Plan | 1, 4 | AC-10 | N/A: no behavior is implemented for the two shared issues until each is filed with evidence | Needs confirmation |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261207-203741 -->
