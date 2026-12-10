## Goal
- Give `tools/check_test_taxonomy.py` an AST-read rule that reports unconditional `skip` and `skipif(True)` markers anywhere under `tests/`, as a separate report-only output, and convert the one real unconditional pin (`tests/agent/test_context.py`) into an environment gate that the standard test environment satisfies.

## Priority
Medium

## Scope
- **In-Scope**: a new unconditional-skip detection path in `tools/check_test_taxonomy.py` (function, class, and module-level `pytestmark` positions); a report-only printed list that never enters the blocking findings list and never changes the exit code; new pins in `tests/tools/test_check_test_taxonomy.py`; replacement of the hardcoded `skipif(True)` in `tests/agent/test_context.py` with a genuine environment-absence condition; the Test Taxonomy rule text in `docs/00_governance/governance_01_documentation-policy.md`; a new `### 23.` subsection for the checker in `docs/00_governance/governance_04_documentation-checks.md`; both `tools/TOOL_DESCRIPTIONS.md` rows for the checker.
- **Out-of-Scope**: `tools/check_adr_invariant_matrix.py` (keeps its citation-based rule unchanged); every conditional environment gate (`tests/agent/memory/test_memory_vec_session.py`, `tests/deploy/test_init_db_schema_gate.py`, `tests/tools/test_fill_affected_areas.py`, and all other `skipif` markers whose condition is evaluated from the environment); a new Governance Verification Matrix row (deferred to the blocking-versus-report-only owner decision, see Unknowns); any change to `tools/test_taxonomy_baseline.txt`; the characterization/contract JUnit report semantics; the `governance_03` skipped-pin inventory entry (removed only at the quarterly review after deploy); the shared test-stub fixture and the conftest manifest rule (sibling issues test004 and test005).
- **Dependencies**: no execution order is required against the sibling issues. The embedding-dimension pins named by the source Issue landed before this Plan was written (their Plan is archived), so the suite now holds exactly one unconditional pin, which this Plan's own row removes.

## Background
- The classification, citation, and baseline rules are enforced by `tools/check_test_taxonomy.py` from the AST; it never imports a test module (docstring lines 11-12, `scan_module()` lines 176-213). Verified against the current source.
- The skip-family reporting today exists only in `tools/check_adr_invariant_matrix.py`, and only for test nodes a matrix row cites: `_SKIP_MARKER_RE` is at line 107 (the Issue cites line 106; the rule itself is confirmed at lines 243-246).
- The maintainer decided on 2026-12-09 that the taxonomy checker owns unconditional skips and the matrix checker keeps citation-based reporting only. This Plan implements that decision.

## Problem
- A pin skipped by an unconditional marker produces no signal in any gate: the taxonomy gate reads no skip markers, and the matrix gate reads only cited nodes.
- Corrected against the current tree: the Issue's "three permanently-skipped pins" is stale. The two `tests/agent/test_startup_memory_failures.py` pins were un-skipped by the archived embedding-dimension Plan (commit `0191819d7`); that module now carries 8 test definitions and no skip marker. The only live unconditional marker is `tests/agent/test_context.py:22`, a class-level `skipif(True)` on `TestRestrictToUnconditional` (pytest reports `SKIPPED tests/agent/test_context.py:28`; 18 passed, 1 skipped).
- An AST scan of all `tests/**/test_*.py` at the evidence revision finds exactly four `skip`/`skipif` sites with no evaluated condition beyond a marker name, of which three are legitimate module-level environment gates (`not Path(...).exists()`, `not _UV_PROJECT.is_file()`, `shutil.which("git") is None`) and must stay silent. Only the `skipif(True)` class decorator qualifies.
- `tests/tools/test_check_test_taxonomy.py` has 40 pins and none covers a skip-family marker (both counts verified), so the rule would land untested.
- `docs/00_governance/governance_04_documentation-checks.md` has no subsection documenting `check_test_taxonomy.py` at all (subsections 1-22; the checker list is delegated to `routing.md` at lines 26-27), contrary to the Issue's assumption that its "documented behavior" could be edited there. A new subsection is required.

## Reason for Change
- Without a suite-wide skip rule, a future permanently-dead pin becomes visible only at a quarterly review. Settling the ownership boundary now makes the one existing case visible to a gate and turns it into a runnable pin.

## Implementation Intent
- Extend the existing AST pass in `tools/check_test_taxonomy.py` to collect unconditional skip markers, and report them through a second, separate output stream: findings that gate the exit status stay exactly the six existing categories, and the unconditional-skip cases are printed as an informational list that never enters `find_findings()` and never changes `exit_code`. This matches the Issue's own instruction to implement the report-only form unless the owner records otherwise, and it keeps CI behavior unchanged.
- Replace the hardcoded condition in `tests/agent/test_context.py` with a module-level computed absence check of the config file the reason names, so the pin runs in the standard suite environment and skips only when that file is genuinely absent.
- Record the rule and its owner in the governance documents and in both `tools/TOOL_DESCRIPTIONS.md` rows, stating the blocking status as the decided report-only form.

