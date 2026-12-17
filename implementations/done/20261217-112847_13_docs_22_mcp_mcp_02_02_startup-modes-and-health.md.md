## Goal

Add one prose sentence to `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` naming
`shared.security.startup_flow.enforce_posture_gate` as the single gate implementation the ten
wrappers call, and execute the REQ-007 reporting runs (reference-table regeneration check, scratch-copy
drift proof) with their outcomes recorded (mcpsrvrev001 REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope (this document): one sentence in the startup-gate prose; the `generate_reference_table.py`
  run and `--check` outcome report; the scratch-copy drift proof run and its result report.
- Out of the file edit: the `registry/manifests/component_mandatoriness.yaml` manifest stays
  unchanged (Plan `## Docs`: Issue expectation, verified quotes).

## Assumptions

- Anchor: the "**RAG pipeline server readiness**" paragraph (HEAD `:71`) is where the docs describe
  the gate running; the Plan row anchor `:71,122` also covers the posture block at `:114-126`, which
  stays unchanged (the sentence names gate ownership, so it belongs in the readiness paragraph).
- `enforce_posture_gate` (new) and the ten delegating wrappers are delivered by documents seq 01 and
  seq 03-12; this sentence describes the post-edit state and lands after those documents (row order).
- Generated tables: no manifest in `registry/manifests/` covers `scripts/shared/`, so the expected
  outcome of `generate_reference_table.py --manifests` + `--check` is "every generated doc unchanged"
  (Plan `## Docs`); the run is still executed and reported (REQ-007).

## Design decisions

- Sentence placement: appended to the end of the `:71` readiness paragraph (the paragraph that
  already states the gate runs on every launch path), keeping the edit a single prose addition
  (Plan `## Docs`).
- The drift proof is executed on a scratch copy of the repo working tree (Issue Testing Expectations
  bullet 3): temporarily change the helper's rendered line in the working tree, run
  `uv run pytest tests/mcp_servers -k posture -q`, confirm the failure reactions span all ten modules,
  then revert the helper to the committed state. Nothing scratch is committed.

## Alternatives considered

- Naming the helper in the posture block (`:114-126`) instead — rejected: that block describes the
  health payload's `security` section and per-server log discipline (`:122`), not gate ownership; the
  readiness paragraph is the sentence the Plan anchors for the gate.
- Regenerating manifests to add a `scripts/shared/` row — rejected: out of scope (Plan `## Docs`; the
  Issue's `agent_14` conditional does not apply because no manifest covers shared modules).

## Implementation
### Target file
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md`
### Procedure
1. Append one sentence to the end of the "**RAG pipeline server readiness**" paragraph (`:71`):
   "The gate body lives once in `shared.security.startup_flow.enforce_posture_gate`; each server's
   `_enforce_posture_gate()` wrapper supplies its posture, logger, and label, so a gate policy change
   lands in one place."
2. Run `uv run python tools/generate_reference_table.py --manifests` then
   `uv run python tools/generate_reference_table.py --check`; record the outcome in the completion
   report (expected: no generated doc changes).
3. Run the scratch-copy drift proof (see Design decisions) and record its result in the completion
   report.
### Method
Single-sentence append located by the token `**RAG pipeline server readiness**:`; no other doc line
changes. English prose, half-width symbols, existing doc voice (declarative, no marketing).
### Details

- The sentence names the dotted helper path exactly as the code defines it (REQ-007 wording:
  `shared.security.startup_flow.enforce_posture_gate`).
- `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` remains the cited
  authority at `:126` and is not edited (Plan cross-plan note: prose-level reference only).

## Compatibility considerations

- Docs-only edit; no code, manifest, or generated-table change expected (the `--check` run proves it).
- The sentence must survive `tools/check_docs_content_policy.py` (no secrets, no paths that name
  configuration values) — it names only the helper's module path.

## Security considerations

- N/A: prose only; the sentence adds no operational instructions and names no secret, path, or host.

## Rollback considerations

- Revert the sentence; independent of the code documents, so a code rollback can keep or drop it
  without contradiction (the sentence only holds after seq 01/03-12 land, so roll those back together).

## Validation plan

- `uv run python tools/run_validation_gates.py` (selects the docs gates for the edited file:
  `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`,
  `check_docs_consistency.py` per `rules/tool-gates.md`) — green (AC-8).
- `uv run python tools/generate_reference_table.py --manifests` + `--check` — outcome reported
  (expected: unchanged).
- Scratch-copy drift proof: helper-line change -> `uv run pytest tests/mcp_servers -k posture -q`
  fails with reactions spanning all ten modules -> revert -> suite green again; result reported.
- `uv run pytest tests/mcp_servers -k posture -q` and `uv run pytest tests/mcp_servers -q` at the
  Plan baselines; `uv run pytest tests/integration/test_production_security_regression.py` (AC-8).

## Completion criteria

- The doc names `shared.security.startup_flow.enforce_posture_gate` exactly once (REQ-007).
- The two reporting runs executed and their outcomes recorded in the completion report (REQ-007).
- All four docs checkers green and the working tree contains no scratch residue
  (`git diff --stat` after the drift proof shows only the committed changes).

## Out of Scope

- Any other doc file, `registry/manifests/`, and generated tables (read-only; the regeneration check
  only confirms they are unchanged).
- `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` — reference only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-120600 | 20261217-120730 | one sentence appended to the readiness paragraph |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: this row changes no test file |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-121000 | 20261217-122020 | batch gates as per the other rows; generate_reference_table --manifests then --check: No drift found; drift proof: helper-line mutation failed 24 posture tests across all ten modules, file restored byte-identical (sha256 verified) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261217-120600 | 20261217-120730 | This row is the docs change |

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
- **Requirement ID**: REQ-007
- **Source issue**: `issues/20261214-174001_mcpsrvrev001_consolidate-posture-gate-bodies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-065940_mcpsrvrev001_consolidate-posture-gate-bodies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-112847
- **Related target files**: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`
