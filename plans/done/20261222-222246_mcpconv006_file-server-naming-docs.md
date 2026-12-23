## Goal
- Correct the module path pattern that the MCP documents and the `mcp-server-add` skill state, so it holds for the three file servers that share one directory, and state the one naming dependency the launcher has (the `_server.py` suffix) once, with a reference to the launcher source. No file is renamed and no code changes.

## Priority
Low

## Scope
- **In-Scope**: the path-pattern sentence in `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` (the canonical statement of the rule), the tool-module pattern sentence in `docs/22_mcp/mcp_07_tool_schema_export_policy.md`, the `Module paths` sentence in `skills/mcp-server-add/SKILL.md`, and every server-directory, module, and test-directory path placeholder in `skills/mcp-server-add/workflow.md` and `SKILL.md`.
- **Out-of-Scope**: renaming any file or directory; splitting `file/` into packages; the `server_key` and port checklist lines (other Plans); the `config/<name>_mcp_server.toml` and `[mcp_servers.<name>]` placeholders of the skill; the code comment at `tests/mcp_servers/file/test_mcp_tools_validation.py:33` that repeats the old pattern (a code file, outside this documentation Plan).
- **Dependencies**: N/A: none. Three other Plans edit other lines of `mcp_06_12` (the `server_key` declaration line, the port-step line) and two edit other paragraphs of `mcp_07`; the edits are on separate lines and need no ordering.

## Background
Verified at current source (Step 2).
- The documented pattern appears at exactly these places, found with `rg` over `docs/`, `skills/`, `rules/`, and the repository root: `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md:16` (`scripts/mcp_servers/<name>/<name>_server.py`), `docs/22_mcp/mcp_07_tool_schema_export_policy.md:16` (`<server_name>/<server_name>_tools.py`), `skills/mcp-server-add/SKILL.md:32-33`, and `skills/mcp-server-add/workflow.md:38-39,51,56,132`. The Issue names three documents; the skill's `workflow.md` carries four of the sentences, which the Issue's third target ("and its `workflow.md`, only where they repeat the pattern") covers (checked in Step 2).
- `scripts/mcp_servers/file/` holds three servers in `read_server.py`, `write_server.py`, `delete_server.py`, each with its `*_tools.py`, `*_models.py`, `*_service.py`; `mdq/` and the other six servers use `<name>_server.py` and `<name>_tools.py`; GitHub also has `tools_*.py` domain modules beside `github_tools.py`, and `mdq/` has a `__main__.py` (checked in Step 2).
- The launcher finds servers with `_SERVERS_DIR.rglob("*_server.py")` (`scripts/mcp_launcher.py:172`), so it depends on the file-name suffix, not on the directory name; the module paths are also fixed in `deploy/build_binaries.sh` `ENTRIES` (checked in Step 2).
- The skill's `## Improvement feedback` section (`skills/mcp-server-add/SKILL.md:103-107`) says a missing step or changed registration point is corrected in `workflow.md`, and in the checklist when the checklist changes; `routing.md` (Documentation row exception) says such a procedure edit does not route through `python-documentation`, while an edit that documents actual code behavior does. This Plan documents actual layout, so the `docs/` rows follow the documentation rules and the skill rows follow the skill's own feedback rule (checked in Step 2).
- Path B: 4 target rows (more than 3 files), all documentation, no interface change.

- Correction (procedure phase, adversarial verification): `skills/mcp-server-add/workflow.md` carries the pattern in more places than the four listed above: the `ENTRIES` example `mcp_servers.<name>.<name>_server` (line 89) repeats it in dotted form, and lines 21, 63, 75, 93, 161, 167 (and `SKILL.md:72`) name the server or test directory with `<name>`, which is wrong for `file/`. `deploy/build_binaries.sh` `ENTRIES` shows `mcp_servers.file.read_server:mcp_file_read:...`, so the module path takes `<dir>` and `<prefix>` while the binary and config names keep `<name>` (checked against the current source).