## Requirements
- `REQ-001`: `tools/check_test_taxonomy.py` detects an unconditional `@pytest.mark.skip` and an `@pytest.mark.skipif` whose first positional argument is the literal `True`, on a test function, a class carrying such a decorator, or a module-level `pytestmark`, by AST only.
- `REQ-002`: `skipif` with any non-literal-`True` condition (including a negation, a comparison, or a computed constant such as `not Path(...).exists()`) is not reported; existing conditional environment gates produce no report entry.
- `REQ-003`: each detected case is printed as an informational entry naming the module path, the decorated node, and the marker; the list never enters the blocking findings list, never changes the exit code in either mode, and never adds an entry to `tools/test_taxonomy_baseline.txt` or any other suppression file.
- `REQ-004`: the checker stays read-only: the new rule is evaluated in the same AST pass and the checker never imports a scanned module.
- `REQ-005`: the new rule and its documented behavior are recorded in the Test Taxonomy section of `docs/00_governance/governance_01_documentation-policy.md`, in a new subsection of `docs/00_governance/governance_04_documentation-checks.md`'s Automated Checks section, and in both `tools/TOOL_DESCRIPTIONS.md` rows for the checker (routing table and tool catalog), including the report-only status and the unchanged exit codes.
- `REQ-006`: `tests/agent/test_context.py` carries no hardcoded-true skip condition; its condition is a computed check of the absence of the config file the reason names, and the pin's asserted behavior (`REQ-001` of that module: `AgentContext.__init__` calls `restrict_to("agent.toml")` unconditionally) is unchanged.
- `REQ-007`: the existing 40 pins in `tests/tools/test_check_test_taxonomy.py` keep their asserted behavior, and the full-repository run reports no finding and no unconditional-skip case once this Plan's rows land.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8's Implementation Target Files Validation
passed for every row — see `rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_test_taxonomy.py` | Add the unconditional-skip detection to the AST pass and a report-only print path independent of `find_findings()` and `exit_code` | The maintainer assigned the suite-wide skip rule to this checker; it contains no skip rule today | REQ-001, REQ-002, REQ-003, REQ-004, AC-001, AC-002, AC-005 | `tools/check_test_taxonomy.py`: docstring findings list lines 17-25 lists six hard-failure categories and no skip rule; `TAXONOMY_MARKERS` line 71; `scan_module()` lines 176-213 reads decorators and `pytestmark` from the AST; `main()` lines 425-444 sets `exit_code = 1 if findings else 0` | `tests/tools/test_check_test_taxonomy.py` | Verified |
| `tests/tools/test_check_test_taxonomy.py` | Add pins for unconditional `skip`, unconditional `skipif(True)`, conditional `skipif`, and a module with no skip marker; pin that the report list does not change the exit code; keep the existing 40 pins' asserted behavior | The rule has no pin today and the existing suite is exit-code-only (`_run()` line 40 calls `ctt.main`) | REQ-001, REQ-002, REQ-003, REQ-007, AC-001, AC-006 | 40 `def test_` definitions and zero skip-family markers verified by grep at the evidence revision; classes `TestUnclassifiedModule`, `TestRequirementCitation`, `TestBothKinds`, `TestRegisteredMarkers`, `TestReadOnly`, `TestBaselineInputErrors`, `TestReportMode` use temporary fixture roots and never touch the real repository | `tests/tools/test_check_test_taxonomy.py` | Verified |
| `tests/agent/test_context.py` | Replace the class-level `skipif(True)` (lines 22-24) with a computed absence condition for the config file the reason names; keep the pin's assertions and environment handling unchanged | A hardcoded `True` makes a pin that asserts an implemented requirement permanently unrunnable | REQ-006, AC-003 | `tests/agent/test_context.py:22` is `@pytest.mark.skipif(True, reason="Requires real config/agent.toml with valid MCP auth tokens")` on `TestRestrictToUnconditional`; `uv run pytest tests/agent/test_context.py -q` reports 18 passed, 1 skipped (`SKIPPED tests/agent/test_context.py:28`); `tests/conftest.py:187` copies `config/` into the isolated root and sets `LLMAGENT_CONFIG_DIR`, and lines 336-346 default every `MCP_*_AUTH_TOKEN` to `test-token`; the pin body already sets the eight MCP tokens `agent.toml` requires and removes `AGENT_RESTRICT_CONFIG` | `tests/agent/test_context.py` | Verified |
| `docs/00_governance/governance_01_documentation-policy.md` | State in the Test Taxonomy section that unconditional `skip` and `skipif(True)` are reported by `tools/check_test_taxonomy.py` as informational output, while conditional environment gates are not | The rule needs a canonical governance statement naming its owner and its enforcement status | REQ-005, AC-004 | `docs/00_governance/governance_01_documentation-policy.md` Test Taxonomy section (`### Test Taxonomy (contract versus characterization)`) currently states the classification rule and that `tools/check_test_taxonomy.py` enforces it; it says nothing about skip markers | `tests/tools/test_check_docs_structure.py`, `tests/tools/test_check_docs_content_policy.py` | Verified |
| `docs/00_governance/governance_04_documentation-checks.md` | Add a new `### 23.` subsection under Automated Checks documenting the checker's behavior including the new rule | No subsection documents this checker today, so the behavior has no governance record | REQ-005, AC-004 | `docs/00_governance/governance_04_documentation-checks.md` has Automated Checks subsections 1-22 and no `check_test_taxonomy.py` entry; lines 26-27 delegate the full checker list to `routing.md`; `tools/check_auto_check_inventory.py` audits only `Method = Auto` matrix cells, so a new subsection with no new matrix row leaves its audit clean (verified: `uv run python tools/check_auto_check_inventory.py` reports no findings at the evidence revision) | `tests/tools/test_check_docs_structure.py`, `tests/tools/test_check_auto_check_inventory.py`, `tests/tools/test_check_docs_consistency_port.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Update the routing-table row (line 129) and the tool-catalog row (line 335) to record the report-only unconditional-skip list and the unchanged exit semantics | Both rows currently state the checker reports six categories, all hard failures; the gate syncs this file with the checker | REQ-005, AC-004 | `tools/TOOL_DESCRIPTIONS.md:129` and `:335` describe the six categories and `exit 0/1/2` with characterization-only report semantics; `docs/00_governance/governance_04_documentation-checks.md` section 7 documents the sync check | `tests/tools/test_check_tool_descriptions_sync.py` | Verified |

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
| `tools/check_adr_invariant_matrix.py` | Boundary check: its citation-based skip reporting (`_SKIP_MARKER_RE` line 107, report path lines 243-246) must stay unchanged and must not be duplicated by the new rule | REQ-001, Out-of-Scope |
| `tools/test_taxonomy_baseline.txt` | Confirms `tests/agent/test_context.py` is listed as an unclassified module (the Issue did not record this) and that the new rule must not add or remove a baseline entry | REQ-003, AC-005 |
| `tests/conftest.py` | Establishes the environment that satisfies the new gate: `config/` copied into the isolated root and `LLMAGENT_CONFIG_DIR` set (line 187), `MCP_*_AUTH_TOKEN` defaults (lines 336-346), and the ConfigLoader state reset fixture | REQ-006, AC-003 |
| `scripts/shared/runtime_paths.py` | Supplies `resolve_config_dir()`, the resolver the new gate condition must use so the check honors `LLMAGENT_CONFIG_DIR` | REQ-006, AC-003 |
| `config/agent.toml` | The file the pin's reason names; confirms which `MCP_*_AUTH_TOKEN` keys the module load requires | REQ-006, AC-003 |
| `routing.md` | Holds the taxonomy-gate tool row that must stay consistent with the checker's documented behavior | REQ-005, AC-004 |
| `rules/tool-gates.md` | Defines the `check_test_taxonomy` fast gate (row keyed on `tests/**` and `pyproject.toml` markers) and the `tools/` module-size gate baseline used to validate row 1 growth | REQ-003, REQ-007, AC-005, AC-006 |
| `docs/00_index.md` | The mapping table the Documentation Impact section must name its governance target through, instead of hardcoding filenames here | REQ-005 |
| `.github/workflows/ci.yml` | Confirms the CI constraint the report-only decision must respect: the `lint` job runs the checker (line 57) and the report step runs a single pytest run with `--junit-xml report.xml` (line 123) | REQ-003, AC-005 |
| `tests/agent/memory/test_memory_vec_session.py` | A real conditional gate the rule must not report (module-level `pytestmark` with `not Path(_VEC_SO).exists()`, lines 29-32); used as a pin model | REQ-002, AC-002 |
| `tests/deploy/test_init_db_schema_gate.py` | A real conditional gate the rule must not report (module-level `pytestmark` with `not _UV_PROJECT.is_file()`, lines 50-54) | REQ-002, AC-002 |
| `tests/tools/test_fill_affected_areas.py` | A real conditional gate the rule must not report (module-level `pytestmark` with `shutil.which("git") is None`, line 18) | REQ-002, AC-002 |
| `tests/agent/test_startup_memory_failures.py` | Confirms the stale Issue claim: the two `memory_embed_dim` pins are gone (8 test definitions, no skip marker) after the archived embedding-dimension Plan | Problem, AC-005 |
| `scripts/agent/context.py` | Confirms the pin's asserted behavior is currently implemented (`AgentContext.__init__` line 417 calls `ConfigLoader.restrict_to("agent.toml")` then builds the agent config), so an environment gate can let the pin run and pass | REQ-006, AC-003 |

