# Report unconditional skip markers in the test-taxonomy checker

## Priority
Medium

## Summary
The skip-family rule reaches only test nodes cited by an ADR invariant-matrix row, so a pin whose skip
condition is unconditional and whose requirement is not cited there never appears in any gate output. The
maintainer decided on 2026-12-09 that the test-taxonomy checker owns this rule, so it gains an AST-read rule
for unconditional `skip` and `skipif(True)`, the matrix checker keeps only its citation-based reporting, and
the one permanently-unrunnable pin becomes a satisfiable environment gate.

## Background
- `tools/check_adr_invariant_matrix.py` detects skip-family markers (`REQ-002`, line 106) and reports
  a cited node carrying one only when its matrix row records no `Exception: <id>` reference
  (lines 243-246) (Evidence: `Explicit in code`, Confidence High).
- `tools/check_test_taxonomy.py` enforces the classification, citation, and baseline rules
  (`governance_01` Test Taxonomy) and contains no skip rule; its documented findings are the six listed in
  its docstring (lines 17-25) and `TAXONOMY_MARKERS` is `("characterization", "contract")` (line 71)
  (Evidence: `Explicit in code`, Confidence High).
- The taxonomy checker reads `pytestmark` and test decorators from the AST and never imports a module, which
  is the property a new skip rule must keep (docstring lines 11-12, `scan_module()` lines 176-213)
  (Evidence: `Explicit in code`, Confidence High).
- Three real pins are permanently skipped and are cited by no matrix row:
  `tests/agent/test_startup_memory_failures.py:102` and `:115` (plain `@pytest.mark.skip`, reason
  `Feature not implemented: memory_embed_dim validation`) and `tests/agent/test_context.py:22`, a
  class-level `skipif(True)` with reason `Requires real config/agent.toml with valid MCP auth tokens`
  (Evidence: `Explicit in code`, Confidence High).
- `TestRestrictToUnconditional` asserts `REQ-001`, which the current code implements, yet its condition is
  hardcoded `True`, so the pin can never run on any host, including one where the required file exists
  (Evidence: `Explicit in code`, Confidence High).
- Matches at `tests/tools/test_check_adr_invariant_matrix.py:615,620` and
  `tests/tools/test_run_cited_adr_tests.py:149` are string literals of module source used as checker input,
  not markers on real tests, so they are outside this issue (Evidence: `Explicit in code`, Confidence High).
- `tests/tools/test_check_test_taxonomy.py` has 40 pins and none covers a skip-family marker, so the rule has
  no pin today (Evidence: `Explicit in code`, Confidence High).
- This finding is `F-002` of `docs/test_audit_report.md`; the scope decision is that report's Additional
  Confirmation Item, and the pins above are its cases.

## Problem
A skipped pin produces no signal anywhere: the taxonomy gate does not read markers, and the gate that reports
skips only reads cited nodes. The result is a requirement recorded as verified by a pin that cannot execute,
and no way to tell a permanently dead pin from a legitimate conditional environment gate — conditional gates
exist in `tests/deploy/`, `tests/agent/memory/`, `tests/shared/`, `tests/db/`, `tests/mcp_servers/`, and
`tests/tools/` and must remain.

## Reason for Change
The ownership boundary between the two checkers is undefined for the rest of the suite. Settling it makes the
three existing unconditional pins visible to a gate, and a gate that reports them is the only place a future
one becomes visible without a quarterly review.

## Implementation Intent
Keep the responsibilities separate as the maintainer decided: the invariant-matrix checker owns citation-based
reporting for nodes the matrix cites, and the test-taxonomy checker owns the rule for unconditional `skip` and
`skipif(True)` across the whole suite, read from the AST. Add the finding category to the checker, its
documented findings list, and its test module. `tests/agent/test_context.py:22` becomes a condition that can
be satisfied by the environment it names, so the pin runs; it is not recorded as permanently unrunnable.

