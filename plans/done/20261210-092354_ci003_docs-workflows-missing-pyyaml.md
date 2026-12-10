## Goal
- Make the docs checker workflows stop failing with `ModuleNotFoundError: No module named 'yaml'` by installing the third-party packages their checker chains import (`PyYAML`, plus `orjson` for the governance chain) before the first checker step of each workflow, and state that rule in `docs/00_governance/governance_04_documentation-checks.md`.

## Priority
High

## Scope
- **In-Scope**: reorder `.github/workflows/governance-docs-consistency.yml` so its install step precedes every checker step; add one install step after `Set up Python` in the eight single-checker docs workflows (agent, db, deployment, eventbus, mcp, overview, rag, shared consistency) and in `rag-docs-quality.yml`; one documentation statement in `docs/00_governance/governance_04_documentation-checks.md`; confirmation by the isolated pre-flight and by the CI runs of the confirming push.
- **Out-of-Scope**: converting the workflows to `uv run` or `astral-sh/setup-uv`; `Deploy Scripts Lint`; the `CI` workflow's coverage and test taxonomy steps; the bandit failure and the `--check --type rag` crash (sibling CI issues); `backward-compat-check.yml` (same latent defect, not in the Issue, reported separately); the two content failures of the governance workflow listed in the Risks; re-running historical failed runs; any checker code change.
- **Dependencies**: N/A: none. Independent of the sibling CI issues ci001 and ci002.

## Background
- Verified this cycle: every one of the ten docs workflow files above runs bare `python tools/...` after `actions/setup-python@v5` (Python 3.13) with no dependency install, except `governance-docs-consistency.yml`, whose `Install Python dependencies` step (`pip install pyyaml`) comes after six checker steps and whose `orjson` install sits inline in the third step.
- `import yaml` entered `tools/_docs_markdown.py` at `ea0c947b8` (2026-12-01). `gh run list` shows the latest runs of `MCP Docs Consistency`, `RAG Docs Consistency`, and `Governance Docs Consistency` are all `failure` through 2026-12-09, and `RAG Docs Quality` last succeeded on 2026-11-24.
- Import audit by AST over each checker chain (this cycle): third-party imports are `yaml` for all chains, plus `orjson` only for `tools/check_known_deviation_sync.py`; `tomli` in `tools/check_canonical_source_conflicts.py` is a fallback behind `tomllib`; `agent.commands.*` imported by `tools/check_docs_consistency.py` is first-party and stdlib-only.
- Isolated pre-flight (`uv run --isolated --no-project --python 3.13`): without `yaml`, `tools/check_needs_confirmation_inventory.py` dies with `ModuleNotFoundError`; with `pyyaml>=6.0` all eight `check_docs_consistency.py --domain` runs and `check_docs_quality.py docs/21_rag/rag_03_*.md` exit 0.

## Problem
- The docs CI gates report a tool crash instead of a verdict. The governance workflow, which verifies that documented auto-checks exist, dies on its first step.

## Reason for Change
- Every push touching `docs/**/*.md`, `routing.md`, `rules/tool-gates.md`, or a checker file turns these checks red, so they give no information about the repository.

## Implementation Intent
- Keep the existing bare-`python` style and add the install explicitly per workflow, self-contained: each workflow installs only what its own chain imports, with the lower bounds of `pyproject.toml` (`PyYAML>=6.0`, `orjson>=3.10`) quoted in the install command.
- In the governance workflow, move the existing `Install Python dependencies` step to the top and install both packages there. The inline `orjson` install in the `Check ADR Known Deviations sync` step is left untouched, because the Issue forbids changing `run:` bodies of other steps.