## Acceptance Criteria
- `AC-001` (REQ-001): the checker's pins report an unconditional `@pytest.mark.skip` and a `@pytest.mark.skipif(True)` at function, class, and module-level `pytestmark` positions.
- `AC-002` (REQ-002): the pins report nothing for a conditional `skipif`, including a computed-constant condition, and the full-repository run lists none of the three existing conditional gates.
- `AC-003` (REQ-006): `tests/agent/test_context.py` contains no hardcoded-true skip condition, and `uv run pytest tests/agent/test_context.py -q` reports 19 passed, 0 skipped.
- `AC-004` (REQ-005): the rule text is present in the Test Taxonomy section, the new `### 23.` subsection exists in the Automated Checks section, and both `tools/TOOL_DESCRIPTIONS.md` rows describe the report-only list with unchanged exit codes; the docs structure, docs content-policy, docs consistency, and tool-descriptions-sync gates report nothing for the changed files.
- `AC-005` (REQ-003, REQ-007): `uv run python tools/check_test_taxonomy.py` exits 0 with no finding and no unconditional-skip entry, and `uv run python tools/check_adr_invariant_matrix.py` behaves as before; CI's pytest step and taxonomy gate keep their current exit behavior.
- `AC-006` (REQ-007): `git add -N` for the new pins, then `uv run python tools/run_validation_gates.py`, reports nothing for the changed files, including the `tools/` module-size gate against `tools/check_module_size_tools_baseline.txt`.