## Problem
A reader who follows the stated pattern looks for `scripts/mcp_servers/read/read_server.py` or `file/file_server.py`, neither of which exists, and nothing says what holds when one directory carries several servers.

## Reason for Change
The mismatch is documentation only. Renaming the files would break `build_binaries.sh`, tests, and imports for no behavior gain. It is not time-sensitive.

## Implementation Intent
- Decision: state the rule once, in the checklist `mcp_06_12`, and make the other three places point to it rather than restate it. This satisfies "the `_server.py` dependency is stated once, with a reference to the launcher".
- The rule: a server lives in a package directory under `scripts/mcp_servers/`; its entry module's file name ends in `_server.py` and defines the `MCPServer` subclass (`scripts/mcp_launcher.py` discovers servers by that suffix); a directory with one server names its modules `<name>_server.py` and `<name>_tools.py`; a directory with several servers (`file/`) names each server's modules by role.
- Placeholders: use `<dir>` for the package directory and `<prefix>` for the module name prefix, both equal to the server name except in a shared directory. The skill already uses `<name>` for the configuration key (`config/<name>_mcp_server.toml`, `[mcp_servers.<name>]`), and for the file servers that is `file_read`, not `read`, so reusing `<name>` for the module prefix would give one placeholder two meanings.
- Describe the boundary, not the file inventory: no file tree and no per-file description.

## Requirements
- `REQ-001`: `mcp_06_12` states the path rule once: the package directory, the `_server.py` suffix and its launcher dependency with a reference to the launcher source, and the shared-directory case.
- `REQ-002`: `mcp_07` states the tool module pattern so it holds for the shared directory and refers to `mcp_06_12` for the rule.
- `REQ-003`: `skills/mcp-server-add/SKILL.md` states the module paths with `<dir>` and `<prefix>` and refers to `mcp_06_12` for the rule.
- `REQ-004`: `skills/mcp-server-add/workflow.md` uses `<dir>` and `<prefix>` in every module path (including the `ENTRIES` example) and `<dir>` in every server or test directory path, keeps `<name>` for configuration-key and binary names, and the command that finds `http_port` names a path that exists for every server.
- `REQ-005`: No `docs/` or `skills/` text states `<name>/<name>_server.py` or `<server_name>/<server_name>_tools.py` as the general rule, no file tree or per-file description is added, and no code file changes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Modify: reword the first checklist line and state the naming rule once, with the launcher reference | Canonical statement; the line states a path the file servers do not follow | REQ-001; REQ-005; AC-1; AC-2 | Line at `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md:16`; launcher glob at `scripts/mcp_launcher.py:172` (checked in Step 2) | N/A: documentation-only row | Verified |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | Modify: reword the tool module pattern in the opening rule and point to the checklist | The pattern names `<server_name>/<server_name>_tools.py` | REQ-002; REQ-005; AC-1 | Sentence at `docs/22_mcp/mcp_07_tool_schema_export_policy.md:16` (checked in Step 2) | N/A: documentation-only row | Verified |
| `skills/mcp-server-add/SKILL.md` | Modify: reword `Module paths` with `<dir>` and `<prefix>` and point to the checklist | The skill repeats the pattern | REQ-003; REQ-005; AC-1; AC-3 | Lines at `skills/mcp-server-add/SKILL.md:32-34` (checked in Step 2) | N/A: documentation-only row | Verified |
| `skills/mcp-server-add/workflow.md` | Modify: replace the module and directory path placeholders | The same pattern appears in the file list, two check rows, and the port command | REQ-004; REQ-005; AC-1; AC-3 | Lines at `skills/mcp-server-add/workflow.md:21,38-39,51,56,63,75,89,93,132,161,167` | N/A: documentation-only row | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_launcher.py` | The suffix dependency to reference; read only | REQ-001 |
| `deploy/build_binaries.sh` | Fixed module paths of the ten servers; read only | REQ-001 |
| `scripts/mcp_servers/file/` | The shared-directory case the rule must cover; read only | REQ-001 |
| `skills/DESIGN.md` | Docs content policy: no file tree, no per-file description | REQ-005 |
| `routing.md` | Documentation row and its skill-edit exception | REQ-003; REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-005): `rg -n "<name>/<name>_|<server_name>/<server_name>_" docs skills` returns no line, and `rg -n "<name>\.<name>_|mcp_servers/<name>" skills` returns no line.
- AC-2 (REQ-001): the `_server.py` suffix dependency is stated in one place, `mcp_06_12`, with a reference to the launcher source, and the other three documents refer to it.
- AC-3 (REQ-003; REQ-004): `skills/mcp-server-add/SKILL.md` and `workflow.md` use `<dir>` and `<prefix>` for module paths and keep `<name>` for the configuration key.
- AC-4 (REQ-005): `git diff --stat` lists only the four rows above, and `uv run python tools/run_validation_gates.py` passes, including the docs content-policy check.

## Tests
- N/A: documentation-only change. Run the documentation gates (`tools/check_docs_content_policy.py --strict`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`) through `uv run python tools/run_validation_gates.py`.
- Search check for AC-1, run once after the edit.

