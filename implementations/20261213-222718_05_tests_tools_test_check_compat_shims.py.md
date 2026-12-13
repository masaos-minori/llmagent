## Goal

- Add the tests that prove the speed-up changed nothing: the prefiltered-versus-unfiltered equivalence over planted positives, the no-anchor-is-never-skipped case, a planted positive per AST rule plus a none-of-the-literals case, and the `--jobs` parity plus forced-worker-failure nodes (`REQ-001`, `REQ-002`, `REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- Phase 5 is outside the Plan's `checker speed-up pair` unit (Phases 2-3); this row is that pair's test evidence and its own schedulable unit.
- In scope: new nodes in `tests/tools/test_check_compat_shims.py` (113 test functions, 56,405 B at `06fdd8112`; `--collect-only` reports 191 nodes there once parametrization is counted), and the fix-up of the two existing subprocess tests that copy the checker into a temporary directory (`:605-612` and `:880-890`) so they also copy the new helper module.
- Out of scope: `tests/tools/test_run_validation_gates.py`, `tests/tools/test_no_compatibility_policy_gate.py` and `tests/tools/test_check_tool_descriptions_sync.py` — the Plan's `Tests` section records "no new node" for `REQ-004`/`REQ-008` and those files stay as they are.

## Assumptions

- The live corpus reports 0 findings, and the probes recorded 210 findings when the allowlist is bypassed and 3 findings in allowlisted files for the AST rules, so an equivalence claim is only meaningful over planted text (`Implementation Target Files` row 5 evidence).
- A pattern category is a group in the `COMPAT_PATTERNS` table (`tools/check_compat_shims.py:46-147`); "at least one positive per compat pattern category and per AST rule" (`AC-2`) is satisfied by one planted file per category plus one planted positive per AST rule, generated from the tables themselves rather than hand-written literals, so the coverage cannot silently shrink when a pattern is added later.
- `main()` takes no `argv` parameter and reads `sys.argv`, so the parity nodes drive it with `monkeypatch.setattr(sys, "argv", [...])` the way `:255-300` already does; the end-to-end nodes use `subprocess.run` the way `:602-615` already does.
- Existing tests reach the stage functions by direct import (`:21-38`), which is the shape new nodes should follow so the equivalence test does not depend on argument parsing.

## Design decisions

- The equivalence node compares two loops over one planted corpus: the production `check_compat_patterns` (`tools/check_compat_shims.py:577-593`) and a local unfiltered reference implemented inside the test file that iterates `_COMPAT_RE` directly. The reference lives in the test, not in `tools/`, so no unfiltered production path is shipped (`REQ-004` keeps the tool single-path).
- Issue strings are compared as ordered lists, not sets: identical findings in identical order is what `REQ-001` promises, and a set comparison would hide a line-order regression.
- The no-anchor node asserts the skip-safety contract in the direction that matters: a pattern whose derivation yields no usable literal is still applied to a file that contains none of any other pattern's literals, so "no anchor" can only cost time, never a finding.
- The AST guard nodes are one planted positive per rule (`check_mcp_health_reexport_import`, `check_gateless_discovery_construction`, and each `check_contract_guards` table entry) in a file containing that rule's anchor, plus one file containing none of `AST_RULE_ANCHORS` where every AST stage must report nothing; the parity node that keeps the anchor set honest reads this module's guard tables (`GUARDED_DATACLASS_DEFAULTS`, `GUARDED_DEFAULTED_PARAMS`, `_MCP_HEALTH_REEXPORT_NAMES`) and asserts each name appears in `AST_RULE_ANCHORS` (`tools/_compat_pattern_prefilter.py`), which is the Plan's mitigation for a future AST rule added without its literal.
- The pool nodes assert three things separately: `--jobs 1` and `--jobs 2` produce byte-identical stderr and the same exit code on both the live corpus and a planted corpus; findings keep sorted-file order under the pool; and a worker that raises produces exit 1 with a printed failure rather than a quiet pass.
- The `pytest -k` selectors the Plan's `Validation plan` uses (`-k prefilter`, `-k ast_guard`) are honored by naming the new classes and nodes so those substrings match, otherwise the Plan's documented commands select nothing and a green run means nothing.

## Alternatives considered

- Comparing prefiltered output against a snapshot of expected findings: rejected — a snapshot records today's answer, not the invariant (prefiltered equals unfiltered), and it silently accepts a lost finding if the snapshot is regenerated.
- Parametrizing over all 84 compat patterns with one file each: kept as the coverage mechanism for the equivalence corpus, but not as the equivalence assertion itself, because a per-pattern pass does not prove the narrowed loop equals the full loop on a mixed file.
- Running the pool nodes over the live corpus only: rejected — the live corpus has 0 findings, so parity over it proves nothing about ordering or failure handling; a planted corpus with findings in three files is required.
- Adding the pool failure test by killing a worker process: rejected as flaky; a planted file whose processing raises (or a monkeypatched worker) is deterministic and does not depend on host scheduling.

## Implementation
### Target file
`tests/tools/test_check_compat_shims.py` (modify)

### Procedure
1. Extend the import block (`:21-38`) with the new helper's names (`derive_anchors`, `live_patterns`, `AST_RULE_ANCHORS`, `needs_ast_parse`) and `_COMPAT_RE` from `tools.check_compat_shims`.
2. Add the unfiltered reference helper inside this test module (a local function iterating `_COMPAT_RE` over stripped lines, mirroring the production loop's shape).
3. Add a `TestCompatPrefilterEquivalence` (new) class (name contains `prefilter`): the planted-corpus equivalence node built from `COMPAT_PATTERNS` categories, the no-anchor-never-skipped node, and the derivation-conservatism nodes (each accepted anchor appears in its own pattern's literal text).
4. Add a `TestAstParseGuard` (new) class (name contains `ast_guard` (new)): one planted positive per AST rule, the none-of-the-literals file asserting every AST stage reports nothing, and the anchor-set parity node against this module's guard tables.
5. Add a `TestJobsParity` (new) class: `--jobs 1` versus `--jobs 2` on the live corpus and on a planted corpus with findings in three files (byte-identical stderr, same exit code, sorted-file order), and the forced-worker-failure node asserting exit 1 plus a printed failure.
6. Update the two existing subprocess tests at `:605-612` and `:880-890` to copy `tools/_compat_pattern_prefilter.py` alongside `tools/check_compat_shims.py` and `tools/_compat_leftover_phrases.py`; this fix-up lands in the same commit as procedure `20261213-222718_03`'s checker change, because the checker's new import makes those copies incomplete the moment it lands.
7. Confirm the module's node count grew and the live corpus still reports 0 findings: `uv run pytest tests/tools/test_check_compat_shims.py -q --collect-only | tail -1`.

### Method
- Reuse this file's existing fixtures rather than inventing new plumbing: `tmp_path` for planted corpora, `monkeypatch.setattr(sys, "argv", [...])` for `main()` runs, `capsys` for stderr assertions, and `check_all(doc.read_text(), doc, allowlist=set())` for direct stage calls (the shape at `:595-600`).
- Build planted text from the pattern tables at test time (`COMPAT_PATTERNS`, `ADR_PROHIBITED_PATTERNS`, `LEFTOVER_PHRASES`) so a new pattern is covered without editing the test; when a pattern's text cannot be turned into a valid planted line mechanically, write that pattern's positive by hand and record which ones were hand-written.
- Keep planted lines distinct from the checker's own allowlist: pass `allowlist=set()` for direct stage calls, and for `main()`-level nodes plant inside `tmp_path` so the real `tools/compat_exceptions.toml` cannot exempt the planted file.
- For the failure node, monkeypatch the module-level worker in `tools.check_compat_shims` to raise, or plant a file whose read raises `OSError`, and assert `main()` returns 1 with the failure named in stderr.
- Assert on exact issue strings using the production format (`{filepath}:{line}: backward compatibility leftover — '{name}': {stripped}`) rather than substrings, because `REQ-001` promises unchanged strings, not merely unchanged counts.

### Details
- The reference loop must mirror the production per-line shape (strip each line, 1-based numbering) — comparing a whole-content `finditer` reference against a per-line production loop would produce a false failure, and the Plan already recorded that whole-content `finditer` is not output-identical.
- Anchor derivation nodes assert the two soundness properties separately: an accepted anchor is a substring of the pattern's own literal text, and every match the pattern produces contains it (verified by matching the pattern against the planted positive and checking the anchor is present in the match text).
- The none-of-the-literals planted file must still be valid Python that a syntax-tree rule could plausibly inspect (for example a plain function definition), so the node proves the guard skipped a parseable file rather than a broken one.
- Live-corpus nodes must not assert wall times: timing is recorded by the Plan's `Phase 7` measurements, not by a test, which would be host-dependent and flaky.
- Keep line length 88 and English comments (`rules/coding.md`); this file has no size gate (`rules/tool-gates.md:21-22` cover `scripts/` and `tools/` only), but stay near the existing density so the module remains reviewable.

## Compatibility considerations

- `REQ-008`: the existing 113 nodes stay green and `tests/tools/test_run_validation_gates.py`, `tests/tools/test_no_compatibility_policy_gate.py` and `tests/tools/test_check_tool_descriptions_sync.py` are not edited; the only existing nodes touched are the two subprocess copy lists, whose intent (an isolated end-to-end run) is preserved.
- The test module imports `tools/_compat_pattern_prefilter.py` directly, so the import-layer contract (`skills/DESIGN.md` Shared Vocabulary) must allow `tests/` to import a private `tools/` module — it already does for `tools._compat_leftover_phrases` at `:17-20`.
- Python 3.13 and 3.14 both run this repository's tests (`AGENTS.md` Environment); the pool nodes must not assume `fork`, because the production default here is `forkserver`.
- No `deploy/deploy.sh` change: test files are rsynced and not part of the runtime image.

## Security considerations

- Planted corpora are written under `tmp_path` only; no repository file is written by a test, and no test mutates `tools/compat_exceptions.toml` (`AC-3` forbids a diff there).
- The failure-injection node must not disable real signal handling or spawn unbounded processes: a single worker raising under `--jobs 2` is the whole test.

## Rollback considerations

- Remove the added classes and restore the two subprocess copy lists in the same revert as the code changes (procedures `20261213-222718_01` to `20261213-222718_03`); reverting only the tests while keeping the code leaves the equivalence claim unproven, which the Plan's `AC-2` treats as incomplete rather than acceptable.

## Validation plan

- `uv run pytest tests/tools/test_check_compat_shims.py -q -k prefilter` — the derivation and no-anchor nodes pass, exit 0.
- `uv run pytest tests/tools/test_check_compat_shims.py -q -k ast_guard` — every AST rule reports its planted positive and the none-of-the-literals file yields nothing, exit 0.
- `uv run pytest tests/tools/test_check_compat_shims.py -q` — 113 or more nodes pass, exit 0 (`AC-2`).
- `uv run pytest tests/tools/test_check_compat_shims.py tests/tools/test_run_validation_gates.py tests/tools/test_no_compatibility_policy_gate.py tests/tools/test_check_tool_descriptions_sync.py -q` — all pass, exit 0 (`REQ-008`).
- `uv run pytest -q --deselect`-free full run at `Phase 7` (`rules/toolchain.md` section 6) plus the diff-scoped coverage gate (section 7) reporting the new lines covered.
- `uv run ruff format --check tests/tools/test_check_compat_shims.py`, `uv run ruff check tests/tools/test_check_compat_shims.py`, `uv run mypy --no-namespace-packages tests` — clean, exit 0.

## Completion criteria

- The equivalence node asserts identical ordered issue strings between the prefiltered checker and the unfiltered reference over a corpus containing at least one positive per compat pattern category and per AST rule, and the live corpus stays at 0 findings (`AC-2`).
- A pattern with no derivable literal is proven never skipped, and every accepted anchor is proven contained in its pattern's matches (`REQ-001`).
- Every AST rule still reports its planted positive, and the anchor-set parity node passes against this module's guard tables (`REQ-002`).
- `--jobs 1` and `--jobs 2` produce identical stderr and exit codes on the live and planted corpora, and a raising worker yields exit 1 with a printed failure (`AC-7`, `REQ-003`).
- The two existing subprocess tests still run end to end with the helper module copied.

## Out of Scope

- `tools/check_compat_shims.py`, `tools/_compat_pattern_prefilter.py`, `tools/_compat_leftover_phrases.py` (procedures `20261213-222718_01` to `20261213-222718_03`), `tools/TOOL_DESCRIPTIONS.md` (procedure `20261213-222718_04`), `docs/00_governance/governance_04_documentation-checks.md` (procedure `20261213-222718_06`), and `rules/tool-gates.md` (procedure `20261213-222718_07`).
- New nodes in `tests/tools/test_run_validation_gates.py`, `tests/tools/test_no_compatibility_policy_gate.py` and `tests/tools/test_check_tool_descriptions_sync.py` (Plan `Tests`: no new node for `REQ-004`, `REQ-008`).
- Any change to the hook, the CI workflow, the allowlist or the pattern table, which `REQ-004` and `AC-3` forbid.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the prefilter equivalence and derivation nodes | Pending | — | — | |
| 2 | Add the AST guard nodes and the anchor-set parity node | Pending | — | — | |
| 3 | Add the `--jobs` parity and forced-failure nodes | Pending | — | — | |
| 4 | Fix the two existing subprocess copy lists in the same commit as the checker change | Pending | — | — | |
| 5 | Run the validation sequence (`rules/toolchain.md` sections 1-2, 6-7) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (prefilter equivalence and no-anchor conservatism), `REQ-002` (AST guard positives and anchor parity), `REQ-003` (`--jobs` parity and failure visibility), `REQ-008` (existing suites stay green)
- **Source issue**: `issues/20261212-215343_compatshim001_check-compat-shims-costs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-162301_compatshim001_check-compat-shims-costs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-222718
- **Related target files**: `tests/tools/test_check_compat_shims.py`