## Tests
- `REQ-001`/`REQ-002`/`REQ-003`: unit pins in `tests/tools/test_check_test_taxonomy.py` built on the existing temporary fixture-root pattern (`_fixture_root()`, `_baseline()`, `_run()`): unconditional `skip` on a test function, unconditional `skip` on a class, `skipif(True)` on a class, unconditional `skip` inside a module-level `pytestmark`, a conditional `skipif` (comparison and computed-constant forms), and a module with no skip marker; each asserts the exit code is unchanged and the case is reported through the informational path (`capsys` on the printed entry).
- `REQ-004`: the existing `TestReadOnly` pin (a module that raises at import time is still judged from source) must keep passing, and the new pins must not import any fixture module.
- `REQ-006`: the module's own pin is the regression: after the condition change the pin runs and passes in the standard suite environment, and it skips only when the named config file is genuinely absent (verified by running the module with `LLMAGENT_CONFIG_DIR` pointed at a directory without `agent.toml`).
- `REQ-005`: docs gates (`check_docs_structure.py`, `check_docs_content_policy.py --strict`, `check_docs_consistency.py`, `check_tool_descriptions_sync.py`) must pass for the changed documents; `tools/check_auto_check_inventory.py` must still report no findings, since no `Method = Auto` matrix cell is added.
- `REQ-007`: the tool's test module and the full suite per `rules/toolchain.md`.

## Documentation Impact
Required, driven by REQ-005. The targets are the governance documents named through
`docs/00_index.md`'s "Document References by Task" table (Governance rule text, governance
policy, and governance check inventory): `governance_01_documentation-policy.md`'s Test
Taxonomy section, a new subsection in `governance_04_documentation-checks.md`'s Automated
Checks section, and the checker's rows in `tools/TOOL_DESCRIPTIONS.md`. No ADR change: the
ownership decision is a test-suite governance rule, not an adopted design decision recorded
in the ADR corpus. Per `skills/DESIGN.md` Docs content policy, do not add a list of skipped
tests or a table of pins to any document.

