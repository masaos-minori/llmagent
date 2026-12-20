## Goal
- Move `OutputPort` and `CliOutputPort` from `scripts/agent/commands/output_port.py` to `scripts/agent/output_port.py` (next to `scripts/agent/output_tags.py`), rewrite every importer, delete the old module with no re-export, and delete the unused `ExportOutputPort` protocol, so that no module outside `agent/commands/` imports upward into the command layer for an output abstraction and every printed string stays byte-identical.

## Priority
Medium

## Scope
- **In-Scope**:
  - Create `scripts/agent/output_port.py` holding both classes (single wide `@runtime_checkable` protocol kept; only the module header path line and the `ExportOutputPort` wording in comments and a docstring change).
  - Rewrite the 10 script importers and the 4 test importers of `agent.commands.output_port`.
  - Delete `scripts/agent/commands/output_port.py` (no compatibility re-export) and `scripts/agent/services/io_ports.py` (`ExportOutputPort`).
  - Repoint `tests/agent/commands/test_removed_commands.py` (line 165) to the new path.
  - Update `tools/check_docstrings_baseline.txt` for the moved and deleted modules.
  - Regenerate `registry/manifests/agent_api.yaml` and the two generated reference docs; do not hand-edit them.
- **Out-of-Scope**:
  - Splitting the protocol into capability protocols (owner decision: keep the single wide protocol).
  - Adding an `.importlinter` contract (owner decision: none; the count stays 10 kept, 0 broken).
  - The `write_success`/`write_no_data` format owner (replrev010) and the `CLIView`/`WriterBase` delegation collapse (replrev009); both are already implemented and are not touched here.
  - Moving the port to `shared/` or to a dedicated output package; splitting `agent/commands/`; adding tags to untagged messages; the MCP-side output handling.
  - Any change to a method name, signature, docstring wording (apart from the `ExportOutputPort` wording listed above), or printed format.
  - Deploying (a separate user decision).
- **Dependencies**: Ordering notes from the Issue: the replrev009 and replrev010 work is already implemented (their Plans are archived with every code step Completed), so this change starts from the current `output_port.py` and `cli_view.py`; the flowrev001 and flowrev002 merges target `artifact_ops.py` and `attempt_ops.py` and never edit `agent/workflow/validate.py`, so no ordering is required against them; the intra-agent import-direction decision (sessrev009 batch) is settled here as "no new contract". No Plan or Issue must land first.

