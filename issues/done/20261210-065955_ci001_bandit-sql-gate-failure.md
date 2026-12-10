# Make the CI security scan gate green again on the episodic retention queries

## Priority
High

## Summary
`uv run bandit -r scripts/ -c pyproject.toml -ll` reports four medium CWE-89 findings in
`scripts/db/episodic_retention.py`, so the CI `lint` job's Security scan step exits 1 and every
push to master fails a documented gate. Give those four statements a form the scanner accepts, or
a per-site justified suppression, so the gate runs green again.

## Background
- Confirmed by command: `uv run bandit -r scripts/ -c pyproject.toml -ll` exits 1 at `HEAD` with
  exactly four medium findings, all `B608 hardcoded_sql_expressions`, at
  `scripts/db/episodic_retention.py:120`, `:147`, `:151`, `:207` (Explicit in code).
- Confirmed pre-existing: the same four findings appear in the same file content as it stood at
  `70d4833ce`, before the `ragrem010` and `auditsql006` cycles, so no recent phase caused them
  (Operationally observed).
- The module was added by `48100113f` (`amem005`) and last touched by `c1c91979`; the gate has
  been red since then (Explicit in code, git history).
- CI evidence: the `CI` workflow `lint` job fails at the Security scan step with these four
  findings (`gh run view 48401696762 --log-failed`).
- The gate is documented: `rules/toolchain.md` section 5 states the CI gate is bandit at medium
  severity and above, and `-ll` is bandit's medium-and-above threshold; the 44 low-severity
  findings the same scan reports do not affect the exit code (Explicit in code, `bandit --help`).
- Repository precedent for a justified suppression exists: `scripts/eventbus/delivery_repo.py` and
  `scripts/eventbus/schema.py` carry inline `# nosec B608` comments naming the value source.

## Problem
Each of the four flagged statements interpolates only safe text into its SQL: a predicate fragment
returned by `_protection_predicate()` together with its bound parameters, or a generated list of `?`
placeholders. No externally supplied string reaches the SQL text, so the scanner's report is a false
positive. The consequence is still real: a severity-based gate stays red on every push, reviewers
learn to ignore it, and a genuine medium finding introduced later is indistinguishable from this
standing noise.

## Reason for Change
Every push to master fails the `lint` job's Security scan step, including the `ragrem010` and
`auditsql006` pushes of 2026-12-09. A permanently red gate removes the protection it is supposed to
provide, and the repository's own rule (`rules/coding.md`) already forbids unjustified bandit
skips, so the standing red state is not an accepted limit recorded anywhere.

## Implementation Intent
Decide once, at the responsibility level, which of two paths the module follows, and apply it to all
four sites:

- Restructure the SQL assembly so the scanner no longer treats it as string-built SQL, for example by
  having one helper own placeholder and predicate construction and keep the call sites free of SQL
  text interpolation. The queries, their parameter binding, and the fail-closed semantics must not
  change.
- Or keep the statements and record a per-site justification in the established inline
  `# nosec B608 - reason` form, naming the value source exactly as the `eventbus` precedent does.

Prefer the first path where it needs no new abstraction; prefer the second where the interpolation is
already minimal. Whichever path is chosen, no module-level or file-wide suppression is introduced, and
the existing retention tests continue to pin parameter binding and the protected-row semantics.

## Target Files or Areas
- `scripts/db/episodic_retention.py`
- `tests/db/test_episodic_retention.py`
- `.github/workflows/ci.yml` (observation only: the Security scan step must pass)

## Required Changes
- Re-examine each of the four sites and record which interpolated fragment the scanner objects to.
- Apply the chosen path to all four sites, keeping the SQL text and the bound parameters identical.
- Re-run the gate command and confirm zero findings at medium and above for the module.
- Confirm the suppression count (`Total potential issues skipped due to specifically being disabled`)
  grows only when a `# nosec` was actually chosen, and never by a module-wide skip.
- Confirm the CI `lint` job's Security scan step passes on the landed commit.

## Constraints
- `rules/coding.md`: no bandit skip without a justification stated at the site.
- No change to the gate command, the bandit version, the severity threshold, or any project-wide
  bandit exclusion or baseline file.
- No behavior change: the retention queries, their parameter binding, and the fail-closed
  empty-mapping semantics are preserved (ADR-008 governed area; `scripts/db/` import-layer contract
  unchanged).
- `tools/check_module_size.py` limits for the module stay satisfied.

## Acceptance Criteria
- `uv run bandit -r scripts/ -c pyproject.toml -ll` exits 0 and names no medium finding in
  `scripts/db/episodic_retention.py`.
- `uv run pytest tests/db/test_episodic_retention.py -q` passes with no test assertion changed.
- A deliberately introduced unsafe-looking SQL interpolation in the same module is still reported by
  the gate command (proves the suppression, if any, is per-site).
- The CI `lint` job's Security scan step passes, and the module's SQL statements are byte-identical
  to their pre-change text or the change is visible as an extracted helper.

## Testing Expectations
- Gate command run before and after, with the finding counts recorded.
- Targeted `tests/db/test_episodic_retention.py` run, then the full suite through
  `uv run python tools/run_validation_gates.py --full`.
- Mutation check: insert a flagged interpolation, confirm the gate reports it, revert.
- No new test module is required unless the helper extraction creates a new public unit.

## Documentation Impact
No `docs/*.md` change is required. If the chosen path is a justified suppression, state the reason in
the commit body so the standing decision is recoverable from history; `rules/toolchain.md` and
`rules/coding.md` already describe the gate and the skip policy and are not to be rewritten.

## Out of Scope
- The 44 low-severity bandit findings the informational scan reports.
- Other files under `scripts/db/`, and any change to `.github/workflows/ci.yml` steps other than
  observing that Security scan passes.
- Changing the gate's severity threshold or adding a bandit baseline file.
- Retention semantics, policy configuration keys, or the `EpisodicRetentionPolicy` data model.

## Dependencies
- N/A: none. `issues/done/20261207-160239_memc001_vector-optional-sqlite-invariants.md` touched the
  same module for vector-storage invariants and is already archived; re-verify the four line numbers
  against current source if that area moves again.

## Unresolved Questions
- Which path the module should follow: helper extraction or per-site justified suppression. The
  recommendation is per-site justified suppression for the three placeholder-list sites and helper
  extraction only if the predicate-fragment sites can be restructured without a new abstraction.
- Whether the module's own size headroom allows an extracted helper under
  `tools/check_module_size.py` (needs confirmation by measurement).

## AI Implementation Instruction
Keep the diff to `scripts/db/episodic_retention.py` and, if needed, its test module. Do not change any
SQL string content, parameter tuple, or return value. Do not add `-s`/`--skip` flags, a bandit baseline,
a `[tool.bandit]` exclusion, or a file-level suppression comment. Justify each `# nosec` inline at the
site, naming the value source, matching `scripts/eventbus/delivery_repo.py`. Run the gate command
before and after and report both finding counts. Stop and report if a fix requires changing retention
behavior.

## Traceability
- **Workflow phase**: issue-creator (found while running the validation gates of the ragrem010 cycle)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-065955
- **Related target files**: `scripts/db/episodic_retention.py`, `tests/db/test_episodic_retention.py`, `.github/workflows/ci.yml`