## Assumptions
- The report-only form is the implemented default, per the Issue's own instruction ("implement the report-only form the current characterization rule uses unless the owner records otherwise"); the owner decision (UNK-01) can only flip the exit policy, not the detection design.
- `tests/agent/test_context.py` stays an unclassified module tracked by `tools/test_taxonomy_baseline.txt`: taxonomy classification is decided by `characterization`/`contract` markers (`TAXONOMY_MARKERS` line 71), and a skip marker is not a classification marker.
- The gate condition is satisfied in the standard suite environment: the conftest copies `config/` into the isolated root and sets `LLMAGENT_CONFIG_DIR`, and the pin body already supplies the eight MCP tokens `config/agent.toml` names.
- No `tools/` growth gate breach is expected: the checker is 17261 B and the rule is one helper plus a print path; the growth gate against `tools/check_module_size_tools_baseline.txt` is still run.
- Overlap note: no open Plan or procedure targets any row of this Plan. The open shared-domain plans overlap only on `tests/` generally and `docs/` governance generally; neither names a row of this table (`tools/check_plan_target_overlaps.py` confirms at Step 8b).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the unconditional-skip finding blocks a merge or is report-only. Recommendation: report-only — the Issue's own AI Implementation Instruction says so, the Issue's constraint requires CI behavior to stay unchanged unless decided otherwise, the Issue's third Acceptance Criterion requires the repository not to be left failing, and the only existing report-only precedent in this checker is the characterization section of the JUnit report. | No owner record beyond the Issue's unresolved question; no governance rule states a merge condition for a skip finding | Owner decision. If the owner chooses blocking, the change is confined to the report path's exit policy in `tools/check_test_taxonomy.py` plus a Governance Verification Matrix row (GV-027) and the same documentation rows; the detection design is identical either way, so the Plan needs only an amendment of that one policy point, not a re-scope | False |
| UNK-02 | How the environment gate for `tests/agent/test_context.py` is satisfied in practice: recommendation is a `pytest.mark.skipif` on a module-level computed absence check of `resolve_config_dir() / "agent.toml"` (`scripts/shared/runtime_paths.py`), keeping the pin's own token handling, rather than a new fixture or a new environment variable. | No owner record on which mechanism (existing fixture, environment variable, or absence-based skip) is preferred; whether the owner wants the pin to skip when the file is absent or to fail is a policy preference, not a code fact | Owner confirmation during implementation review. The absence check is satisfiable and testable today (evidence: `tests/conftest.py:187`, `:336-346`, and a passing construction run in the suite environment), and it does not change any target row or symbol contract, so implementation proceeds with the recommendation | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_test_taxonomy.py` | Modify | Consumed as the CLI gate only (CI `lint` job, `run_validation_gates.py`, `rules/tool-gates.md` fast gate) and as a library by `tools/fix_procedure_records.py`, `tools/build_taxonomy_records.py`, `tools/close_phase4_cycles.py`, `tools/apply_phase4_cycle.py`, which use `load_registry_paths`, `has_requirement_citation`, and `TAXONOMY_MARKERS` only; none reads the findings list, so no consumer of the new field exists | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_test_taxonomy.py` | Modify | The tool's own test module only; all pins build temporary fixture roots and never touch the real repository | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_context.py` | Modify | One test module; the previously-skipped pin newly executes `AgentContext()` construction inside the suite, so its environment handling and the conftest ConfigLoader state reset are the shared-state risk | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_01_documentation-policy.md` | Modify | Governance rule text read by the docs consistency and structure gates; no test pins the Test Taxonomy section's content | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Adds one Automated Checks subsection; consumed by `tools/check_auto_check_inventory.py` (matrix cells only, unchanged) and `tests/tools/test_check_docs_consistency_port.py` (Domain Consistency Check section only) | 13 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Two rows of one file; read by the tool-descriptions sync gate | 131 | High (100% single author) | not applicable (not rsynced) |

## Design
- Two output streams, one exit policy. `find_findings()` keeps its six blocking categories unchanged. The new rule produces a separate list (`unconditional-skip` cases) collected during the scan and rendered by its own print path in `main()`; `exit_code` is computed exactly as today (`1 if findings else 0`, plus the JUnit `blocking_failure()` rule). The list is informational in both modes, so no consumer can mistake it for a hard failure and the CI exit behavior is untouched. This is the single policy point UNK-01 can change.
- Detection is a strict literal test, not an evaluation. A marker qualifies when it is `@pytest.mark.skip` (bare attribute or call with no condition) or `@pytest.mark.skipif` whose first positional argument is an `ast.Constant` with value `True`. Any other first argument — including a negation, a comparison, or a module-level computed constant such as `not Path(_VEC_SO).exists()` — is treated as a conditional environment gate. The three real conditional modules (`tests/agent/memory/test_memory_vec_session.py`, `tests/deploy/test_init_db_schema_gate.py`, `tests/tools/test_fill_affected_areas.py`) are the model for the negative pins, and `tests/tools/test_check_adr_invariant_matrix.py`'s and `tests/tools/test_run_cited_adr_tests.py`'s source-text string literals are out of scope because `scan_modules()` walks only `tests/**/test_*.py` files and reads decorators from parsed AST nodes, never from string content.
- Same AST pass, no import, no new scope risk. A small helper classifies a decorator list and returns the unconditional skip kinds with their decorated node names; `scan_module()` calls it for the module-level `pytestmark`, for classes, and for test functions. `ModuleScan` gains one field for those cases; it is constructed only inside `scan_module()` (verified: no other construction site exists in `tools/` or `tests/`), so no consumer signature changes. Keeping the classification in a helper is also the mitigation for `scan_module()`'s existing cyclomatic complexity of 13 (radon) under the `tools/` size gate.
- Ownership boundary is explicit in the documentation, not in code coupling: `tools/check_adr_invariant_matrix.py` keeps citation-based skip reporting for matrix-cited nodes; the taxonomy checker owns suite-wide unconditional markers. Neither imports the other's rule.
- Baseline and classification interaction: skip markers are not taxonomy markers, so the new rule cannot make `tests/agent/test_context.py` classified and cannot trigger `baseline-entry-classified`; `tools/test_taxonomy_baseline.txt` stays unchanged.
- Consumer-scan note: this Plan adds no public API and removes no symbol; the only shared structure it extends is `ModuleScan`, whose sole construction site is `scan_module()` in the same file, and the four library consumers listed in Affected areas read `load_registry_paths`, `has_requirement_citation`, and `TAXONOMY_MARKERS`, none of which change. Predictable fallout checks considered: module size gate (row 1, mitigated as above), skill size ceilings (no skill file changes), pinned counts (`tools/TOOL_DESCRIPTIONS.md`'s "Reports six categories, all hard failures" phrase must be reworded in the same commit, since the checker now also prints a seventh informational category), and tool inventory (no new tool, so `tools/check_auto_check_inventory.py` and `routing.md`'s tool tables stay consistent without a new row).
- Governance Verification Matrix: no new `Method = Auto` row is added. A GV row asserts an enforcement status, which is exactly what UNK-01 has not settled; adding one would record a blocking status the owner has not decided. The rule text in `governance_01` states the report-only status.

