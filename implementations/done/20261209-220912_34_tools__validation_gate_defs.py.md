## Goal

Add the `ROUTING_GATES` mapping entry for `tools/check_contract_drift.py` in `tools/_validation_gate_defs.py`, so
the gate row added to `rules/tool-gates.md` (row 26) resolves to a runnable gate (REQ-008, AC-008).

## Scope
**Release unit**: N/A: not part of a release unit

- `tools/_validation_gate_defs.py`: one `Gate(...)` entry inside the `ROUTING_GATES` tuple (`:84`).
- No change to the `Gate` dataclass (`:21-60`), the source and mode constants (`:63-71`), the argv helpers, or the
  toolchain gate table in `tools/_validation_gate_toolchain.py`.

## Assumptions
- Row 26 lands in the same commit: `tools/_validation_gate_drift.py` derives a checker id from each
  `rules/tool-gates.md` Run cell (`_checker_id_from_cell()` at `:45-48`) and emits
  `rules/tool-gates.md checker has no mapping entry` (`:189`) when a table checker has no gate entry, which is the
  failure `tools/run_validation_gates.py drift` reports.
- The reverse order is safe: the drift check runs table to mapping, so a gate entry with no table row is not
  reported. Landing this row first is therefore harmless, while landing row 26 first breaks `drift`.
- The id equality rule is `Gate.checker_id` (`:59-60`, `_checker_id_from_command(self.command[0])`) equals the id the
  drift check derives from the Run cell, so the command tuple must be exactly
  `("uv", "run", "python", "tools/check_contract_drift.py")`, matching row 26's Run cell once backticks are stripped.
- Pattern semantics are set by `tools/run_validation_gates.py:_glob_to_regex()` (`:145-167`) and `_matches()`
  (`:170-173`): `*` becomes `[^/]*`, and `**` becomes `.*` followed by a literal `/`, so `scripts/rag/**/*.py`
  requires at least one intermediate directory and does not match `scripts/rag/models_data.py`. That is why
  `check_module_size` (`:118-124`) carries the pattern pair `("scripts/*.py", "scripts/**/*.py")`, and this entry
  follows the same pair form.
- Gate selection is `select_gates()` (`tools/run_validation_gates.py:209-225`): a routing gate with no patterns is
  never auto-selected, so the entry needs patterns to be reachable in fast mode.
- The file is 21797 B against `tools/check_module_size.py`'s `DEFAULT_LIMIT` of 32768 (`:43`) with no baseline entry
  in `tools/check_module_size_tools_baseline.txt`, so it has roughly 11 KB of headroom and the added entry needs no
  baseline change.
- `tests/tools/test_run_validation_gates.py` asserts the drift invariant against the real
  `rules/tool-gates.md` (`test_drift_all_routing_checkers_mapped()` at `:362-367`) and does not hard-code a gate
  count, so adding an entry does not require a test change.

## Design decisions
- `mode=MODE_FAST`: the entry belongs to the routing table (fast mode selects routing gates by pattern; full mode
  adds the toolchain sequence), matching every other `rules/tool-gates.md`-derived entry.