## Documentation Impact
Yes: the four documents above. The fact recorded is the naming boundary the launcher and build depend on (the `_server.py` suffix and the role-based names in a shared directory), located through the MCP row of `docs/00_index.md` "Document References by Task". English only in `docs/`; no file tree or per-file description (`skills/DESIGN.md` "Docs content policy").

## Assumptions
- Overlap judgment (Step 8b): other Plans edit other lines of the same files, so no ordering is required. The `server_key` declaration Plan and the port agreement Plan each add one checklist line to `mcp_06_12`, and the input-schema-source Plan and the rag_pipeline schema Plan edit the Verification paragraph of `mcp_07`; this Plan edits the first checklist line and the opening rule sentence, which none of them touch. Any order of the Plans merges without text conflict.
- The placeholder names `<dir>` and `<prefix>` are the implementer's wording choice; any pair that keeps `<name>` for the configuration key is acceptable.
- GitHub's `tools_*.py` domain modules and the `mdq` `__main__.py` are not part of the rule: the launcher and the tool schema export do not depend on them, and the rule describes only what they depend on.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `check_skills_references.py` or the heading-cycle check flags the new cross-reference from the skill to `mcp_06_12` | The two checks were not run on the edited text | Run `uv run python tools/run_validation_gates.py` after the edit and follow its output | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Modify | Low: one checklist line and one rule sentence | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | Modify | Low: one sentence | 3 | High (100% single author) | not applicable (rsynced) |
| `skills/mcp-server-add/SKILL.md` | Modify | Low: one sentence read by the new-server procedure | 1 | High (100% single author) | not applicable (not rsynced) |
| `skills/mcp-server-add/workflow.md` | Modify | Low: path placeholders read by the new-server procedure | 0 | High (95% single author) | not applicable (not rsynced) |

## Design
- Path B because the row count is 4; the change is documentation only, with no interface, schema, or code change.
- Import edges and consumer scan: not applicable, no Python file changes.
- Predictable fallout check: the documents are hand-written and not in a generated-reference domain (`tools/generate_reference_table.py --check` reports no drift for these paragraphs); the skill edits do not change a heading, so the heading-cycle check keeps its input; no test pins these sentences (`rg` over `tests/` for the old pattern finds only the code comment named in Out-of-Scope).
- The rule is stated in the checklist because the skill's own feedback rule names the checklist as the place for a registration-point change; the other three places carry only the pattern and a reference.
- No deploy step: no `scripts/` or `config/` file changes.
- Post-freeze overlap judgment (Step 8b): `finalize_plan.py --stage post-freeze` reported two overlaps, on `mcp_06_12` (three Frozen Plans) and on `mcp_07` (three Frozen Plans). Both are compatible, not conflicts: each Plan edits a different line or paragraph, as the Assumptions record, so no `Depends on` bullet is needed.

## Implementation steps
1. **Phase 1: State the rule**
   - [ ] Reword the first checklist line and add the naming rule with the launcher reference (REQ-001; REQ-005; `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`).