## Implementation steps
1. **Phase 1: Checker rule**
   - [ ] Add the unconditional-skip classification helper and the `ModuleScan` field, and extend the AST pass in `tools/check_test_taxonomy.py` to cover test functions, classes, and module-level `pytestmark` (REQ-001, REQ-002, REQ-004; `tools/check_test_taxonomy.py`)
   - [ ] Add the report-only print path in `main()` that never enters `find_findings()` and never changes `exit_code`, and extend the module docstring's findings/report text to separate hard findings from the informational list (REQ-003; `tools/check_test_taxonomy.py`)
2. **Phase 2: Checker pins**
   - [ ] Add the four scenario pins (unconditional `skip`, unconditional `skipif(True)`, conditional `skipif` including the computed-constant form, no skip marker) and the exit-code-unchanged pins on the existing fixture-root pattern in `tests/tools/test_check_test_taxonomy.py`, keeping the existing 40 pins' asserted behavior (REQ-001, REQ-002, REQ-003, REQ-007; `tests/tools/test_check_test_taxonomy.py`)
3. **Phase 3: Environment gate for the pin**
   - [ ] Replace the hardcoded `skipif(True)` with a module-level computed absence condition on the config file named by the reason, resolved through the shared config-dir resolver, keeping the pin's body and environment handling unchanged (REQ-006; `tests/agent/test_context.py`)
4. **Phase 4: Documentation**
   - [ ] Record the rule and its report-only status in the Test Taxonomy section (REQ-005; `docs/00_governance/governance_01_documentation-policy.md`)
   - [ ] Add the new Automated Checks subsection documenting the checker's behavior including the informational list (REQ-005; `docs/00_governance/governance_04_documentation-checks.md`)
   - [ ] Update both the routing-table row and the tool-catalog row, rewording "Reports six categories, all hard failures" to match the checker's docstring in the same commit (REQ-005; `tools/TOOL_DESCRIPTIONS.md`)
5. **Phase 5: Verification**
   - [ ] Run the tool's test module, the real-repository checker, the invariant-matrix checker, the docs and tool-sync gates, the `tools/` module-size gate, and the full suite per `rules/toolchain.md` (REQ-007; `tools/check_test_taxonomy.py`, `tests/tools/test_check_test_taxonomy.py`, `tests/agent/test_context.py`, `docs/00_governance/governance_01_documentation-policy.md`, `docs/00_governance/governance_04_documentation-checks.md`, `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Deployment validation check: no `deploy.sh` copy line is needed for any row (all six are rsynced repository files; `tests/` and `docs/` are not deployed targets, `tools/` is rsynced per `rules/env.md`); confirm with the deploy-scope review that `deploy.sh` is untouched (REQ-007; `tools/check_test_taxonomy.py`)