## Requirements
- `REQ-001`: In `governance-docs-consistency.yml`, the `Install Python dependencies` step runs right after `Set up Python`, before `Run Needs Confirmation inventory checks`, and installs `pyyaml>=6.0` and `orjson>=3.10`.
- `REQ-002`: Each of `agent-docs-consistency.yml`, `db-docs-consistency.yml`, `deployment-docs-consistency.yml`, `eventbus-docs-consistency.yml`, `mcp-docs-consistency.yml`, `overview-docs-consistency.yml`, `rag-docs-consistency.yml`, `shared-docs-consistency.yml`, and `rag-docs-quality.yml` has one `Install Python dependencies` step between `Set up Python` and its checker step, installing `pyyaml>=6.0`.
- `REQ-003`: No checker step is removed, renamed, or made non-blocking; no `continue-on-error`, `--exit-zero`, or `if: always()` is added; every touched step keeps `set -euo pipefail`; no other `run:` body changes.
- `REQ-004`: `governance_04_documentation-checks.md` states that each docs checker workflow installs its third-party dependencies before its first checker step.
- `REQ-005`: Verification: the step order of each changed workflow is listed and the install step precedes every `python tools/` step; the isolated pre-flight passes; after the confirming push no log contains `ModuleNotFoundError`, and the conclusion of every changed workflow is reported, with any remaining failure classified as dependency or non-dependency.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `.github/workflows/governance-docs-consistency.yml` | Move `Install Python dependencies` (`:87-90`) above the first checker step (`:56`) and install both packages | First checker step imports `tools._docs_markdown` before the install runs | REQ-001, REQ-003; AC-1, AC-4 | Steps at `:56-90`: install after six checker steps; `orjson` inline at `:69` (checked in Step 2) | N/A: the workflow run is the test | Verified |
| `.github/workflows/agent-docs-consistency.yml` | Add the install step after `Set up Python` (`:27-30`) | Single checker step `check_docs_consistency.py --domain agent` at `:32-35` has no install | REQ-002, REQ-003; AC-2, AC-4 | `:27-35` (checked in Step 2) | N/A: the workflow run is the test | Verified |
| `.github/workflows/db-docs-consistency.yml` | Add the install step after `Set up Python` | Checker step at `:30-33` has no install | REQ-002, REQ-003; AC-2, AC-4 | `:25-33` (checked in Step 2) | N/A: the workflow run is the test | Verified |
| `.github/workflows/deployment-docs-consistency.yml` | Add the install step after `Set up Python` | Checker step at `:36-39` has no install | REQ-002, REQ-003; AC-2, AC-4 | `:31-39` (checked in Step 2) | N/A: the workflow run is the test | Verified |
| `.github/workflows/eventbus-docs-consistency.yml` | Add the install step after `Set up Python` | Checker step at `:30-33` has no install | REQ-002, REQ-003; AC-2, AC-4 | `:25-33` (checked in Step 2) | N/A: the workflow run is the test | Verified |
| `.github/workflows/mcp-docs-consistency.yml` | Add the install step after `Set up Python` | Checker step at `:30-33` has no install; last 20 runs failed per the Issue, latest 4 confirmed failed | REQ-002, REQ-003; AC-2, AC-4 | `:25-33` and `gh run list` (checked in Step 2) | N/A: the workflow run is the test | Verified |
| `.github/workflows/overview-docs-consistency.yml` | Add the install step after `Set up Python` | Checker step at `:32-35` has no install | REQ-002, REQ-003; AC-2, AC-4 | `:27-35` (checked in Step 2) | N/A: the workflow run is the test | Verified |
| `.github/workflows/rag-docs-consistency.yml` | Add the install step after `Set up Python` | Not listed in the Issue but its evidence names this workflow (`RAG Docs Consistency`, run 48401696597); it has the same unguarded checker step | REQ-002, REQ-003; AC-2, AC-4 | `.github/workflows/rag-docs-consistency.yml` step list: `Set up Python` then `check_docs_consistency.py --domain rag`; `gh run list` latest 3 runs `failure` (checked in Step 2) | N/A: the workflow run is the test | Verified |
| `.github/workflows/rag-docs-quality.yml` | Add the install step after `Set up Python` (`:27-30`) | Checker step `check_docs_quality.py` at `:32-35` has no install | REQ-002, REQ-003; AC-2, AC-4 | `:27-35` (checked in Step 2) | N/A: the workflow run is the test | Verified |
| `.github/workflows/shared-docs-consistency.yml` | Add the install step after `Set up Python` | Checker step at `:30-33` has no install | REQ-002, REQ-003; AC-2, AC-4 | `:25-33` (checked in Step 2) | N/A: the workflow run is the test | Verified |
| `docs/00_governance/governance_04_documentation-checks.md` | State where the CI install happens, next to the sentence "CI runs the check once per domain." | Documented CI statements must stay true and name the invocation path | REQ-004; AC-3 | `docs/00_governance/governance_04_documentation-checks.md:60` contains that sentence (checked in Step 3) | `tools/check_auto_check_inventory.py` | Verified |