- Patterns name the mapping's real input families rather than the whole tree:
  `("config/*.toml", "scripts/rag/*.py", "scripts/rag/**/*.py", "scripts/mcp_servers/rag_pipeline/*.py",
  "scripts/mcp_servers/rag_pipeline/**/*.py")`. The three comparisons read `config/tool_catalog.toml`, the three
  contract config files, the `TOOL_LIST` files under `scripts/mcp_servers/rag_pipeline/`, the DTOs in
  `scripts/rag/models_data.py` and `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, and the artifact
  readers and writers under `scripts/rag/ingestion/`.
- Keep `env=()` and `exclusive=False` (the dataclass defaults): the checker is read-only, cheap, and needs no extra
  environment, so it can run in parallel with the other fast-mode gates.
- No placeholder token in the command: `_PLACEHOLDER_TOKEN_RE` (`:76`) is what marks a gate as needing a runtime
  argument (the `check_docs_structure` entry's `[glob`, `...]` pair at `:98-108`), and this checker takes none.

## Alternatives considered
- `patterns=("scripts/*.py", "scripts/**/*.py", "config/*.toml")` — rejected as too broad: the checker would run on
  every `scripts/` edit even when no contract family is involved, while the narrower set still covers every path the
  row 22 mapping names.
- No patterns (a manual/content gate) — rejected: `select_gates()` never auto-selects a patternless routing gate, so
  the checker would only run when invoked by hand, contradicting the gate row row 26 documents.
- Register the checker as a toolchain gate in `tools/_validation_gate_toolchain.py` — rejected: the source of truth
  for this checker is the `rules/tool-gates.md` "When to run which tool" table (row 26), and
  `tools/_validation_gate_drift.py` maps only that table and the pre-commit hooks.

## Implementation
### Target file
`tools/_validation_gate_defs.py`
### Procedure
- Add one entry to `ROUTING_GATES` (`:84`), next to the other consistency-checker entries:

  ```python
      Gate(
          name="check_contract_drift",
          command=(("uv", "run", "python", "tools/check_contract_drift.py"),),
          source=SOURCE_ROUTING,
          mode=MODE_FAST,
          patterns=(
              "config/*.toml",
              "scripts/rag/*.py",
              "scripts/rag/**/*.py",
              "scripts/mcp_servers/rag_pipeline/*.py",
              "scripts/mcp_servers/rag_pipeline/**/*.py",
          ),
      ),
  ```
- Do not add a `CHANGED_FILES_SENTINEL` token to the command: `_expand_changed_files()` (`:184-199`) only expands
  gates that carry it, and this checker scans the repository itself.
- After row 22 lands, cross-check that every path its mapping constants name is matched by at least one of these
  patterns; the drift check verifies the Run cell pairing but nothing verifies pattern coverage, so a mapping path
  outside the patterns silently skips the gate in fast mode.
### Method
One tuple entry; no new constant, helper, or import (`Gate`, `SOURCE_ROUTING`, and `MODE_FAST` are already in
scope in this module).
### Details
- Match the file's existing entry formatting: the trailing-comma, one-argument-per-line shape the multi-argument
  entries use (for example `check_docs_structure` at `:96-108`).
- The gate `name` must be the checker basename without `.py`, matching every other entry, because it is the label
  printed in the summary rows.

## Compatibility considerations
- `tools/` is inside the CI mypy scope (`.github/workflows/ci.yml:26`); the entry uses only existing types.
- `tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` (CI
  `Module size check (tools)` at `:48`) must stay clean: the added entry is roughly 0.5 KB against ~11 KB of
  headroom.
- `tools/check_skill_size.py` does not cover `.py` files, and `tools/run_validation_gates.py drift`
  (`tools/_validation_gate_drift.py`) is the gate this row satisfies together with row 26.
- Fast-mode runtime grows by one gate for changes under `config/` or the two named `scripts/` subtrees; the checker
  is static and single-process, so the added cost is one command.

## Security considerations
- The gate runs a repository-owned read-only script with no environment additions (`env=()`), no subprocess, and no
  network access (row 23's design).
- Keeping the command a fixed argv tuple (no shell string) is what keeps the gate free of injection surface.

## Rollback considerations
Remove this entry in the same commit as row 26's gate row and row 23's checker. Removing only the entry fails
`tools/run_validation_gates.py drift`; removing only the row leaves an orphan gate that no table documents.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Drift parity | `uv run python tools/run_validation_gates.py drift` | no `rules/tool-gates.md checker has no mapping entry` finding |
| Gate unit tests | `uv run pytest tests/tools/test_run_validation_gates.py` | all pass |
| Selection | `uv run python tools/run_validation_gates.py --verbose` with a scratch edit to `config/tool_catalog.toml` among the changed files (`git add -N <path>`) | the new `tools/check_contract_drift.py` row appears and runs |
| Negative selection | `uv run python tools/run_validation_gates.py --verbose` with only a `docs/*.md` file changed | the new `tools/check_contract_drift.py` row does not appear |
| Tool module size | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | no new violation |
| Lint and types | `uv run ruff check tools/_validation_gate_defs.py`; `uv run ruff format --check tools/_validation_gate_defs.py`; `uv run mypy --no-namespace-packages tools/_validation_gate_defs.py` | clean |

## Completion criteria
- `ROUTING_GATES` contains an entry named `"check_contract_drift"` whose command equals row 26's Run cell, and
  `tools/run_validation_gates.py drift` reports nothing (AC-008).
- The gate is auto-selected for a changed `config/*.toml` or a changed file in `scripts/rag/` or
  `scripts/mcp_servers/rag_pipeline/`, and not selected for an unrelated change.
- Every path named by row 22's mapping constants matches at least one pattern.

## Out of Scope
- `rules/tool-gates.md` (row 26) — the table row the entry mirrors.
- `tools/check_contract_drift.py` (row 23) and `tools/_contract_manifests.py` (row 22).
- `tools/_validation_gate_toolchain.py` and `tools/_validation_gate_drift.py` — read-only references for the parity
  rule.
- `.pre-commit-config.yaml` — no hook is added, so no `COMMIT_ONLY_HOOKS` entry is needed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the Gate entry to ROUTING_GATES | Completed | 20261210-015418 | 20261210-015418 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; all six registration edits green (sync, inventory, gate drift 54 mapped, docs gates); Invocation forms row placed in the Domain Documentation Consistency Checkers table per the procedure citation; ROUTING_GATES patterns widened to scripts/mcp_servers/** because the Phase 4 mapping covers all ten catalog servers; tool-gates trimmed by comparable size to stay under the 20480 B ceiling |
| 2 | Cross-check the patterns against row 22's mapping paths | Completed | 20261210-015418 | 20261210-015418 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; all six registration edits green (sync, inventory, gate drift 54 mapped, docs gates); Invocation forms row placed in the Domain Documentation Consistency Checkers table per the procedure citation; ROUTING_GATES patterns widened to scripts/mcp_servers/** because the Phase 4 mapping covers all ten catalog servers; tool-gates trimmed by comparable size to stay under the 20480 B ceiling |
| 3 | Run the drift, selection, size, lint, and type checks | Completed | 20261210-015418 | 20261210-015418 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; all six registration edits green (sync, inventory, gate drift 54 mapped, docs gates); Invocation forms row placed in the Domain Documentation Consistency Checkers table per the procedure citation; ROUTING_GATES patterns widened to scripts/mcp_servers/** because the Phase 4 mapping covers all ten catalog servers; tool-gates trimmed by comparable size to stay under the 20480 B ceiling |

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
- **Requirement ID**: REQ-008 / AC-008 (registering the checker in `rules/tool-gates.md` requires a gate mapping
  entry)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `tools/_validation_gate_defs.py`