## Background
- `scripts/agent/commands/output_port.py` (8187 B) declares `@runtime_checkable class OutputPort(Protocol)` and `class CliOutputPort`, and imports `agent.output_tags.OutputTag`. The protocol has command-display members, a section commented `# --- Writer Protocol methods (merged) ---`, a section commented `# --- ExportOutputPort Protocol methods (merged) ---` (`write_file`), and `write_stderr`.
- Importers of `agent.commands.output_port` outside `agent/commands/`: `scripts/agent/tool_output.py:11` (module default `_DEFAULT_OUT: OutputPort = CliOutputPort()`), `scripts/agent/cli_view.py:16`, `scripts/agent/services/export_formatter.py:16` (default parameter `out: OutputPort = CliOutputPort()` at line 73), and `scripts/agent/workflow/validate.py:16` (uses `CliOutputPort()` at line 30 for `write_stderr` and `write`). Inside `agent/commands/`: `cmd_session.py:27`, `db_session_ops.py:16`, `mixin_base.py:13`, `registry.py:45`, `session_title.py:10`, and `token_display.py:8` (inside `if TYPE_CHECKING:`).
- Test importers: `tests/test_cli_view.py:17`, `tests/test_output_port.py:15`, `tests/agent/commands/test_agent_cmd_context.py:14`, and a function-local import at `tests/agent/commands/test_removed_commands.py:165`. `tests/agent/test_tool_output.py` and `tests/test_export_formatter.py` do not import the module path.
- `scripts/agent/services/io_ports.py` (445 B) declares `ExportOutputPort`; its only consumers are the `(merged)` comments and a docstring in the port module, plus the docstring of the `FakeOut` test double in `tests/agent/services/test_export.py:13`.
- `registry/manifests/agent_api.yaml` records the `OutputPort` and `CliOutputPort` rows at lines 124-133 and the `ExportOutputPort` row at lines 1352-1356. They render in `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (lines 56, 57, 186). The moved classes become agent-root symbols, so their rows will render in `docs/23_agent/agent_13_reference-api-generated.md` next to the `OutputTag` row (line 126). The Issue named only `agent_14`; this is a correction found in Step 3.
- `tools/check_docstrings_baseline.txt` has the rows `agent/commands/output_port.py` and `agent/services/io_ports.py` (both `missing separator`).
- `deploy/deploy.sh` (lines 27, 36), `deploy/setup_services.sh` (line 44), and `deploy/start_agent.sh` (line 204) run `python -m agent.workflow.validate`; they name no module path of the port.

## Problem
The output abstraction is owned by the top layer of the agent package. `agent/workflow/validate.py` (a deploy-time validator that does not start the agent), `agent/services/export_formatter.py`, `agent/tool_output.py`, and `agent/cli_view.py` import upward into `agent.commands` to obtain it, and no import-linter contract sees that edge. The tag vocabulary (`agent/output_tags.py`) sits at the agent root while the port that prints it sits in `commands`. The services layer also keeps a dead `ExportOutputPort` protocol whose only references are comments, a test-double docstring, and a manifest row.

## Reason for Change
This is the placement decision of the workflow batch. `validate.py` is the live example in the batch's target area. Fixing the placement now removes the upward edge before another workflow or services module copies it, and removes the second, dead answer to "where does the output port live".

## Implementation Intent
- Place the port at the agent root, `scripts/agent/output_port.py`, next to `output_tags.py` (owner decision, 2026-12-16).
- Move the file content as is, so output stays byte-identical. Only the module header path line and the three `ExportOutputPort` wording occurrences change.
- Rewrite each importer to `from agent.output_port import ...` and delete the old module; keep `scripts/agent/commands/__init__.py` docstring-only.
- Delete `ExportOutputPort` and regenerate the manifest and reference docs through the generator.

## Requirements
- `REQ-001`: Create `scripts/agent/output_port.py` containing `OutputPort` and `CliOutputPort` moved from `scripts/agent/commands/output_port.py` with every method name, signature, docstring, and printed format unchanged. The only edits are the module header path line, and rewording the `ExportOutputPort` mentions (two comments and one class docstring) so that `rg "ExportOutputPort" scripts` has no match. `@runtime_checkable` and the single wide protocol stay.
- `REQ-002`: Rewrite every importer of `agent.commands.output_port` to `agent.output_port`: 10 files under `scripts/agent/` (4 outside `agent/commands/`: `tool_output.py`, `cli_view.py`, `services/export_formatter.py`, `workflow/validate.py`; 6 inside) and 4 test files. After the change `rg "agent\.commands\.output_port" scripts tests` has no match.
- `REQ-003`: Delete `scripts/agent/commands/output_port.py` and keep no compatibility re-export. `scripts/agent/commands/__init__.py` stays docstring-only and untouched. `tests/agent/commands/test_removed_commands.py` line 165 is repointed to the new path.
- `REQ-004`: Delete `scripts/agent/services/io_ports.py` (`ExportOutputPort`) and drop the stale name from the `FakeOut` docstring in `tests/agent/services/test_export.py` and from the docstring of `tests/test_output_port.py`.
- `REQ-005`: Regenerate `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`, and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` through `tools/generate_reference_table.py`, with no hand edit. The `OutputPort` and `CliOutputPort` rows name `scripts/agent/output_port.py` and the `ExportOutputPort` row is gone.
- `REQ-006`: Update `tools/check_docstrings_baseline.txt`: the `agent/commands/output_port.py` row becomes `agent/output_port.py` in sorted position (or is removed if the violation no longer applies) and the `agent/services/io_ports.py` row is removed.
- `REQ-007`: Keep `python -m agent.workflow.validate <path>` working: exit 0 and the `OK:` line on a valid definition, exit 1 and the `[fatal] Invalid workflow definition ...` stderr line on `WorkflowLoadError`. `PYTHONPATH=scripts uv run lint-imports` stays at 10 contracts kept, 0 broken, with no new contract. No agent module outside `agent/commands/` imports from `agent.commands` for output purposes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/output_port.py` | Create the new home of `OutputPort` and `CliOutputPort`: copy the content of the old module, change the header path line, reword the two `ExportOutputPort` comments and the one class-docstring mention | New file; the protocol must live at the agent root next to `output_tags.py` so lower layers can import it | REQ-001; AC-1, AC-2 | New file: its directory `scripts/agent/` exists and holds `output_tags.py`. Source to copy: `scripts/agent/commands/output_port.py` (8187 B; imports only `agent.output_tags`; `ExportOutputPort` text at lines 97, 113-114, 227) (checked in Step 3) | `tests/test_output_port.py`, `tests/test_cli_view.py` | Verified |
| `scripts/agent/tool_output.py` | Rewrite the import to `agent.output_port` | Importer outside `commands`; module default `_DEFAULT_OUT` uses `CliOutputPort()` | REQ-002; AC-3 | `scripts/agent/tool_output.py:11` `from agent.commands.output_port import CliOutputPort, OutputPort` (checked in Step 3) | `tests/agent/test_tool_output.py` | Verified |
| `scripts/agent/cli_view.py` | Rewrite the import to `agent.output_port` | Importer outside `commands`; `CLIView` defaults `port` to `CliOutputPort()` | REQ-002; AC-3 | `scripts/agent/cli_view.py:16` (checked in Step 3) | `tests/test_cli_view.py` | Verified |
| `scripts/agent/services/export_formatter.py` | Rewrite the import to `agent.output_port` | Services-layer module imports upward into `commands` | REQ-002; AC-3 | `scripts/agent/services/export_formatter.py:16` import and `:73` default `out: OutputPort = CliOutputPort()` (checked in Step 3) | `tests/test_export_formatter.py`, `tests/agent/services/test_export.py` | Verified |
| `scripts/agent/workflow/validate.py` | Rewrite the import to `agent.output_port`; keep imports sorted | Workflow-package deploy CLI imports upward into `commands` | REQ-002, REQ-007; AC-3, AC-5 | `scripts/agent/workflow/validate.py:16` import, `:30` `port = CliOutputPort()`; deploy scripts run `python -m agent.workflow.validate` (`deploy/deploy.sh:27`, `deploy/setup_services.sh:44`, `deploy/start_agent.sh:204`) (checked in Step 3) | `tests/agent/workflow/test_workflow_loader.py` | Verified |
| `scripts/agent/commands/registry.py` | Rewrite the import to `agent.output_port` | Commands-internal importer | REQ-002; AC-3 | `scripts/agent/commands/registry.py:45` import, `:67` and `:70` use (checked in Step 3) | `tests/agent/commands/test_agent_cmd_context.py` | Verified |
| `scripts/agent/commands/mixin_base.py` | Rewrite the import to `agent.output_port` | Commands-internal importer | REQ-002; AC-3 | `scripts/agent/commands/mixin_base.py:13` import, `:50` `_out: OutputPort = CliOutputPort()` (checked in Step 3) | `tests/agent/commands/test_agent_cmd_context.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Rewrite the import to `agent.output_port` | Commands-internal importer | REQ-002; AC-3 | `scripts/agent/commands/cmd_session.py:27` import, `:258` use (checked in Step 3) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/db_session_ops.py` | Rewrite the import to `agent.output_port` | Commands-internal importer | REQ-002; AC-3 | `scripts/agent/commands/db_session_ops.py:16` import, `:33` use (checked in Step 3) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/session_title.py` | Rewrite the import to `agent.output_port` | Commands-internal importer | REQ-002; AC-3 | `scripts/agent/commands/session_title.py:10` import, `:31` use (checked in Step 3) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/token_display.py` | Rewrite the `TYPE_CHECKING` import to `agent.output_port` | Commands-internal importer | REQ-002; AC-3 | `scripts/agent/commands/token_display.py:8` import inside `if TYPE_CHECKING:`, `:26` annotation (checked in Step 3) | `tests/agent/commands/test_agent_cmd_context.py` | Verified |
| `tests/test_cli_view.py` | Repoint the import to `agent.output_port` | Test imports the old module path | REQ-002; AC-3 | `tests/test_cli_view.py:17`; `isinstance` checks at `:247` and `:366` (checked in Step 3) | itself | Verified |
| `tests/test_output_port.py` | Repoint the import to `agent.output_port`; reword the module docstring so it no longer names `ExportOutputPort` | Test imports the old module path; docstring names the deleted protocol | REQ-002, REQ-004; AC-3, AC-4 | `tests/test_output_port.py:15` import; docstring at `:4-6` (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_context.py` | Repoint the import to `agent.output_port` | Test imports the old module path | REQ-002; AC-3 | `tests/agent/commands/test_agent_cmd_context.py:14` import, `:457` use (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_removed_commands.py` | Repoint the function-local import at line 165 to `agent.output_port` | Test imports the old module path; the owner decision names this line | REQ-002, REQ-003; AC-3 | `tests/agent/commands/test_removed_commands.py:165` `from agent.commands.output_port import CliOutputPort` (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_export.py` | Reword the `FakeOut` docstring so it no longer names the deleted `ExportOutputPort` | Docstring names a deleted protocol | REQ-004; AC-4 | `tests/agent/services/test_export.py:13` `"""Test double implementing ExportOutputPort."""` (checked in Step 3) | itself | Verified |
| `scripts/agent/commands/output_port.py` | Delete the module; no re-export | The content now lives in `agent/output_port.py`; the owner decision rules out a shim | REQ-003; AC-1, AC-3 | The file defines both classes (`:14`, `:110`); after rows 2-15 it has no importer (checked in Step 3) | `tests/test_output_port.py`, `tests/test_cli_view.py` | Verified |
| `scripts/agent/services/io_ports.py` | Delete the module | `ExportOutputPort` has no production consumer | REQ-004; AC-4 | `scripts/agent/services/io_ports.py:13` defines it; `rg "ExportOutputPort" scripts tests` shows only comments and a test-double docstring (checked in Step 3) | `tests/agent/services/test_export.py` | Verified |
| `tools/check_docstrings_baseline.txt` | Rename the `agent/commands/output_port.py` row to `agent/output_port.py` in sorted position (before `agent/output_tags.py`, line 47) and remove the `agent/services/io_ports.py` row | The baseline lists both deleted paths; a stale row fails `check_docstrings.py` | REQ-006; AC-6 | `tools/check_docstrings_baseline.txt:18` and `:59` (checked in Step 3) | none | Verified |
| `registry/manifests/agent_api.yaml` | Regenerate through `tools/generate_reference_table.py`; never hand-edit | The `OutputPort` and `CliOutputPort` rows name the old file and the `ExportOutputPort` row names a deleted file | REQ-005; AC-6 | `registry/manifests/agent_api.yaml:124-133` and `:1352-1356` (checked in Step 3) | none | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Regenerate; the moved classes now render here beside `OutputTag` | Generated block of agent-root symbols | REQ-005; AC-6 | `docs/23_agent/agent_13_reference-api-generated.md:126` is the `output_tags.py` row (checked in Step 3) | none | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Regenerate; the `OutputPort`, `CliOutputPort`, and `ExportOutputPort` rows leave this file | Generated block of subpackage symbols | REQ-005; AC-6 | `docs/23_agent/agent_14_reference-api-subpackages-generated.md:56`, `:57`, `:186` (checked in Step 3) | none | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/output_tags.py` | Single tag source that the moved port imports; stays unchanged | REQ-001 |
| `scripts/agent/commands/__init__.py` | Must stay docstring-only | REQ-003 |
| `.importlinter` | Confirms the 10 contracts stay unchanged and no intra-agent contract is added | REQ-007 |
| `deploy/deploy.sh` | Runs `python -m agent.workflow.validate` and gates deploys on its exit code | REQ-007 |
| `deploy/setup_services.sh` | Same gate at service setup | REQ-007 |
| `deploy/start_agent.sh` | Same gate at agent start | REQ-007 |
| `tests/agent/test_tool_output.py` | Asserts tool-output behavior through injected ports; imports no module path | REQ-002 |
| `tests/test_export_formatter.py` | Exercises `export_formatter` with port injection; imports no module path | REQ-002 |
| `scripts/agent/commands/cmd_context.py` | Commands-internal module that reaches the port through `MixinBase._out`, with no direct import | REQ-002 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-003): `scripts/agent/output_port.py` exists and `scripts/agent/commands/output_port.py` does not; `git diff` of the moved content, compared with the old file, shows only the header path line and the three `ExportOutputPort` wording edits.
- AC-2 (REQ-001): `uv run pytest tests/test_output_port.py tests/test_cli_view.py` passes with unchanged expected output strings; `isinstance(CliOutputPort(), OutputPort)` still holds.
- AC-3 (REQ-002, REQ-003): `rg "agent\.commands\.output_port|commands/output_port" scripts tests` has no match, and `rg "from agent.output_port import" scripts` lists the 10 script importers.
- AC-4 (REQ-004): `rg "ExportOutputPort" scripts tests docs registry` has no match and `scripts/agent/services/io_ports.py` does not exist.
- AC-5 (REQ-007): `PYTHONPATH=scripts uv run python -m agent.workflow.validate config/workflows/default.json` exits 0 with the `OK:` line; the same command on an invalid JSON file exits 1 with the `[fatal] Invalid workflow definition` stderr line; `PYTHONPATH=scripts uv run lint-imports` reports 10 kept and 0 broken.
- AC-6 (REQ-005, REQ-006): `uv run python tools/generate_reference_table.py --check` reports no drift; the `OutputPort` and `CliOutputPort` rows read `scripts/agent/output_port.py` in `agent_13`; no `OutputPort` or `ExportOutputPort` row remains in `agent_14`; `uv run python tools/check_docstrings.py` passes with no stale baseline row.
- AC-7 (all): `uv run pytest tests/test_cli_view.py tests/agent/commands tests/agent/test_tool_output.py tests/test_export_formatter.py tests/test_output_port.py tests/agent/services tests/agent/workflow` passes, then `uv run pytest tests/agent` and `uv run pytest tests/` pass (apart from failures registered in `tools/known_test_failures_baseline.txt`); `uv run mypy scripts/agent`, `uv run ruff check scripts/agent tests`, and `uv run python tools/check_module_size.py` pass.

## Tests
- REQ-001 and REQ-002: the existing suites are the characterization tests of the printed contract (`tests/test_output_port.py`, `tests/test_cli_view.py`, `tests/agent/test_tool_output.py`, `tests/test_export_formatter.py`, `tests/agent/commands`); they are repointed, not rewritten, and every expected string stays unchanged.
- REQ-003: `tests/agent/commands/test_removed_commands.py` (help output built through the repointed import).
- REQ-004: `tests/agent/services/test_export.py` keeps its `FakeOut` double; it passes unchanged apart from its docstring.
- REQ-005 and REQ-006: `tools/generate_reference_table.py --check` and `tools/check_docstrings.py`.
- REQ-007: the deploy-path commands in AC-5 (no unit test covers `agent.workflow.validate` today; `rg "workflow.validate" tests` finds none, so the commands run once as proof), and `lint-imports`.
- No new test is added: the change moves files and imports only, and the Issue does not ask for one.

## Documentation Impact
- `docs/23_agent/agent_13_reference-api-generated.md` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` change through regeneration only (REQ-005). The Issue named only `agent_14`; the moved classes render in `agent_13`.
- The narrative chapters `docs/23_agent/agent_07_02_cli-and-commands-cliview.md` and `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` mention `OutputPort` by class name only; `rg "commands/output_port|agent\.commands\.output_port" docs` finds a path only in the two generated files, so no narrative edit is needed. `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md` shows the `agent.workflow.validate` command, which does not change.
- Doc gates for the regenerated files: `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/23_agent/agent_13_reference-api-generated.md docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain agent`, and `uv run python tools/check_docs_japanese.py` (`rules/tool-gates.md`). `uv run python tools/run_validation_gates.py` selects the same set.

## Assumptions
- The Issue's Unresolved Questions are answered by the owner decision of 2026-12-16 (placement at `scripts/agent/output_port.py`, no shim, delete `ExportOutputPort`, keep the single wide protocol, no new contract, repoint `test_removed_commands.py:165`); each is treated as Explicit in issue, not as an assumption.
- Corrected understanding (Step 3): the moved classes belong to the agent-root reference block, so `docs/23_agent/agent_13_reference-api-generated.md` is also a target row. Falsifiable by `generate_reference_table.py --check` after regeneration: if `agent_13` shows no change, row 21 is dropped.
- Corrected understanding (Step 3): `rg "ExportOutputPort" scripts` also matches the `(merged)` section comments at `output_port.py:97` and `:227` and the `CliOutputPort` class docstring at `:113-114`, not only the definition. The Issue's acceptance criterion (no match after deletion) therefore needs those three wordings reworded, a comment and docstring edit with no behavior effect. Falsifiable by `rg "ExportOutputPort" scripts`.
- Corrected understanding (Step 3): `tools/check_docstrings_baseline.txt` carries rows for both moved and deleted modules, and `check_docstrings.py` fails on a stale row; the Issue did not list it. Whether `agent/output_port.py` keeps the `missing separator` finding is decided by running the checker (the docstring body stays as is, so it is expected to keep it).
- Corrected understanding (Step 3): `tests/test_output_port.py:15`, `tests/agent/commands/test_agent_cmd_context.py:14`, and the `tests/agent/services/test_export.py:13` docstring exist alongside the test files the Issue named. `tests/agent/test_tool_output.py` and `tests/test_export_formatter.py` import no module path and need no edit.
- Overlap judgment, replrev009 and replrev010: both archived Plans have every code row `Completed` (only the deploy hand-off row is pending), and the current `cli_view.py` and `output_port.py` already carry their results (shared `_write_untagged`, forwarding writers). They are closed dependencies, so no `Depends on` bullet. Falsifiable by reading `output_port.py` at implementation start.
- Overlap judgment, flowrev001 and flowrev002: their Plans edit `artifact_ops.py`, `attempt_ops.py`, the manifest, and `agent_14`, not `agent/workflow/validate.py`; their only shared rows with this Plan are generated files, so the overlap is compatible (regeneration is order-independent). The flowrev014 Plan names `validate.py` only as a caller of `WorkflowLoader.load()` in prose and does not edit it.
- Overlap judgment (Step 8b, `finalize_plan.py --stage post-freeze` reported 3 findings naming this Plan, all compatible): (1) `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` are also targeted by the flowrev001, flowrev002, and flowrev008 Plans; each regenerates the file from live code and touches different symbol rows, so the result is order-independent and the implementer regenerates last (compatible). (2) `tools/check_docstrings_baseline.txt` is also targeted by the crawlrev011 Plan, which removes the two `rag/ingestion/` rows; this Plan edits only the `agent/commands/output_port.py` and `agent/services/io_ports.py` rows (compatible, distinct lines). No Plan listed a `Depends on` ordering for this Plan, and none is added. Later judgment (2026-12-17, after `mcpsrvrev005` froze): `plans/20261217-074829_mcpsrvrev005_delete-dead-github-common.md` also targets `tools/check_docstrings_baseline.txt` — it removes the `mcp_servers/github/github_server_common.py` row (`:156` at that Plan's evidence revision) while this Plan edits only the `agent/commands/output_port.py` and `agent/services/io_ports.py` rows; distinct rows of one file, compatible, no ordering added; each implementer locates rows by module-path token. Also (2026-12-17, `mcpsrvrev006`): `plans/20261217-075234_mcpsrvrev006_delete-dead-github-formatter.md` removes the `mcp_servers/github/formatter.py` row (`:147` at that Plan's evidence revision) of the same file — same rule, distinct rows, compatible. Also (2026-12-17, `mcpsrvrev007`): `plans/20261217-075815_mcpsrvrev007_delete-empty-github-routers.md` removes the four `mcp_servers/github/github_server_{file,issues,pull_requests,repository}.py` rows (HEAD `:157-160`) of the same file — same rule, distinct rows, compatible. Also (2026-12-17, `mcpsrvrev008`): `plans/20261217-080758_mcpsrvrev008_delete-unwired-action-result.md` removes the `shared/action_result.py` row (HEAD `:232`) of the same file — distant, distinct rows, compatible.
- `docs/23_agent/agent_13_reference-api-generated.md` is named by the flowrev009 Plan only as a Reference File, so it is not a target overlap (compatible; regeneration is order-independent).
- Overlap judgment, the sessrev009 Plan (archived; its rows are still `In Progress` and the `SessionTarget` move has not landed): it edits the `from agent.session import ...` line of `commands/session_title.py`, while this Plan edits the `from agent.commands.output_port import ...` line at `:10`; separate lines, compatible. The implementer re-reads the import block at implementation time.
- `ruff` isort ordering reorders `from agent.output_port import ...` against neighbors (`agent.output_tags`, `agent.workflow.models`, `agent.context`, ...); `uv run ruff check --select I --fix <file>` is allowed on the rewritten files and counts as part of the import rewrite.
- No cycle arises: `agent/output_port.py` imports only `agent.output_tags` (`StrEnum` only), and `scripts/agent/__init__.py` imports nothing.
- `scripts/agent/commands/mixin_base.py` still defines `_out: OutputPort = CliOutputPort()` after the move; the default instance creation does not change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether an external consumer (a tool or documented API surface) reads the `ExportOutputPort` manifest row, which would make its deletion a contract change | `rg "ExportOutputPort" tools docs rules skills registry` finds only the manifest row and the generated `agent_14` row; no tool reads it by name. The owner decision already chose deletion | Confirm with `generate_reference_table.py --check` and `tools/check_contract_drift.py` after regeneration | False |
| UNK-02 | Whether the sessrev009 work lands before this change and moves the `SessionTarget` import in `session_title.py` | The sessrev009 Plan rows are `In Progress`; `SessionTarget` is still defined in `scripts/agent/session.py` | Re-read the import block of `commands/session_title.py` at implementation start; the two edits touch different lines | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/output_port.py` | Create | High: 10 script importers and 4 test importers | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/tool_output.py` | Modify | Low: one import line | 1 | High (90% single author) | not applicable (rsynced) |
| `scripts/agent/cli_view.py` | Modify | Low: one import line | 2 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/services/export_formatter.py` | Modify | Low: one import line | 1 | High (88% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/validate.py` | Modify | Medium: the deploy CLI that `deploy.sh`, `setup_services.sh`, and `start_agent.sh` gate on | 0 | High (86% single author) | not applicable (rsynced) |
| `scripts/agent/commands/registry.py` | Modify | Low: one import line | 6 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/commands/mixin_base.py` | Modify | Low: one import line | 2 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_session.py` | Modify | Low: one import line | 8 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/commands/db_session_ops.py` | Modify | Low: one import line | 3 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/commands/session_title.py` | Modify | Low: one import line | 2 | High (90% single author) | not applicable (rsynced) |
| `scripts/agent/commands/token_display.py` | Modify | Low: one `TYPE_CHECKING` import line | 0 | High (80% single author) | not applicable (rsynced) |
| `tests/test_cli_view.py` | Modify | Low: test import | 2 | High (94% single author) | not applicable (rsynced) |
| `tests/test_output_port.py` | Modify | Low: test import and docstring | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify | Low: test import | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_removed_commands.py` | Modify | Low: test import | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_export.py` | Modify | Low: docstring only | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/output_port.py` | Delete | High: any missed importer fails at import time | 1 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/services/io_ports.py` | Delete | Low: no importer | 0 | High (75% single author) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low: two baseline rows | 9 | High (100% single author) | not applicable (not rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low: generated rows | 53 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low: generated rows | 34 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low: generated rows | 32 | High (100% single author) | not applicable (rsynced) |

## Design
- Placement: `scripts/agent/output_port.py`, a relocation inside the `agent` layer, so no cross-package contract changes. The moved module imports only `agent.output_tags`. The alternative (a `shared/` home or a dedicated output package) is rejected by the owner decision as a larger design step. A compatibility re-export is rejected: the repository treats such shims as debt, and `pre-commit` carries a `check-compat-shims` hook.
- Protocol granularity: the single wide `@runtime_checkable` protocol stays (owner decision). The `(merged)` comments are kept except for the `ExportOutputPort` wording, which is reworded to name the export method group (`write_file`) so the deleted protocol is no longer mentioned.
- `ExportOutputPort`: deleted with its manifest row; no adoption in `export_formatter.py` (it already uses `OutputPort`).
- Import direction: after the change `agent/workflow/validate.py`, `agent/services/export_formatter.py`, `agent/tool_output.py`, and `agent/cli_view.py` import from the agent root; `agent/commands/*` import from the root as well. `agent.commands` imports no new module, and `scripts/agent/commands/__init__.py` stays untouched. The Issue's import-direction question is settled as "no new `.importlinter` contract", which keeps the count at 10.
- Consumer scan (`tools/scan_change_consumers.py --seed agent.commands.output_port`): 10 script candidates and 4 test candidates, every one a target row above; the scan has no patch/import candidates because the seed is a module path with no defining symbol, and `rg "output_port" scripts tests docs tools deploy config registry` finds no `patch(...)` or `mock.patch` string naming the module path. Other consumers: `deploy/*.sh` call only the `agent.workflow.validate` module (not affected: they name no port path); `tools/check_status_value_baseline.txt` names two archived procedure files whose file names contain `output_port_py` (not affected: historical file names, not a module path).
- Predictable fallout check: module size, `output_port.py` is 8187 B against the 32768 B gate and gains no code (not affected); no baseline row exists for it in `tools/check_module_size_baseline.txt`; skill size, no covered instruction file changes (not affected); pinned counts, no test pins an inventory of agent modules or of manifest rows touching these symbols (not affected, `rg` over `tests/`); tool inventory, no `tools/*.py` added or removed (not affected); generated blocks, the manifest, `agent_13`, and `agent_14` are rows 20-22 and `generate_reference_table.py --check` currently reports no drift; docstring baseline, `tools/check_docstrings_baseline.txt` is row 19.
- Validation baseline (Step 5, run on the current tree): `radon cc` on `output_port.py`, `validate.py`, `tool_output.py`, and `export_formatter.py` shows grade A everywhere except `render_history_md` (B, 8, untouched); `vulture scripts --min-confidence 80` reports three unrelated findings under `scripts/rag/` (none in a target file); `bandit -r scripts -c pyproject.toml` reports no finding in a target file (scan covered `scripts/agent/`). The diff-cover baseline is not run in this phase; the Plan requires `diff-cover --fail-under=90` per `rules/toolchain.md` section 7, which the change meets because it adds no executable line beyond import statements.
- Path classification: Path B (22 target rows, a runtime-facing module path change). `workflow-path-b.md` analyses: `lint-imports` currently reports 10 kept, 0 broken (run in Step 3); the import graph of the new module is one edge (`agent.output_tags`); no database, port, or process is involved, so the operational dependency inspection is not applicable. Churn and bus factor columns are `N/A` because they were not computed.

## Implementation steps
1. **Phase 1: Create the new module**
   - [ ] Copy the old module to `scripts/agent/output_port.py`, change the header path line, and reword the two `ExportOutputPort` comments and the class-docstring mention (REQ-001; `scripts/agent/output_port.py`). Run `uv run pytest tests/test_output_port.py tests/test_cli_view.py`.
2. **Phase 2: Rewrite the script importers**
   - [ ] Rewrite the import in `scripts/agent/tool_output.py`, `scripts/agent/cli_view.py`, `scripts/agent/services/export_formatter.py`, and `scripts/agent/workflow/validate.py` (REQ-002, REQ-007).
   - [ ] Rewrite the import in `scripts/agent/commands/registry.py`, `scripts/agent/commands/mixin_base.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/db_session_ops.py`, `scripts/agent/commands/session_title.py`, and `scripts/agent/commands/token_display.py` (REQ-002). Run `uv run ruff check --select I --fix` on the ten files and `PYTHONPATH=scripts uv run python -m agent.workflow.validate config/workflows/default.json`.
3. **Phase 3: Repoint the tests**
   - [ ] Repoint the imports in `tests/test_cli_view.py`, `tests/test_output_port.py`, `tests/agent/commands/test_agent_cmd_context.py`, and `tests/agent/commands/test_removed_commands.py` (REQ-002, REQ-003); reword the docstring of `tests/test_output_port.py` and of `tests/agent/services/test_export.py` (REQ-004). Run the output-focused suites, then `uv run pytest tests/agent/commands tests/agent/workflow`.
4. **Phase 4: Delete the old modules**
   - [ ] Delete `scripts/agent/commands/output_port.py` (REQ-003) and `scripts/agent/services/io_ports.py` (REQ-004); confirm `rg "agent\.commands\.output_port" scripts tests` and `rg "ExportOutputPort" scripts tests` have no match.
   - [ ] Update `tools/check_docstrings_baseline.txt` (REQ-006) and run `uv run python tools/check_docstrings.py`.
5. **Phase 5: Regenerate the manifest and reference docs**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests --type agent` (add `--type agent_subpackages` if `agent_14` still shows stale rows), then `--check`; confirm the diffs of `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`, and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` contain only the moved and deleted rows (REQ-005).
6. **Phase 6: Verification and deployment hand-off**
   - [ ] Run the full validation plan below, including the invalid-definition deploy-path proof. Deploying `scripts/` is the user's decision: hand off to `skills/deploy/SKILL.md` after the change is committed and pushed (all changed files are rsynced, so `deploy.sh` needs no edit). No target row is changed in this phase (REQ-007).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/output_port.py` and the output-focused suites | Unit | `uv run pytest tests/test_output_port.py tests/test_cli_view.py tests/agent/test_tool_output.py tests/test_export_formatter.py` | Pass with unchanged expected strings |
| `scripts/agent/commands/` importers | Unit | `uv run pytest tests/agent/commands` | Pass |
| `scripts/agent/workflow/validate.py` | Integration (deploy path) | `PYTHONPATH=scripts uv run python -m agent.workflow.validate config/workflows/default.json` and the same command on an invalid JSON file in a scratch directory | Exit 0 and the `OK:` line; exit 1 and the `[fatal] Invalid workflow definition` stderr line |
| `scripts/agent/workflow/` and `scripts/agent/services/` | Unit | `uv run pytest tests/agent/workflow tests/agent/services` | Pass |
| Whole agent package | Integration | `uv run pytest tests/agent`, then `uv run pytest tests/` | Pass, apart from failures registered in `tools/known_test_failures_baseline.txt` |
| Import layering | Architecture | `PYTHONPATH=scripts uv run lint-imports` | 10 kept, 0 broken |
| No remaining old references | Static | `rg -e "agent\.commands\.output_port" -e "commands/output_port" -e "ExportOutputPort" scripts tests docs registry` | No match |
| Types and lint | Static | `uv run ruff format --check scripts/agent tests`, `uv run ruff check scripts/agent tests`, `uv run mypy scripts/agent` | Pass |
| Module size and docstrings | Static | `uv run python tools/check_module_size.py`, `uv run python tools/check_docstrings.py` | Pass (`output_port.py` 8187 B against the 32768 B gate; no stale baseline row) |
| Manifest and generated docs | Generator | `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_contract_drift.py` | No drift |
| Regenerated docs | Doc gates | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/23_agent/agent_13_reference-api-generated.md docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain agent` | Pass |
| Security | Static | `uv run bandit -r scripts/agent -c pyproject.toml` | No new finding |
| Whole change | Gates | `git add -N scripts/agent/output_port.py` first, then `uv run python tools/run_validation_gates.py`; `diff-cover` per `rules/toolchain.md` section 7 | Pass; diff-cover at or above 90 |

## Risks
- **Risk**: A missed importer (for example a dynamic or lazy import) breaks at import time after the old module is deleted. → **Mitigation**: the consumer scan lists 14 candidates, all rows; the delete happens in Phase 4 only after Phases 2-3 pass; `rg` and the full `pytest tests/` run prove no reference remains.
- **Risk**: The deploy gate `python -m agent.workflow.validate` fails after the move and blocks `deploy.sh`, `setup_services.sh`, and `start_agent.sh`. → **Mitigation**: run the valid and invalid deploy-path commands in Phase 2 and Phase 6; the exit codes and the `[fatal]` line shape are unchanged because only the import line changes.
- **Risk**: Rewording the three `ExportOutputPort` mentions drifts the `OutputPort` or `CliOutputPort` summary used by the manifest generator. → **Mitigation**: the generator reads the first docstring line (`Interface for writing structured output from slash commands.` and `Concrete OutputPort that writes to stdout via print().`), which is not changed; `--check` confirms.
- **Risk**: Generated-file conflicts with the other open Plans that regenerate the same manifest and reference docs. → **Mitigation**: regenerate from live code last, never merge by hand, and run `--check` after the final rebase.
- **Risk**: A stale or missing row in `tools/check_docstrings_baseline.txt` fails the checker. → **Mitigation**: edit the rows in Phase 4 and run `check_docstrings.py` immediately; if `agent/output_port.py` no longer has the violation, remove its row.
- **Risk**: Import ordering (ruff `I`) fails on the rewritten files. → **Mitigation**: run `ruff check --select I --fix` on those files in Phase 2.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: create `scripts/agent/output_port.py` from the old module (row 1) | Completed | — | 20261218-201653 |  |
| 2 | Phase 2: rewrite the 10 script importers (rows 2-11) | Completed | — | 20261218-201653 |  |
| 3 | Phase 3: repoint the tests and reword the two docstrings (rows 12-16) | Completed | — | 20261218-201653 |  |
| 4 | Phase 4: delete the old modules and update the docstring baseline (rows 17-19) | Completed | — | 20261218-201653 |  |
| 5 | Phase 5: regenerate the manifest and the two reference docs (rows 20-22) | Completed | — | 20261218-201653 |  |
| 6 | Phase 6: verification and deployment hand-off (no target row) | Completed | — | — | Deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-192842_01_scripts_agent_output_port.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-192842_02_scripts_agent_tool_output.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-192842_03_scripts_agent_cli_view.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-192842_04_scripts_agent_services_export_formatter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-192842_05_scripts_agent_workflow_validate.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-192842_06_scripts_agent_commands_registry.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-192842_07_scripts_agent_commands_mixin_base.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-192842_08_scripts_agent_commands_cmd_session.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-192842_09_scripts_agent_commands_db_session_ops.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-192842_10_scripts_agent_commands_session_title.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-192842_11_scripts_agent_commands_token_display.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-192842_12_tests_test_cli_view.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261217-192842_13_tests_test_output_port.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261217-192842_14_tests_agent_commands_test_agent_cmd_context.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261217-192842_15_tests_agent_commands_test_removed_commands.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261217-192842_16_tests_agent_services_test_export.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261217-192842_17_scripts_agent_commands_output_port.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261217-192842_18_scripts_agent_services_io_ports.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261217-192842_19_tools_check_docstrings_baseline.txt.md | 4 | Procedure | Completed | — | — |
| implementations/20261217-192842_20_registry_manifests_agent_api.yaml.md | 5 | Procedure | Completed | — | — |
| implementations/20261217-192842_21_docs_23_agent_agent_13_reference-api-generated.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261217-192842_22_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135120_flowrev020_move-port-below-commands.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-211934
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/agent/output_port.py`, `scripts/agent/tool_output.py`, `scripts/agent/cli_view.py`, `scripts/agent/services/export_formatter.py`, `scripts/agent/workflow/validate.py`, `scripts/agent/commands/registry.py`, `scripts/agent/commands/mixin_base.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/db_session_ops.py`, `scripts/agent/commands/session_title.py`, `scripts/agent/commands/token_display.py`, `tests/test_cli_view.py`, `tests/test_output_port.py`, `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_removed_commands.py`, `tests/agent/services/test_export.py`, `scripts/agent/commands/output_port.py`, `scripts/agent/services/io_ports.py`, `tools/check_docstrings_baseline.txt`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (move the two classes, byte-identical output); owner decision 2026-12-16 | `scripts/agent/output_port.py` | 1 | AC-1, AC-2 | `tests/test_output_port.py`, `tests/test_cli_view.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (rewrite every import); Background importer list; Step 3 consumer scan | `scripts/agent/tool_output.py` | 2 | AC-3 | `tests/agent/test_tool_output.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (rewrite every import); Background importer list; Step 3 consumer scan | `scripts/agent/cli_view.py` | 2 | AC-3 | `tests/test_cli_view.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (rewrite every import); Background importer list; Step 3 consumer scan | `scripts/agent/services/export_formatter.py` | 2 | AC-3 | `tests/test_export_formatter.py`, `tests/agent/services/test_export.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (rewrite every import); Background importer list; Step 3 consumer scan | `scripts/agent/workflow/validate.py` | 2 | AC-3, AC-5 | `tests/agent/workflow/test_workflow_loader.py` | Explicit in issue |
| REQ-007 | Issue Required Changes (validate.py stays runnable) and Acceptance Criteria (lint-imports 10 kept) | `scripts/agent/workflow/validate.py` | 2 | AC-3, AC-5 | `tests/agent/workflow/test_workflow_loader.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (rewrite every import); Background importer list; Step 3 consumer scan | `scripts/agent/commands/registry.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_context.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (rewrite every import); Background importer list; Step 3 consumer scan | `scripts/agent/commands/mixin_base.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_context.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (rewrite every import); Background importer list; Step 3 consumer scan | `scripts/agent/commands/cmd_session.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (rewrite every import); Background importer list; Step 3 consumer scan | `scripts/agent/commands/db_session_ops.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (rewrite every import); Background importer list; Step 3 consumer scan | `scripts/agent/commands/session_title.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (rewrite every import); Background importer list; Step 3 consumer scan | `scripts/agent/commands/token_display.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_context.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (rewrite every import); Background importer list; Step 3 consumer scan | `tests/test_cli_view.py` | 3 | AC-3 | `tests/test_cli_view.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (rewrite every import); Background importer list; Step 3 consumer scan | `tests/test_output_port.py` | 3 | AC-3, AC-4 | `tests/test_output_port.py` | Explicit in issue |
| REQ-004 | Issue Implementation Intent (resolve ExportOutputPort); owner decision | `tests/test_output_port.py` | 3 | AC-3, AC-4 | `tests/test_output_port.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (rewrite every import); Background importer list; Step 3 consumer scan | `tests/agent/commands/test_agent_cmd_context.py` | 3 | AC-3 | `tests/agent/commands/test_agent_cmd_context.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (rewrite every import); Background importer list; Step 3 consumer scan | `tests/agent/commands/test_removed_commands.py` | 3 | AC-3 | `tests/agent/commands/test_removed_commands.py` | Explicit in issue |
| REQ-003 | Issue Unresolved Questions owner decision (no re-export, repoint test_removed_commands.py:165) | `tests/agent/commands/test_removed_commands.py` | 3 | AC-3 | `tests/agent/commands/test_removed_commands.py` | Explicit in issue |
| REQ-004 | Issue Implementation Intent (resolve ExportOutputPort); owner decision | `tests/agent/services/test_export.py` | 3 | AC-4 | `tests/agent/services/test_export.py` | Explicit in issue |
| REQ-003 | Issue Unresolved Questions owner decision (no re-export, repoint test_removed_commands.py:165) | `scripts/agent/commands/output_port.py` | 4 | AC-1, AC-3 | `tests/test_output_port.py`, `tests/test_cli_view.py` | Explicit in issue |
| REQ-004 | Issue Implementation Intent (resolve ExportOutputPort); owner decision | `scripts/agent/services/io_ports.py` | 4 | AC-4 | `tests/agent/services/test_export.py` | Explicit in issue |
| REQ-006 | Repository evidence: tools/check_docstrings_baseline.txt rows 18 and 59 (Step 3) | `tools/check_docstrings_baseline.txt` | 4 | AC-6 | N/A | Derived from confirmed evidence |
| REQ-005 | Issue Constraints (regenerate manifest via generator); Step 3 check of agent_13 and agent_14 | `registry/manifests/agent_api.yaml` | 5 | AC-6 | N/A | Explicit in issue |
| REQ-005 | Issue Constraints (regenerate manifest via generator); Step 3 check of agent_13 and agent_14 | `docs/23_agent/agent_13_reference-api-generated.md` | 5 | AC-6 | N/A | Explicit in issue |
| REQ-005 | Issue Constraints (regenerate manifest via generator); Step 3 check of agent_13 and agent_14 | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 5 | AC-6 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-192842 -->
