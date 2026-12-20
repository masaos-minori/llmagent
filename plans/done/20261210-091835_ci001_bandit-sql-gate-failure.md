## Goal
- Make `uv run bandit -r scripts/ -c pyproject.toml -ll` exit 0 again by recording a justified per-site `# nosec B608` on the four false-positive SQL statements in `scripts/db/episodic_retention.py`, without changing any SQL text, parameter tuple, or return value.

## Priority
High

## Scope
- **In-Scope**: the four B608 sites in `scripts/db/episodic_retention.py` (`select_deletable_events`, `count_blocked_events` x2, `run_retention`); before/after gate counts; mutation check; confirmation that the CI `lint` job Security scan step passes after the push.
- **Out-of-Scope**: the 44 low-severity findings; other files under `scripts/db/`; any change to `.github/workflows/ci.yml`, the bandit threshold, a baseline file, a `[tool.bandit]` section, or a file-wide suppression; retention semantics, policy keys, and the `EpisodicRetentionPolicy` model.
- **Dependencies**: N/A: none. Independent of the sibling CI issues ci002 and ci003; the three can land in any order.

## Background
- `uv run bandit -r scripts/ -c pyproject.toml -ll` exits 1 at HEAD with exactly four medium `B608` findings at `scripts/db/episodic_retention.py:120`, `:147`, `:151`, `:207` (re-run in this cycle, line numbers confirmed; 4 Medium, 44 Low, 44 already-skipped).
- The same f-string SQL assembly exists in the module since `48100113f` (amem005); the gate has been red since then. `rules/toolchain.md` section 5 defines the CI gate as medium and above, and `.github/workflows/ci.yml:28-29` runs that command.
- `rules/coding.md` forbids a bandit skip without a justification at the site. The repository already carries per-site `# nosec B608 — reason` comments (for example `scripts/agent/memory/store.py:58,100,143`, `scripts/agent/memory/retriever.py:148,223`, `scripts/mcp_servers/mdq/mdq_service.py:517`, `scripts/eventbus/delivery_repo.py:69`). Re-verified in this cycle against the current source: the two `scripts/agent/memory/` line numbers cited at the frozen revision are stale, the claim itself holds.

## Problem
- Each flagged statement interpolates only literal SQL text into the query: `_protection_predicate()` returns the `_PROTECTION_SQL` constant template filled with generated `?` placeholder lists and `WHEN ? THEN ?` pairs, and every value (event types, periods, thresholds, ids) travels in the bound parameter tuple. No externally supplied string reaches the SQL text, so the four reports are false positives.
- The standing red gate hides any genuine medium finding introduced later.

## Reason for Change
- Every push to master fails the `lint` job's Security scan step. A permanently red gate removes the protection it provides, and no document records it as an accepted limit.

## Implementation Intent
- Choose the justified per-site suppression for all four sites. The interpolated fragments are already minimal (a constant-derived predicate and a `?` list), so a helper extraction would add an abstraction without removing the interpolation the scanner objects to.
- Each `# nosec B608 — {reason}` names the value source, in the established form of the existing precedents. No module-level or file-level suppression is added.

## Requirements
- `REQ-001`: Add a justified `# nosec B608 — {reason}` at each of the four flagged statements in `scripts/db/episodic_retention.py`, naming the value source of the interpolated fragment (predicate from `_protection_predicate()`, or generated `?` list).
- `REQ-002`: No behavior change: SQL text, parameter tuples, return values, and fail-closed empty-mapping semantics stay byte-identical; no module-level or file-wide suppression, skip flag, baseline file, or `[tool.bandit]` exclusion is introduced.
- `REQ-003`: `uv run bandit -r scripts/ -c pyproject.toml -ll` exits 0 with no medium finding in the module, the suppression is proven per-site by a mutation check, and the skipped-issue count grows by exactly the number of `# nosec` comments added.
- `REQ-004`: After the change is committed and pushed, the CI `lint` job's Security scan step passes.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/episodic_retention.py` | Add four inline `# nosec B608 — {reason}` comments; no other edit | Bandit reports B608 at lines 120, 147, 151, 207; the SQL is built only from literal text and `?` placeholders (checked in Step 3) | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `uv run bandit -r scripts/ -c pyproject.toml -ll` lists the four locations; `_protection_predicate` at `:79-101` binds every value through the params tuple (checked in Step 3) | `tests/db/test_episodic_retention.py` | Verified |

Rules: one row per file; paths in backticks; row order is implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/db/test_episodic_retention.py` | Existing 26 tests pin parameter binding and protected-row semantics; run unchanged as the regression gate | REQ-002 |
| `.github/workflows/ci.yml` | Security scan step (`:28-29`) is the CI gate to observe; not modified | REQ-004 |
| `rules/coding.md` | Bandit skip policy: justification required at the site | REQ-001 |
| `rules/toolchain.md` | Section 5 defines the gate command and threshold | REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001): each of the four statements carries `# nosec B608 — {reason}` naming its value source.
- AC-2 (REQ-002): `git diff` of the module shows comment additions only; SQL strings, parameter tuples, and return values are unchanged; no suppression outside the four sites.
- AC-3 (REQ-003): `uv run bandit -r scripts/ -c pyproject.toml -ll` exits 0; the skipped-issue count rises from 44 to 48; a deliberately introduced unsafe-looking interpolation in the same module is still reported, then reverted.
- AC-4 (REQ-004): the CI `lint` job Security scan step passes on the landed commit.