### Release units
**Unit**: checker-and-pins | **Phases**: 1, 2 | **Reason**: the new pins call the rule added in Phase 1, and Phase 1 alone leaves the rule untested; neither phase passes the full-suite validation on its own.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_test_taxonomy.py` | Unit pins against temporary fixture roots | `uv run pytest tests/tools/test_check_test_taxonomy.py -q` | All pins pass, including the four new scenarios and the unchanged exit-code assertions |
| `tools/check_test_taxonomy.py` | Real-repository integration | `uv run python tools/check_test_taxonomy.py` | Prints `test taxonomy: no findings`, no unconditional-skip entry, exit 0 |
| `tools/check_test_taxonomy.py` | Ownership-boundary integration | `uv run python tools/check_adr_invariant_matrix.py` | Exit and output unchanged from the evidence revision |
| `tests/agent/test_context.py` | Integration in the standard suite environment | `uv run pytest tests/agent/test_context.py -q` | 19 passed, 0 skipped; with `LLMAGENT_CONFIG_DIR` set to a directory without `agent.toml`, the pin skips and the rest pass |
| `docs/00_governance/governance_01_documentation-policy.md`, `docs/00_governance/governance_04_documentation-checks.md` | Documentation gates | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_auto_check_inventory.py` | No findings; the auto-check inventory still reports no documented-but-absent or drifted auto-checks |
| `tools/TOOL_DESCRIPTIONS.md` | Sync gate | `uv run python tools/check_tool_descriptions_sync.py` | No drift between the catalog rows and `tools/*.py` |
| `tools/check_test_taxonomy.py` | Size gate | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | No growth finding for the changed tool |
| All rows | Full-suite gate pass | `git add -N` new pins, then `uv run python tools/run_validation_gates.py` | Reports nothing for the changed files |