## Target Files or Areas
- `tools/check_test_taxonomy.py`
- `tests/tools/test_check_test_taxonomy.py`
- `tests/agent/test_context.py`
- `docs/00_governance/governance_01_documentation-policy.md` (the Test Taxonomy section)
- `docs/00_governance/governance_04_documentation-checks.md` (the checker's documented behavior)
- `tools/TOOL_DESCRIPTIONS.md` (the tool's row)

## Required Changes
- Add the rule to `tools/check_test_taxonomy.py`: report unconditional `skip` and `skipif(True)` on a test
  function, class, or module-level `pytestmark`, and report nothing for a `skipif` whose condition is
  evaluated from the environment.
- Add the finding to the checker's documented findings list and to `tools/TOOL_DESCRIPTIONS.md`'s row.
- Add pins in `tests/tools/test_check_test_taxonomy.py`: unconditional `skip`, unconditional `skipif(True)`,
  a conditional `skipif`, and a module with no skip marker; keep the existing 40 pins' asserted behavior
  unchanged.
- Change `tests/agent/test_context.py:22` from a hardcoded `True` to a condition that the named environment
  can satisfy, keeping the pin's asserted behavior.
- The three pins the rule reports are handled by their own issues or by the condition change: the two
  `memory_embed_dim` pins are un-skipped by `issues/20261209-180644_test002_embedding-dimension-pins.md`.

## Constraints
- The taxonomy gate is read-only and must not import a test module, so the rule is read from the AST
  (`rules/toolchain.md`, test-taxonomy gate note).
- `rules/tool-gates.md` already keys the taxonomy gate on a changed test module or `pyproject.toml` marker, so
  adding a rule can turn currently clean runs into findings; the decision must say whether the new finding
  blocks or is report-only, consistent with the current characterization/contract behavior (report-only for
  characterization, blocking for contract).
- Do not convert existing conditional environment gates into findings, and do not add a baseline entry to
  suppress the three existing cases without a recorded decision.
- CI keeps a single pytest run and prints the two suite sections from its JUnit XML, so a report-only rule
  must not change the CI exit status unless the decision says it blocks.
- `tools/*.py` growth is checked by `uv run python tools/check_module_size.py --scripts-dir tools
  --baseline tools/check_module_size_tools_baseline.txt` (`rules/tool-gates.md`).

## Acceptance Criteria
- `tools/check_test_taxonomy.py` reports a finding for an unconditional `skip` and for `skipif(True)`, and
  reports nothing for a conditional `skipif`; both pins pass.
- `tests/agent/test_context.py` has no hardcoded-true condition and its pin runs.
- The full run reports no finding for the three pins once their own issues land, so the rule does not leave
  the repository in a failing state.
- `uv run python tools/check_test_taxonomy.py` and `uv run python tools/check_adr_invariant_matrix.py`
  behave as the decision states, and the CI step does not change behavior unless the decision says it must.
- `git add -N` for new pins, then `uv run python tools/run_validation_gates.py`, reports nothing for the
  changed files.

## Testing Expectations
- Unit pins in `tests/tools/test_check_test_taxonomy.py` using a temporary module source: unconditional
  `skip`, unconditional `skipif(True)`, conditional `skipif`, and a module with no skip marker.
- A pin that the checker does not import the module it reads, which the existing `TestReadOnly` pin already
  asserts; keep it passing.
- Documentation consistency check for the rule text in `governance_01` and `governance_04`, and the tool
  description sync gate for the changed row.
- Run the tool's test module and the full suite per `rules/toolchain.md`.

## Documentation Impact
Documentation changes only for the rule and its owner: the Test Taxonomy section of `governance_01`, the
checker's documented behavior in `governance_04`, and the `tools/TOOL_DESCRIPTIONS.md` row. Do not add a list
of skipped tests or a table of pins, per `skills/DESIGN.md` Docs content policy — remove. The decision that
the taxonomy checker owns the rule is recorded here, so no new Needs Confirmation entry is added; the
blocking-versus-report-only question remains open and must stay as a Needs Confirmation item until the owner
answers it.

## Out of Scope
- The embedding-dimension requirement itself and the decision to implement it, which is
  `issues/20261209-180644_test002_embedding-dimension-pins.md`.
- Conditional environment gates in `tests/deploy/`, `tests/agent/memory/`, `tests/shared/`, `tests/db/`,
  `tests/mcp_servers/`, and `tests/tools/`.
- The conftest autouse-fixture manifest and the shared test-stub fixture.
- Adding retry or rerun behavior for skipped tests.
- `tools/check_adr_invariant_matrix.py`, which keeps its existing citation-based rule unchanged.

## Dependencies
- Depends on `issues/20261209-180340_test001_conftest-manifest-coverage.md` only for the general rule that a
  checker's documented responsibility must match what it reads; no execution order is required.
- Related to `issues/20261209-180644_test002_embedding-dimension-pins.md`, which does not depend on this
  issue; the order between them only changes which pins the rule reports at the moment each lands.
- Sibling check result: no open issue or plan touches `tools/check_test_taxonomy.py`; the procedures that
  created and extended it are archived (`implementations/done/20261126-232726_02_...`,
  `20261128-095153_05_...`). No open workitem names `tests/agent/test_context.py` or
  `tests/tools/test_check_test_taxonomy.py`.

## Unresolved Questions
- Which checker owns unconditional skips. Resolved by the maintainer on 2026-12-09: the test-taxonomy checker
  owns it, so it gains the rule for unconditional `skip` and `skipif(True)`, read from the AST. The matrix
  checker keeps only its citation-based reporting for nodes the matrix cites.
- Whether the finding blocks a merge or is report-only. `不明`; the current characterization rule is
  report-only, and a skip rule has no recorded merge condition.
- Whether `tests/agent/test_context.py:22` is meant to be an environment gate that a fixture should be able to
  satisfy, or a pin recorded as permanently unrunnable. Resolved by the maintainer on 2026-12-09: it is an
  environment gate, so its hardcoded `True` becomes a condition that can be satisfied and the pin runs.
- How the condition is satisfied in practice, since the pin needs a real `config/agent.toml` with valid MCP
  auth tokens: an existing fixture, an environment variable, or a skip when the file is absent. `不明`.

## AI Implementation Instruction
Implement the rule the maintainer assigned to the taxonomy checker, reading markers from the AST and never
importing a test module. Keep the distinction between unconditional and conditional markers explicit, and do
not add a baseline or suppression file. Do not change any existing conditional gate. Do not choose the
blocking-versus-report-only policy by yourself; implement the report-only form the current characterization
rule uses unless the owner records otherwise. Keep changes confined to the named checker, its test module, the
one pin named above, and the governance documents.

## Traceability
- **Workflow phase**: issue-creator (from test-audit Tasks)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261209-180645
- **Related target files**: tools/check_test_taxonomy.py, tests/tools/test_check_test_taxonomy.py, tests/agent/test_context.py, docs/00_governance/governance_01_documentation-policy.md, docs/00_governance/governance_04_documentation-checks.md, tools/TOOL_DESCRIPTIONS.md