## Tests
- REQ-002: `uv run pytest tests/db/test_episodic_retention.py -q` passes with no assertion changed.
- REQ-003: gate command run before and after with finding counts recorded; mutation check (insert one flagged interpolation, confirm it is reported, revert).
- No new test module: no public unit is created.

## Documentation Impact
N/A: no `docs/*.md` change; the standing decision is recorded in the commit body per the Issue, and `rules/toolchain.md` and `rules/coding.md` already describe the gate and the skip policy.

## Assumptions
- The per-site suppression is preferred over helper extraction because the interpolated fragments are already minimal. This is a judgment call; the Issue allowed either path.
- The module (9307 B) is far below the 32768 B limit of `tools/check_module_size.py` and is not in its baseline, so size headroom is not a constraint.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which physical line of a multi-line f-string statement bandit 1.9.4 honors for `# nosec` (first line of the statement or the line of the reported location) | Not tested for the four statements | Place the comment, re-run the gate, and move it within the statement until the count drops; precedents place it on the first or last line of the string | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/episodic_retention.py` | Modify | Low (comment-only; callers unchanged) | N/A | N/A | not applicable (rsynced) |

## Design
- Findings per site, recorded from the bandit output and the source (checked in Step 2 and Step 3): `:120` and `:147` interpolate `sql`, the predicate returned by `_protection_predicate()`; `:151` and `:207` interpolate a generated `?` list. The Issue's recommendation text says "three placeholder-list sites", which is stale: two sites are placeholder lists and two are predicate-fragment sites. The decision is unchanged because all four interpolate only literal SQL text.
- The reason text of each `nosec` names the source: the predicate is `_PROTECTION_SQL` filled with generated placeholders, and values are bound; or the `?` list is generated from the length of a collection, and values are bound.
- Consumer scan and fallout check: no symbol, signature, or schema changes; no inventory, count, or generated block is affected (not affected: comment-only change).

## Implementation steps
1. **Phase 1: Suppress the four false positives**
   - [ ] Record the gate output before the change (finding counts; skipped count 44) (REQ-003; `scripts/db/episodic_retention.py`)
   - [ ] Add `# nosec B608 — {reason}` at the four statements and place each comment so the gate honors it (REQ-001, REQ-002; `scripts/db/episodic_retention.py`)
   - [ ] Run the gate, the module's tests, and the mutation check; revert the mutation (REQ-002, REQ-003; `scripts/db/episodic_retention.py`)
2. **Phase 2: Deployment & Verification**
   - [ ] Commit with a body stating the justification, push (separate approval), then hand off to `skills/deploy/SKILL.md` only if the user decides to deploy; confirm the CI Security scan step passes (REQ-004; `scripts/db/episodic_retention.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/db/episodic_retention.py` | Static scan | `uv run bandit -r scripts/ -c pyproject.toml -ll` | exit 0, no medium finding, skipped count 48 |
| `scripts/db/episodic_retention.py` | Unit | `uv run pytest tests/db/test_episodic_retention.py -q` | all pass, no assertion changed |
| `scripts/db/episodic_retention.py` | Mutation | insert one flagged interpolation, run the gate, revert | the gate reports it |
| `scripts/db/episodic_retention.py` | Full | `uv run python tools/run_validation_gates.py --full` | all gates pass |

## Risks
- **Risk**: a comment placed on the wrong line of a multi-line statement is ignored by bandit → **Mitigation**: re-run the gate after each placement (UNK-01).
- **Risk**: a `nosec` comment hides a future genuine finding inside the same statement → **Mitigation**: the comment sits on the single statement, names the value source, and the mutation check proves the suppression is per-site.
- **Risk**: an edit alters the SQL text → **Mitigation**: the diff is reviewed as comment-only and the module tests stay unchanged and green.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Suppress the four false positives in `scripts/db/episodic_retention.py` | Completed | — | 20261210-211558 |  |
| 2 | Deployment and verification (commit, push, CI check, deploy hand-off) | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-191332_01_scripts_db_episodic_retention.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261210-065955_ci001_bandit-sql-gate-failure.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-091835
- **Evidence revision**: 911065c79fdafe136e183dbd51b0d073e831f119
- **Related target files**: `scripts/db/episodic_retention.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent; bandit output at `:120,:147,:151,:207` | `scripts/db/episodic_retention.py` | 1 | AC-1 | bandit gate | Confirmed by repository evidence |
| REQ-002 | Issue Constraints | `scripts/db/episodic_retention.py` | 1 | AC-2 | `tests/db/test_episodic_retention.py` | Explicit in issue |
| REQ-003 | Issue Acceptance Criteria | `scripts/db/episodic_retention.py` | 1 | AC-3 | gate and mutation check | Explicit in issue |
| REQ-004 | Issue Required Changes (CI confirmation) | `scripts/db/episodic_retention.py` | 2 | AC-4 | CI `lint` job | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-191332 -->