Rules: one row per file; paths in backticks; row order is implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_docs_markdown.py` | Line 21 `import yaml`: the shared import every chain reaches | REQ-001, REQ-002 |
| `tools/check_known_deviation_sync.py` | Only chain member importing `orjson` | REQ-001 |
| `tools/check_docs_consistency.py` | Chain of the eight `--domain` workflows; imports `yaml` only (third-party) | REQ-002 |
| `pyproject.toml` | Lower bounds `PyYAML>=6.0` (`:17`) and `orjson>=3.10` (`:12`) used for the pins | REQ-001, REQ-002 |
| `.github/workflows/ci.yml` | `lint` job shows the `uv sync` style these workflows deliberately do not adopt | REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001): in `governance-docs-consistency.yml` the install step is step 2 (after `Set up Python`), names `pyyaml>=6.0` and `orjson>=3.10`, and precedes every `python tools/` step.
- AC-2 (REQ-002): each of the nine other files has an install step naming `pyyaml>=6.0` after `Set up Python` and before its checker step.
- AC-3 (REQ-004): `governance_04_documentation-checks.md` carries the statement, and the docs gates for the changed doc pass.
- AC-4 (REQ-003, REQ-005): the diff only adds or moves install steps; the step order of each file is listed; no `continue-on-error`, `--exit-zero`, or `if: always()` appears in the diff.
- AC-5 (REQ-005): after the confirming push, no log of the ten workflows contains `ModuleNotFoundError`; the nine non-governance workflows conclude `success`. The governance workflow's remaining result is reported with each failing step classified; its two known content findings (Risks) are not dependency failures and are tracked separately. This narrows the Issue's criterion that all nine conclude `success`, because that outcome is not reachable by dependency changes alone.

## Tests
- REQ-005: isolated pre-flight per chain with `uv run --isolated --no-project --python 3.13 --with "pyyaml>=6.0" [--with "orjson>=3.10"] python <checker>`; no pytest module is added because no `scripts/` or `tools/` file changes behavior.
- REQ-004: `uv run python tools/check_auto_check_inventory.py` and the docs gates through `uv run python tools/run_validation_gates.py --full`.

## Documentation Impact
- `docs/00_governance/governance_04_documentation-checks.md` (REQ-004), the governance document that lists where each check is enforced (`docs/00_index.md` Document References by Task, governance row). `rules/tool-gates.md` and `tools/TOOL_DESCRIPTIONS.md`: not changed (gate commands run through `uv run python` and no tool contract changes).

## Assumptions
- The `orjson` inline install in `Check ADR Known Deviations sync` stays untouched. This resolves a contradiction inside the Issue (its Unresolved Questions suggest removing the inline install; its AI Implementation Instruction forbids changing `run:` bodies) in favor of the narrower instruction; the duplicate install is harmless.
- Import audit result for the governance chain: only `tools/check_known_deviation_sync.py` imports `orjson`, in the same step that installs it, so no step depends on a package installed later once the top install exists.
- Lower-bound specifiers equal to `pyproject.toml` satisfy the Issue's "pin explicitly" constraint without relying on `uv.lock`; the pre-flight installed `PyYAML` on Python 3.13 and `import yaml` succeeded.
- `rag-docs-consistency.yml` belongs to the scope although the Issue's file list omits it: the Issue's own evidence names that workflow, its title says "every docs workflow", and the omission looks like a counting slip.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the governance workflow's two content findings also appear in CI | Local run with the project venv and with the isolated install both report them; the CI log of the governance workflow past the import crash has never been seen | Read the CI run of the confirming push; file a separate issue per finding if confirmed | False |
| UNK-02 | Whether `backward-compat-check.yml` is currently red for the same reason | Its latest listed run is 2026-07-01 (success, before `import yaml` entered); the local isolated run of its command fails with `ModuleNotFoundError` | Report to the user; file a separate issue if confirmed; not part of this Plan | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `.github/workflows/governance-docs-consistency.yml` | Modify | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `.github/workflows/agent-docs-consistency.yml` | Modify | Low | 0 | High (100% single author) | not applicable (not rsynced) |
| `.github/workflows/db-docs-consistency.yml` | Modify | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `.github/workflows/deployment-docs-consistency.yml` | Modify | Low | 0 | High (100% single author) | not applicable (not rsynced) |
| `.github/workflows/eventbus-docs-consistency.yml` | Modify | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `.github/workflows/mcp-docs-consistency.yml` | Modify | Low | 0 | High (100% single author) | not applicable (not rsynced) |
| `.github/workflows/overview-docs-consistency.yml` | Modify | Low | 0 | High (100% single author) | not applicable (not rsynced) |
| `.github/workflows/rag-docs-consistency.yml` | Modify | Low | 0 | High (100% single author) | not applicable (not rsynced) |
| `.github/workflows/rag-docs-quality.yml` | Modify | Low | 0 | High (100% single author) | not applicable (not rsynced) |
| `.github/workflows/shared-docs-consistency.yml` | Modify | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Low | 13 | High (100% single author) | not applicable (rsynced) |

## Design
- Findings recorded from Step 2 and Step 3 (checked against workflow files, source, and commands): (1) the Issue's workflow count and list are incomplete: `rag-docs-consistency.yml` has the same defect and is added; (2) "local runs are green" is overstated: with `PyYAML` and `orjson` installed, `tools/check_issue_inventory_conformance.py` exits 1 (`MCP-003: Related -> ADR-004 unresolved` in `governance_03_issue-and-uncertainty-management.md:94`) and `tools/check_docs_structure.py "docs/**/*.md"` exits 1 (`adr_02_05_008_db-seven-sqlite-store-separation.md` is 68132 bytes against a 66597 byte limit), in the project venv as well; neither is a dependency failure; (3) every other claim (line numbers, install order, `ea0c947b8`, import lists) is confirmed. Re-verified in this cycle against the current source, including the two files that changed since the recorded `Evidence revision`: `tools/check_docs_structure.py` now validates Front Matter against the canonical schema by default (`--schema` no longer needs a value), which does not change this Plan's claims about it, and `tools/TOOL_DESCRIPTIONS.md`'s row for that tool still matches; the pre-flight reproduces (no `yaml` exits 1 at `tools/_docs_markdown.py:21`, all eight domains and `check_docs_quality.py` exit 0 with `pyyaml>=6.0`).
- Install step text (the only added block, identical in the nine single-chain files; the governance one also names `orjson>=3.10`):
  `- name: Install Python dependencies` / `run: |` / `set -euo pipefail` / `python -m pip install --quiet "pyyaml>=6.0"`.
- Consumer scan and predictable fallout: no symbol, schema, or tool changes; `tools/check_auto_check_inventory.py` reads the governance doc and must still pass after the doc edit; no count, inventory row, or generated block is touched; the doc's size limit is checked by `tools/check_docs_structure.py`.
- Path B record: no import-layer effect (no `.py` change); dependency graph is the import audit above; operational: no process, port, or database lock involved; `pip-audit` not applicable (no dependency upgrade, lower bounds only).

## Implementation steps
1. **Phase 1: Governance workflow**
   - [ ] Record the current step order, move the install step to the top and name both packages (REQ-001, REQ-003; `.github/workflows/governance-docs-consistency.yml`)
2. **Phase 2: Single-chain workflows**
   - [ ] Add the install step after `Set up Python` in the nine files (REQ-002, REQ-003; `.github/workflows/agent-docs-consistency.yml`, `.github/workflows/db-docs-consistency.yml`, `.github/workflows/deployment-docs-consistency.yml`, `.github/workflows/eventbus-docs-consistency.yml`, `.github/workflows/mcp-docs-consistency.yml`, `.github/workflows/overview-docs-consistency.yml`, `.github/workflows/rag-docs-consistency.yml`, `.github/workflows/rag-docs-quality.yml`, `.github/workflows/shared-docs-consistency.yml`)
3. **Phase 3: Documentation**
   - [ ] Add the install statement (REQ-004; `docs/00_governance/governance_04_documentation-checks.md`)
4. **Phase 4: Verification (no deploy: no `scripts/` or `config/` change)**
   - [ ] Run the isolated pre-flight per chain, list each changed workflow's step order, run `uv run python tools/check_auto_check_inventory.py` and `uv run python tools/run_validation_gates.py --full` (REQ-003, REQ-004, REQ-005; `.github/workflows/governance-docs-consistency.yml`)
   - [ ] After the user approves commit and push, read the run conclusions of all ten workflows and classify each remaining failure (REQ-005; `.github/workflows/governance-docs-consistency.yml`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| nine single-chain workflows | Isolated pre-flight | `uv run --isolated --no-project --python 3.13 --with "pyyaml>=6.0" python tools/check_docs_consistency.py --domain <d>` for the eight domains, and `... python tools/check_docs_quality.py docs/21_rag/rag_03_*.md` | exit 0 (already observed before the change) |
| `.github/workflows/governance-docs-consistency.yml` | Isolated pre-flight | the nine checker commands with `--with "pyyaml>=6.0" --with "orjson>=3.10"` | no `ModuleNotFoundError`; two known content failures reported, not fixed |
| all workflow files | Static | list step order per file (`rg -n "name:\|python " <file>`) | install step precedes every `python tools/` step |
| `docs/00_governance/governance_04_documentation-checks.md` | Docs gates | `uv run python tools/check_auto_check_inventory.py`, `uv run python tools/run_validation_gates.py --full` | pass |
| ten workflows | CI | `gh run list --workflow <file>` after the confirming push | no `ModuleNotFoundError`; conclusions reported |

Quality baseline (Step 5): `N/A: no Python target`.

## Risks
- **Risk**: the governance workflow stays red after the fix because of two content findings (`check_issue_inventory_conformance.py` MCP-003 and the ADR-008 size limit in `check_docs_structure.py`) → **Mitigation**: classified as non-dependency, reported per the Issue's stop rule, and each filed as its own issue after the CI log confirms them (UNK-01); this Plan does not touch their sources.
- **Risk**: a checker chain gains a new third-party import later and the workflow crashes again → **Mitigation**: the documentation statement names the rule; each workflow stays self-contained so the failing workflow is the one to edit.
- **Risk**: the duplicate `orjson` install in the governance workflow confuses a later reader → **Mitigation**: recorded in Assumptions; removal is a separate cleanup.
- **Risk**: a typo in YAML indentation breaks the whole workflow → **Mitigation**: parse every changed file with `uv run python -c "import yaml,sys; [yaml.safe_load(open(p)) for p in sys.argv[1:]]" <files>` before commit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reorder the governance workflow install step | Completed | — | 20261210-224110 |  |
| 2 | Add the install step to the nine single-chain workflows | Completed | — | 20261210-223501 |  |
| 3 | Add the documentation statement to `governance_04_documentation-checks.md` | Completed | — | 20261210-223501 |  |
| 4 | Verification and CI confirmation | Completed | — | 20261210-224110 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-192823_01_.github_workflows_governance-docs-consistency.yml.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261210-192823_02_.github_workflows_agent-docs-consistency.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-192823_03_.github_workflows_db-docs-consistency.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-192823_04_.github_workflows_deployment-docs-consistency.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-192823_05_.github_workflows_eventbus-docs-consistency.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-192823_06_.github_workflows_mcp-docs-consistency.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-192823_07_.github_workflows_overview-docs-consistency.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-192823_08_.github_workflows_rag-docs-consistency.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-192823_09_.github_workflows_rag-docs-quality.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-192823_10_.github_workflows_shared-docs-consistency.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-192823_11_docs_00_governance_governance_04_documentation-checks.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261210-071734_ci003_docs-workflows-missing-pyyaml.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-092354
- **Evidence revision**: 911065c79fdafe136e183dbd51b0d073e831f119
- **Related target files**: `.github/workflows/governance-docs-consistency.yml`, `.github/workflows/agent-docs-consistency.yml`, `.github/workflows/db-docs-consistency.yml`, `.github/workflows/deployment-docs-consistency.yml`, `.github/workflows/eventbus-docs-consistency.yml`, `.github/workflows/mcp-docs-consistency.yml`, `.github/workflows/overview-docs-consistency.yml`, `.github/workflows/rag-docs-consistency.yml`, `.github/workflows/rag-docs-quality.yml`, `.github/workflows/shared-docs-consistency.yml`, `docs/00_governance/governance_04_documentation-checks.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent; steps at `:56-90` | `.github/workflows/governance-docs-consistency.yml` | 1 | AC-1 | governance pre-flight | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; rag-docs-consistency evidence | `.github/workflows/agent-docs-consistency.yml` | 2 | AC-2 | isolated pre-flight | Explicit in issue |
| REQ-002 | Issue Required Changes | `.github/workflows/db-docs-consistency.yml` | 2 | AC-2 | isolated pre-flight | Explicit in issue |
| REQ-002 | Issue Required Changes | `.github/workflows/deployment-docs-consistency.yml` | 2 | AC-2 | isolated pre-flight | Explicit in issue |
| REQ-002 | Issue Required Changes | `.github/workflows/eventbus-docs-consistency.yml` | 2 | AC-2 | isolated pre-flight | Explicit in issue |
| REQ-002 | Issue Required Changes | `.github/workflows/mcp-docs-consistency.yml` | 2 | AC-2 | isolated pre-flight | Explicit in issue |
| REQ-002 | Issue Required Changes | `.github/workflows/overview-docs-consistency.yml` | 2 | AC-2 | isolated pre-flight | Explicit in issue |
| REQ-002 | Issue evidence (run 48401696597) | `.github/workflows/rag-docs-consistency.yml` | 2 | AC-2 | isolated pre-flight | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes | `.github/workflows/rag-docs-quality.yml` | 2 | AC-2 | isolated pre-flight | Explicit in issue |
| REQ-002 | Issue Required Changes | `.github/workflows/shared-docs-consistency.yml` | 2 | AC-2 | isolated pre-flight | Explicit in issue |
| REQ-003 | Issue Constraints | `.github/workflows/governance-docs-consistency.yml` | 1, 2, 4 | AC-4 | diff review and step-order listing | Explicit in issue |
| REQ-004 | Issue Documentation Impact | `docs/00_governance/governance_04_documentation-checks.md` | 3 | AC-3 | `tools/check_auto_check_inventory.py`, docs gates | Explicit in issue |
| REQ-005 | Issue Acceptance Criteria and Testing Expectations | `.github/workflows/governance-docs-consistency.yml` | 4 | AC-5 | CI run conclusions | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-192823 -->
