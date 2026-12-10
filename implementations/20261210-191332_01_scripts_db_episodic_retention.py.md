## Goal

- Make `uv run bandit -r scripts/ -c pyproject.toml -ll` exit 0 by recording a justified per-site `# nosec B608` at the four false-positive SQL statements (REQ-001), with no change to any SQL text, parameter tuple, or return value (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: four inline `# nosec B608 — {reason}` comments in `scripts/db/episodic_retention.py`; the before/after gate counts; the mutation check.
- Out of scope: the 44 low-severity findings, other files under `scripts/db/`, `.github/workflows/ci.yml`, the bandit threshold, a baseline file, a `[tool.bandit]` section, any file-wide suppression.

## Assumptions

- Per-site suppression is preferred over helper extraction: the interpolated fragments are already minimal (a constant-derived predicate and a generated `?` list), so an abstraction would not remove the interpolation bandit objects to (Plan Assumptions).
- Re-verified in this cycle (Step 3a): the baseline skipped-issue count is 44, not the 43 recorded at the frozen revision; after four comments are added it must read 48. The Plan's Background and AC-3 were corrected.
- Re-verified in this cycle: the precedent line numbers cited in the Plan's Background for `scripts/agent/memory/store.py` and `scripts/agent/memory/retriever.py` are stale; the current per-site `# nosec B608` comments are at `store.py:58,100,143` and `retriever.py:148,223`. The claim itself (the repository carries justified per-site suppressions) holds.
- UNK-01 (non-blocking): bandit 1.9.4 honors `# nosec` on the reported line of a multi-line statement; precedents place it on the first or last line of the string. Placement is confirmed empirically by re-running the gate, not assumed.

## Design decisions

- Suppression is the mechanism, not refactoring: the four statements already bind every value through the parameter tuple, so the only remaining defect is the scanner's false positive, and a comment records the judgment at the site.
- Each reason names the value source of the interpolated fragment, in the established form of the existing precedents (`rules/coding.md` bandit skip policy: justification required at the site).

## Alternatives considered

- Extract a helper that builds the SQL from a constant template: rejected, it adds an abstraction without removing the string interpolation, and the current fragment is already constant-derived.
- File-level or `[tool.bandit]` exclusion: rejected, it hides future findings inside the same module and violates the per-site justification rule.

## Implementation
### Target file
`scripts/db/episodic_retention.py`

### Procedure

1. Record the gate output before the change (4 Medium at `:120`, `:147`, `:151`, `:207`; 44 Low; 44 skipped).
2. Add `# nosec B608 — {reason}` at each of the four statements, on the reported line of the statement.
3. Re-run the gate; move a comment within its statement only if the gate does not honor it.
4. Run the module tests and the mutation check; revert the mutation.

### Method

- Comment-only change. Each comment is appended to the line bandit reports, so the diff is comment additions only.
- Reason text per site, naming the value source:
  - `:120` and `:147`: the interpolated fragment is the predicate returned by `_protection_predicate()`, which is `_PROTECTION_SQL` filled with generated `?` placeholders; every value (event types, states, threshold, periods, step) travels in the bound params tuple.
  - `:151` and `:207`: the interpolated fragment is a `?` placeholder list generated from the length of a collection (`policy.periods`, `candidates`); the values are bound parameters.

### Details

- Four sites and their interpolated fragments (confirmed against current source): `select_deletable_events` `:120` (predicate), `count_blocked_events` `:147` (predicate) and `:151` (placeholder list), `run_retention` `:207` (placeholder list).
- `_protection_predicate` at `:80-101` returns a formatted constant template plus a params tuple; it never interpolates an externally supplied string.
- No symbol, signature, import, or schema changes; no inventory, count, or generated block is affected.

## Compatibility considerations

- No public contract change; callers and the fail-closed empty-mapping semantics are unchanged. `tests/db/test_episodic_retention.py` (26 tests) pins parameter binding and protected-row semantics and is the regression gate.

## Security considerations

- The suppressions are per-site and justified, so a genuine B608 introduced later in the same module is still reported. The mutation check proves this; the reason text names the value source so a later reader can re-derive the judgment.

## Rollback considerations

- Revert the commit; the gate returns to red for the four sites, which is the pre-change state.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Before baseline | `uv run bandit -r scripts/ -c pyproject.toml -ll` | exit 1, 4 Medium at `:120,:147,:151,:207`, 44 skipped |
| Gate after change | `uv run bandit -r scripts/ -c pyproject.toml -ll` | exit 0, no Medium, skipped count 48 |
| Mutation check | insert one flagged interpolation in the module, run the gate, revert | the gate reports it, proving the suppression is per-site |
| Regression tests | `uv run pytest tests/db/test_episodic_retention.py -q` | all pass, no assertion changed |
| Diff review | `git diff scripts/db/episodic_retention.py` | comment additions only |
| Full gates | `uv run python tools/run_validation_gates.py --full` | all gates pass |
| CI | after commit and push, the `lint` job Security scan step | passes (REQ-004) |

## Completion criteria

- Each of the four statements carries `# nosec B608 — {reason}` naming its value source (AC-1).
- The diff is comment-only; SQL text, parameter tuples, and return values are byte-identical; no suppression exists outside the four sites (AC-2).
- The gate exits 0, skipped count 48, and the mutation check shows a new interpolation is still reported (AC-3).
- The CI `lint` job Security scan step passes on the landed commit (AC-4).

## Out of Scope

- `tests/db/test_episodic_retention.py` is read as evidence, not modified; no new test module (no public unit is created).
- `.github/workflows/ci.yml`, `rules/coding.md`, `rules/toolchain.md` are reference files only; `rules/toolchain.md` is not modified here.
- Deploy hand-off is only made if the user decides to deploy; the module is rsynced.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the four `# nosec B608 — {reason}` comments at `:120,:147,:151,:207` | Pending | — | — | |
| 2 | Run the before/after gate counts, the mutation check, and `tests/db/test_episodic_retention.py` | Pending | — | — | no tests are added or changed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation | Pending | — | — | N/A: no `docs/*.md` change; the decision is recorded in the commit body |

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
- **Requirement ID**: `REQ-001` (per-site justified suppression at the four sites), `REQ-002` (no behavior change), `REQ-003` (gate exits 0, proven per-site), `REQ-004` (CI Security scan step passes)
- **Source issue**: issues/20261210-065955_ci001_bandit-sql-gate-failure.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-091835_ci001_bandit-sql-gate-failure.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-191332
- **Related target files**: `scripts/db/episodic_retention.py`
