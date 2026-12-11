## Goal
State the new startup guarantees on the EventBus configuration page (`REQ-005`): one concise operational bullet recording that startup rejects `bool` in numeric settings, NaN or Infinity in any numeric setting, and malformed `consumer_authorization` shapes with a field-naming error, while valid configurations and environment token references are unaffected.

## Scope
**Release unit**: N/A: not part of a release unit (the Plan declares every phase validates alone)

Land after `implementations/20261211-092313_01_scripts_eventbus_config.py.md` (the enforced behavior) so the page never documents guarantees the code does not yet enforce; the Plan's Phase-4 consistency run then verifies it against the implementation and the seq 02 pins.

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported `docs/24_eventbus/eventbus_07_configuration-and-operations.md` unchanged, so the cited startup-wording context is current.
- The insertion point is the `## Configuration` section's "Operational constraints:" bullet list (`docs/24_eventbus/eventbus_07_configuration-and-operations.md:52-62`), next to the existing startup-rejection bullets (`auth_token` empty fails startup at `:55`; unknown key fails startup at `:62`); the Plan's `:48-49` anchor records the same startup-behavior context and the freshness check flagged no unrecorded citation.
- The page already states the intro rule that key lists and startup validation rules are "defined by the EventBus configuration definition and the shipped `config/eventbus.toml`; they are not enumerated here" (`:52`): the new bullet states the guarantees without enumerating every numeric key, consistent with that rule.
- The Plan cites `docs/10_adr/adr_02_06_006_eventbus-broker-topology-and-scaling.md` (read-only) for the loopback-only constraint context: the new bullet must not touch bind-address wording, which the `## Bind Address` section owns (`:106-108`).

## Design decisions
- One bullet, startup-rejection framing (Plan row 3): phrase it as what startup rejects (type errors, non-finite numerics, malformed `consumer_authorization` shapes) naming the offending field, mirroring the existing bullets' "fails startup with an error naming ..." wording rather than describing implementation internals (`__post_init__`, `math.isfinite` stay invisible to operators).
- The bullet also carries the compatibility half ("valid configurations and environment token references are unaffected") so operators reading the failure list know the strictness does not change existing valid configs.

## Alternatives considered
- A new `### Strict Validation` subsection: rejected — the Plan freezes "one concise operational bullet"; a subsection duplicates the intro rule that validation rules live in the configuration definition.
- Enumerating affected keys: rejected — contradicts the page's "not enumerated here" rule and would duplicate `scripts/eventbus/config.py`.

## Implementation
### Target file
`docs/24_eventbus/eventbus_07_configuration-and-operations.md`

### Procedure
1. Insert one bullet into the `## Configuration` "Operational constraints:" list, adjacent to the unknown-key bullet (`docs/24_eventbus/eventbus_07_configuration-and-operations.md:62`): startup rejects a configuration that supplies `bool` to a numeric setting, a NaN or Infinity value in any numeric setting, or a malformed `consumer_authorization` mapping (a non-list value or a non-string key or topic element); each rejection fails startup with an error naming the offending field or key. Valid configurations, boundary-valid values, and `"${ENV:VAR}"` token references load unchanged.
2. Change nothing else on the page: the `auth_token` / token-resolution bullet (`:55`), the cross-field bullet, the unknown-key bullet, and the `### Consumer Authorization` section (which already states the fail-closed and deny-all rules at `:82`) stay byte-identical.

### Method
Single-bullet insertion using the page's existing bullet vocabulary ("fails startup", "naming"); no table, heading, or code-fence changes.

### Details
- Wording must not quote exact error message strings (the seq 02 tests own message-shape pins); the page states the guarantee, not the message text.
- Do not restate the TTL bounds or sweep interval semantics already owned by the `authz_max_ttl_seconds` / `authz_sweep_interval_seconds` bullet and the `#### Authorization TTL Expiry Sweep` subsection.

## Compatibility considerations
- Cross-page partners: the `## Configuration` intro and `### Consumer Authorization` section already match the pinned behavior; `tools/check_docs_consistency.py --domain eventbus` must stay exit 0 after the insertion.
- Same-file overlap with `plans/20261211-082816_evbc005_docs-adr-reconcile-reference.md` (adjudicated at Plan time): evbc005 owns the `### WAL Checkpoint` and `### Backup and Archive Retention` sections; this document touches only the `## Configuration` bullet list, so the two edits are disjoint.
- Documentation-only change: no exported symbols; generated reference and manifests unaffected.

## Security considerations
- N/A: the bullet records existing-enforcement posture (fail-fast startup, field-naming errors without secret material); no page-owned security contract changes.

## Rollback considerations
- Revert in reverse plan order with the code and test commits; the page otherwise promises strictness the reverted code no longer provides.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` | Exit 0 |
| `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0; the guarantee wording matches the implementation |
| `uv run python tools/check_docs_quality.py` | Exit 0 |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-5`: the page states the three rejection guarantees and the unaffected-valid-configuration clause in one bullet, and the consistency checker passes with the implemented behavior.

## Out of Scope
- The guards in `scripts/eventbus/config.py` (seq 01 document) and the tests (seq 02 document).
- The `## Bind Address`, `### WAL Checkpoint`, and `### Backup and Archive Retention` sections (owned elsewhere; evbc005 owns the latter two).
- Any change to the ADRs (`ADR-006`, `ADR-013` are read-only decision owners).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the operational-constraints bullet per Procedure 1-2 | Completed | 20261211-112549 | 20261211-112549 | one bullet inserted after the unknown-key bullet; all other bullets and sections byte-identical |
| 2 | Run the documentation checkers in the Validation plan | Completed | 20261211-113156 | 20261211-113156 | Closed 2026-12-11: batch-end full suite 19210 passed / 1 skipped / 0 failed; diff-cover measured scripts/eventbus/config.py at 100% (17 new executable lines, 0 missing); docs checkers exit 0; run_validation_gates Pass |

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
- **Requirement ID**: `REQ-005` (configuration page states the startup guarantees)
- **Source issue**: `issues/20261209-110030_evbc003_config-strict-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080816_evbc003_config-strict-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-092313
- **Related target files**: `docs/24_eventbus/eventbus_07_configuration-and-operations.md`