## Risks
- **Risk**: the newly runnable `AgentContext()` construction in `tests/agent/test_context.py` fails or leaks shared state into other tests (it mutates `MCP_*_AUTH_TOKEN` and `AGENT_RESTRICT_CONFIG` and asserts on `ConfigLoader._allowed_files`) → **Mitigation**: the pin restores every variable it changes in its `finally` block, the conftest autouse fixture resets ConfigLoader state between tests, and the full suite plus `run_validation_gates.py` must pass before the Plan's Phase 5 is marked complete; if construction proves host-dependent, revert the row to its pre-modification state and re-open UNK-02 rather than widening the skip.
- **Risk**: a report-only list can grow silently, since nothing blocks on it → **Mitigation**: the printed entries name module path and decorated node on every run of the gate and the CI report step, and the governance text states that an unconditional pin must either be fixed or recorded in the Issue inventory; a blocking decision remains available through UNK-01 without re-design.
- **Risk**: false positives on conditional gates (`not Path(...).exists()`, `not _UV_PROJECT.is_file()`, `shutil.which("git") is None`) would turn three legitimate environment gates into reported cases → **Mitigation**: the literal-`True`-only rule plus pins modeled on those three modules (REQ-002, AC-002), and an AST scan of the whole suite at the evidence revision confirms exactly one qualifying case today.
- **Risk**: `tools/TOOL_DESCRIPTIONS.md` currently states "Reports six categories, all hard failures"; leaving that sentence while the checker prints a seventh informational category creates documentation drift that a reader could misread as blocking → **Mitigation**: Phase 4 lands in the same commit as Phase 1's docstring change, and the sync plus docs-consistency gates run in Phase 5.
- **Risk**: `tests/tools/test_check_test_taxonomy.py` asserts only exit codes (`_run()` returns `ctt.main(...)`) and never captures stdout, so a report-only rule could land with a pin that asserts the wrong property → **Mitigation**: the new pins assert both the printed entry (via `capsys`) and the unchanged exit code, and the existing 40 pins keep their asserted behavior unchanged (REQ-007).
- **Risk**: the Issue's stale claims (three unconditional pins, line 106, an existing governance_04 subsection) could be carried into procedures → **Mitigation**: this Plan records the corrected facts in Problem and in each row's Repository Evidence, and the Issue's claims were verified against the current source at the Evidence revision.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Checker rule (`tools/check_test_taxonomy.py`) | Completed | — | 20261210-234238 | procedures generated 20261210-213047 |
| 2 | Phase 2: Checker pins (`tests/tools/test_check_test_taxonomy.py`) | Completed | — | 20261210-234517 | procedures generated 20261210-213047 |
| 3 | Phase 3: Environment gate for the pin (`tests/agent/test_context.py`) | Completed | — | 20261210-234517 | procedures generated 20261210-213047 |
| 4 | Phase 4: Documentation (`docs/00_governance/governance_01_documentation-policy.md`, `docs/00_governance/governance_04_documentation-checks.md`, `tools/TOOL_DESCRIPTIONS.md`) | Completed | — | 20261210-234517 | procedures generated 20261210-213047; all three rows edited (governance_01 Test Taxonomy sentence, governance_04 `### 23.`, TOOL_DESCRIPTIONS rows 129 and 335). Marked at close: the tool reads only backticked paths in `Related target files` and those lines cited the path inside a parenthetical, so `close_procedures_batch.py` could not verify this step from the archived procedures. |
| 5 | Phase 5: Verification | Completed | 20261210-234218 | 20261210-234218 | End-of-batch run (plan batch): full suite -n logical with coverage, 4 failed / 19029 passed / 1 skipped, all failures from the out-of-scope untracked tests/tools/test_legacy_memory_surface_inventory.py; diff-cover pass at 90%. compare_test_baseline.py: no new failure attributable to this batch; 1 baseline entry now passes (tests.mcp_servers.cicd.test_mcp_server_health_status.TestRagPipelineServerHealth::test_degraded_when_embed_url_not_configured) and 1 entry did not run. The checker reports no unconditional skip on the checked-in tree after procedure 03 landed. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-213047_01_tools_check_test_taxonomy.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261210-213047_02_tests_tools_test_check_test_taxonomy.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261210-213047_03_tests_agent_test_context.py.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261210-213047_04_docs_00_governance_governance_01_documentation-policy.md.md | 4,5 | Procedure | Completed | — | — |
| implementations/20261210-213047_05_docs_00_governance_governance_04_documentation-checks.md.md | 4,5 | Procedure | Completed | — | — |
| implementations/20261210-213047_06_tools_TOOL_DESCRIPTIONS.md.md | 4,5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261209-180645_test003_skip-marker-rule-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-204922
- **Evidence revision**: 05a39e5497a7a7f7d501d1302682d0cdbb7d9337
- **Related target files**: `tools/check_test_taxonomy.py`, `tests/tools/test_check_test_taxonomy.py`, `tests/agent/test_context.py`, `docs/00_governance/governance_01_documentation-policy.md`, `docs/00_governance/governance_04_documentation-checks.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; checker docstring findings list lines 17-25 carries no skip rule | `tools/check_test_taxonomy.py` | 1, 5 | AC-001, AC-002, AC-005 | `tests/tools/test_check_test_taxonomy.py` | Explicit in issue |
| REQ-002 | Issue Constraints ("Do not convert existing conditional environment gates into findings"); AST scan of the suite's four skip sites | `tools/check_test_taxonomy.py` | 1, 5 | AC-001, AC-002, AC-005 | `tests/tools/test_check_test_taxonomy.py` | Explicit in issue |
| REQ-003 | Issue Constraints (CI single-run, no baseline without a recorded decision) and AI Implementation Instruction (report-only form) | `tools/check_test_taxonomy.py` | 1, 5 | AC-001, AC-002, AC-005 | `tests/tools/test_check_test_taxonomy.py` | Explicit in issue |
| REQ-004 | Issue Constraints (read-only, AST-only) and Background (`scan_module()` lines 176-213) | `tools/check_test_taxonomy.py` | 1, 5 | AC-001, AC-002, AC-005 | `tests/tools/test_check_test_taxonomy.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `tests/tools/test_check_test_taxonomy.py` | 2, 5 | AC-001, AC-006 | `tests/tools/test_check_test_taxonomy.py` | Explicit in issue |
| REQ-002 | Issue Required Changes ("reports nothing for a conditional `skipif`") | `tests/tools/test_check_test_taxonomy.py` | 2, 5 | AC-001, AC-006 | `tests/tools/test_check_test_taxonomy.py` | Explicit in issue |
| REQ-003 | Issue AI Implementation Instruction | `tests/tools/test_check_test_taxonomy.py` | 2, 5 | AC-001, AC-006 | `tests/tools/test_check_test_taxonomy.py` | Explicit in issue |
| REQ-007 | Issue Testing Expectations ("keep the existing 40 pins' asserted behavior unchanged") and Acceptance Criteria | `tests/tools/test_check_test_taxonomy.py` | 2, 5 | AC-001, AC-006 | `tests/tools/test_check_test_taxonomy.py` | Explicit in issue |
| REQ-006 | Issue Required Changes and Unresolved Questions (resolved by the maintainer 2026-12-09) | `tests/agent/test_context.py` | 3, 5 | AC-003 | `tests/agent/test_context.py` | Explicit in issue |
| REQ-005 | Issue Documentation Impact | `docs/00_governance/governance_01_documentation-policy.md` | 4, 5 | AC-004 | `tests/tools/test_check_docs_structure.py`, `tests/tools/test_check_docs_content_policy.py` | Explicit in issue |
| REQ-005 | Issue Documentation Impact; verified absence of a `check_test_taxonomy.py` subsection in the Automated Checks section | `docs/00_governance/governance_04_documentation-checks.md` | 4, 5 | AC-004 | `tests/tools/test_check_docs_structure.py`, `tests/tools/test_check_auto_check_inventory.py`, `tests/tools/test_check_docs_consistency_port.py` | Confirmed by repository evidence |
| REQ-005 | Issue Required Changes (the tool's row) | `tools/TOOL_DESCRIPTIONS.md` | 4, 5 | AC-004 | `tests/tools/test_check_tool_descriptions_sync.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-213047 -->