2. **Phase 2: Point to the rule**
   - [ ] Reword the tool module pattern (REQ-002; `docs/22_mcp/mcp_07_tool_schema_export_policy.md`).
   - [ ] Reword `Module paths` (REQ-003; `skills/mcp-server-add/SKILL.md`).
   - [ ] Replace the module and directory path placeholders (REQ-004; `skills/mcp-server-add/workflow.md`).
3. **Phase 3: Verification**
   - [ ] Run the search check and the documentation gates (REQ-005; `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`, `docs/22_mcp/mcp_07_tool_schema_export_policy.md`, `skills/mcp-server-add/SKILL.md`, `skills/mcp-server-add/workflow.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| The four documents | Search check | `rg -n "<name>/<name>_\|<server_name>/<server_name>_" docs skills` | No line |
| The four documents | Documentation and skill gates | `uv run python tools/run_validation_gates.py` | Docs content-policy, skills-reference, and heading-cycle checks pass |
| Diff scope | Review | `git diff --stat` | Only the four rows; no `scripts/`, `config/`, or `tests/` file |

## Risks
- **Risk**: the new rule sentence restates launcher logic and drifts from it → **Mitigation**: it names only the suffix and links to the source function; the launcher behavior itself is not described.
- **Risk**: `<dir>` and `<prefix>` leave `<name>` ambiguous in the skill → **Mitigation**: the skill keeps `<name>` only for the configuration key and defines the two new placeholders where they first appear.
- **Risk**: a later Plan edits the same checklist lines → **Mitigation**: recorded in Assumptions; the lines are separate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | State the naming rule once in the checklist | Completed | — | 20261223-111230 |  |
| 2 | Point the other three documents to it | Completed | — | 20261223-111230 |  |
| 3 | Run the search check and the gates | Completed | — | 20261223-111230 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-092718_01_docs_22_mcp_mcp_06_12_new-mcp-server-addition-checklist.md.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-092718_02_docs_22_mcp_mcp_07_tool_schema_export_policy.md.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261223-092718_03_skills_mcp-server-add_SKILL.md.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261223-092718_04_skills_mcp-server-add_workflow.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-100233_mcpconv006_file-server-naming-docs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-222246
- **Evidence revision**: 067f039f3b83a91d6845ebb0598a493863cdf546
- **Related target files**: `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`, `docs/22_mcp/mcp_07_tool_schema_export_policy.md`, `skills/mcp-server-add/SKILL.md`, `skills/mcp-server-add/workflow.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent and Required Changes (state the `_server.py` suffix as the launcher-relevant part); launcher glob at `scripts/mcp_launcher.py:172` | `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | 1, 3 | AC-1, AC-2 | N/A | Confirmed by repository evidence |
| REQ-005 | Constraints and Acceptance Criteria (no file tree, no code change, gates pass) | `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | 1, 3 | AC-1, AC-2 | N/A | Explicit in issue |
| REQ-002 | Required Changes (reword the one path pattern in each document); `mcp_07:16` | `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | 2, 3 | AC-1 | N/A | Explicit in issue |
| REQ-005 | Constraints and Acceptance Criteria (no file tree, no code change, gates pass) | `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | 2, 3 | AC-1 | N/A | Explicit in issue |
| REQ-003 | Target Files (`skills/mcp-server-add/SKILL.md`); `Module paths` at `SKILL.md:32-34` | `skills/mcp-server-add/SKILL.md` | 2, 3 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints and Acceptance Criteria (no file tree, no code change, gates pass) | `skills/mcp-server-add/SKILL.md` | 2, 3 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-004 | Target Files (`workflow.md`, only where it repeats the pattern); four places found at `workflow.md:38-39,51,56,132` | `skills/mcp-server-add/workflow.md` | 2, 3 | AC-1, AC-3 | N/A | Confirmed by repository evidence |
| REQ-005 | Constraints and Acceptance Criteria (no file tree, no code change, gates pass) | `skills/mcp-server-add/workflow.md` | 2, 3 | AC-1, AC-3 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-092718 -->
