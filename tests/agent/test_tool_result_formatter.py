"""tests/test_tool_result_formatter.py
Unit tests for agent/tool_result_formatter.py — mask_args, build_preview.
"""

from __future__ import annotations

from copy import deepcopy

from agent.config_builders import build_agent_config
from agent.config_dataclasses import AgentConfig, ToolConfig
from agent.config_section_builders import _build_tool_config
from agent.tool_result_formatter import (
    build_execution_failure_text,
    build_github_preview,
    build_preview,
    mask_args,
    turn_limit_hint,
)

from tests.agent._config_test_defaults import SHIPPED_DB_PATH_KEYS


def _cfg(**overrides: dict) -> AgentConfig:
    defaults: dict = {
        "context_char_limit": 8000,
        "context_compress_turns": 4,
        "tool_cache_ttl": 300,
        "top_k_search": 20,
        "top_k_rerank": 15,
        "rag_top_k": 5,
        "use_mqe": True,
        "use_search": True,
        "use_rrf": True,
        "use_rerank": True,
        "llm_retry_base_delay": 1.0,
        "rag_min_score": 0.0,
        "max_chunks_per_doc": 2,
        "use_two_stage_fetch": False,
        "two_stage_max_docs": 2,
        "serial_tool_calls": False,
        "tool_result_max_llm_chars": 4000,
        "masked_fields": [],
        "allowed_tools": [],
        "tool_definitions": [],
        "tool_safety_tiers": {},
        "approval_risk_rules": {},
        "approval_protected_paths": [],
        "approval_github_allowed_repos": [],
        "approval_high_risk_branches": [],
        "approval_shell_safe_prefixes": [],
        "approval_resource_keys": {"path_keys": [], "branch_keys": []},
        "allowed_root": "",
        # build_agent_config() resolves the typed DB configuration from the mapping, so the fixture supplies the mirrored path keys.
        **SHIPPED_DB_PATH_KEYS,
        "mcp_servers": {"_test": {"transport": "http", "url": "http://localhost:8000"}},
    }
    defaults.update(overrides)
    return build_agent_config(defaults)


class TestMaskArgsDefaultConfig:
    def test_write_file_content_is_masked_by_default(self) -> None:
        result = mask_args(
            {"path": "/tmp/f", "content": "body"}, ToolConfig().masked_fields
        )
        assert result == {"path": "/tmp/f", "content": "***"}

    def test_edit_file_nested_keys_are_masked_by_default(self) -> None:
        args = {"path": "/tmp/f", "edits": [{"old_text": "a", "new_text": "b"}]}
        result = mask_args(args, ToolConfig().masked_fields)
        assert result == {
            "path": "/tmp/f",
            "edits": [{"old_text": "***", "new_text": "***"}],
        }

    def test_builder_fallback_matches_dataclass_default(self) -> None:
        tool_cfg = _build_tool_config({})
        assert tool_cfg.masked_fields == ["content", "old_text", "new_text"]
        assert tool_cfg.masked_fields == ToolConfig().masked_fields


class TestMaskArgs:
    def test_masks_specified_fields(self) -> None:
        result = mask_args({"password": "secret123", "path": "/tmp/f"}, ["password"])
        assert result == {"password": "***", "path": "/tmp/f"}

    def test_empty_masked_fields_returns_unchanged(self) -> None:
        result = mask_args({"path": "/tmp/f"}, [])
        assert result == {"path": "/tmp/f"}

    def test_empty_args_returns_empty(self) -> None:
        result = mask_args({}, ["secret"])
        assert result == {}

    def test_masked_field_not_in_args_ignored(self) -> None:
        result = mask_args({"path": "/tmp/f"}, ["secret"])
        assert result == {"path": "/tmp/f"}

    def test_all_fields_masked(self) -> None:
        result = mask_args({"a": "1", "b": "2"}, ["a", "b"])
        assert result == {"a": "***", "b": "***"}

    def test_non_string_values_preserved(self) -> None:
        result = mask_args({"path": "/tmp/f", "count": 42, "flag": True}, ["secret"])
        assert result == {"path": "/tmp/f", "count": 42, "flag": True}

    def test_masks_nested_dict(self) -> None:
        result = mask_args({"a": {"file_content": "s"}}, ["file_content"])
        assert result == {"a": {"file_content": "***"}}

    def test_masks_key_in_list_of_dicts(self) -> None:
        result = mask_args(
            {"path": "/f", "edits": [{"find": "a", "content": "secret"}]},
            ["content"],
        )
        assert result == {"path": "/f", "edits": [{"find": "a", "content": "***"}]}

    def test_masks_same_key_at_multiple_depths(self) -> None:
        tree = {
            "secret": "d1",
            "level": {"secret": "d2"},
            "items": [{"secret": "d3"}, {"other": "d4"}],
        }
        result = mask_args(tree, ["secret"])
        assert result == {
            "secret": "***",
            "level": {"secret": "***"},
            "items": [{"secret": "***"}, {"other": "d4"}],
        }

    def test_masks_non_string_value_at_depth(self) -> None:
        result = mask_args({"a": {"secret": 42}}, ["secret"])
        assert result == {"a": {"secret": "***"}}

    def test_empty_containers_pass_through_as_new_containers(self) -> None:
        result = mask_args({"a": {}, "b": []}, ["secret"])
        assert result == {"a": {}, "b": []}

    def test_input_args_unchanged_after_masking(self) -> None:
        args = {"a": {"secret": "x"}, "list": [{"secret": "y"}]}
        snapshot = repr(args)
        mask_args(args, ["secret"])
        assert repr(args) == snapshot


class TestMaskArgsContentScrub:
    """Content-pattern scrub in mask_args' string branch (maskargs001 REQ-001/REQ-002)."""

    def test_scrubs_secret_in_free_form_string(self) -> None:
        result = mask_args({"command": "export API_KEY=abcd1234 && run"}, [])
        assert "abcd1234" not in result["command"]

    def test_scrubs_at_depth(self) -> None:
        args = {
            "headers": {"Authorization": "Bearer abc12345678"},
            "items": [{"note": "token=xyz789"}],
        }
        dumped = repr(mask_args(args, []))
        assert "abc12345678" not in dumped
        assert "xyz789" not in dumped

    def test_key_based_masking_takes_precedence(self) -> None:
        args = {"token": "abc12345678", "note": "token=abc12345678"}
        result = mask_args(args, ["token"])
        assert result["token"] == "***"
        assert "abc12345678" not in result["note"]

    def test_non_string_values_untouched(self) -> None:
        args = {"count": 42, "flag": True, "missing": None}
        assert mask_args(args, []) == args

    def test_input_not_mutated(self) -> None:
        args = {
            "command": "export API_KEY=abcd1234",
            "nested": {"note": "token=xyz789"},
        }
        snapshot = deepcopy(args)
        mask_args(args, [])
        assert args == snapshot

    def test_idempotent(self) -> None:
        args = {
            "command": "export API_KEY=abcd1234 && run",
            "note": "Bearer abc12345678",
        }
        once = mask_args(args, [])
        assert mask_args(once, []) == once

    def test_no_secret_string_unchanged(self) -> None:
        args = {"path": "/tmp/f", "message": "the quick brown fox"}
        assert mask_args(args, []) == args

    def test_large_string_terminates(self) -> None:
        args = {"payload": "x" * 100_000}
        assert mask_args(args, [])["payload"] == args["payload"]


class TestBuildPreview:
    def test_write_file_with_path_and_content(self) -> None:
        preview = build_preview(
            "write_file", {"path": "/tmp/a.txt", "content": "hello"}
        )
        assert "/tmp/a.txt" in preview
        assert "hello" in preview

    def test_edit_file_with_file_path_key(self) -> None:
        preview = build_preview(
            "edit_file", {"file_path": "/tmp/b.py", "new_content": "print(1)"}
        )
        assert "/tmp/b.py" in preview
        assert "print(1)" in preview

    def test_delete_file_path_only(self) -> None:
        preview = build_preview("delete_file", {"path": "/tmp/x"})
        assert "/tmp/x" in preview

    def test_delete_directory_with_directory_path(self) -> None:
        preview = build_preview("delete_directory", {"directory_path": "/tmp/dir"})
        assert "/tmp/dir" in preview

    def test_create_directory_with_path(self) -> None:
        preview = build_preview("create_directory", {"path": "/tmp/new"})
        assert "/tmp/new" in preview

    def test_move_file_source_to_destination(self) -> None:
        preview = build_preview("move_file", {"source": "/a", "destination": "/b"})
        assert "/a" in preview
        assert "/b" in preview
        assert "\u2192" in preview

    def test_shell_run_shows_the_normalized_vector(self) -> None:
        preview = build_preview("shell_run", {"argv": ["ls", "-la"]})
        assert preview == "ls -la"

    def test_shell_run_shows_unknown_for_an_unvalidated_vector(self) -> None:
        assert build_preview("shell_run", {}) == "?"
        assert build_preview("shell_run", {"argv": "ls -la"}) == "?"
        assert build_preview("shell_run", {"argv": []}) == "?"

    def test_github_tool_shows_repo(self) -> None:
        preview = build_preview(
            "github_create_issue",
            {"owner": "myorg", "repo": "myrepo", "title": "Bug"},
        )
        assert "myorg/myrepo" in preview

    def test_unknown_tool_falls_back_to_json(self) -> None:
        preview = build_preview("read_text_file", {"path": "/tmp/x"})
        assert "path" in preview
        assert "/tmp/x" in preview

    def test_content_truncated_at_200_chars(self) -> None:
        long_content = "x" * 500
        preview = build_preview(
            "write_file", {"path": "/tmp/f", "content": long_content}
        )
        assert "x" * 500 not in preview

    def test_missing_path_falls_back_to_question_mark(self) -> None:
        preview = build_preview("write_file", {})
        assert "?" in preview

    def test_github_tool_missing_owner_repo(self) -> None:
        preview = build_preview("github_push_files", {})
        assert "?" in preview

    def test_git_checkout_with_repo_and_branch(self) -> None:
        preview = build_preview(
            "git_checkout",
            {"repo_path": "https://github.com/example/repo", "branch": "main"},
        )
        assert "git@" in preview
        assert "https://github.com/example/repo" in preview
        assert "branch=main" in preview
        assert "json" not in preview.lower() or '"repo_path"' not in preview

    def test_git_push_with_repo_and_remote(self) -> None:
        preview = build_preview(
            "git_push",
            {"repo_path": "https://github.com/example/repo", "remote": "origin"},
        )
        assert "git@" in preview
        assert "https://github.com/example/repo" in preview
        assert "remote=origin" in preview

    def test_git_log_with_repo_only(self) -> None:
        preview = build_preview(
            "git_log",
            {"repo_path": "https://github.com/example/repo"},
        )
        assert "git@" in preview
        assert "https://github.com/example/repo" in preview
        assert "branch=" not in preview
        assert "remote=" not in preview

    def test_git_tool_missing_repo_path_shows_placeholder(self) -> None:
        preview = build_preview("git_checkout", {})
        assert "?" in preview

    def test_index_paths_shows_common_root_and_sample(self) -> None:
        preview = build_preview(
            "index_paths",
            {"paths": ["/docs/a/one.md", "/docs/a/two.md", "/docs/b/three.md"]},
        )
        assert "common_root=/docs" in preview
        assert "paths=3" in preview
        assert "one.md" in preview
        assert "three.md" in preview
        assert '"paths"' not in preview

    def test_refresh_index_uses_the_same_preview_branch(self) -> None:
        preview = build_preview(
            "refresh_index", {"paths": ["/docs/a.md", "/docs/b.md"]}
        )
        assert "common_root=/docs" in preview
        assert "paths=2" in preview

    def test_index_paths_sample_is_bounded_by_the_representative_limit(self) -> None:
        paths = [f"/docs/{i}.md" for i in range(1, 13)]
        preview = build_preview("index_paths", {"paths": paths})
        assert "paths=12" in preview
        assert "/docs/10.md" in preview
        assert "/docs/11.md" not in preview

    def test_index_paths_skips_non_string_path_elements(self) -> None:
        preview = build_preview("index_paths", {"paths": ["/docs/a.md", 7, None]})
        assert "common_root=/docs" in preview
        assert "paths=1" in preview

    def test_index_paths_mixed_absolute_and_relative_paths_show_no_root(self) -> None:
        preview = build_preview("index_paths", {"paths": ["/docs/a.md", "b.md"]})
        assert "common_root=?" in preview
        assert "paths=2" in preview

    def test_index_paths_missing_argument_shows_placeholder(self) -> None:
        assert build_preview("index_paths", {}) == "?"
        assert build_preview("index_paths", {"paths": [{"name": "a.md"}]}) == "?"

    def test_index_paths_large_path_list_stays_within_the_display_ceiling(self) -> None:
        paths = [f"/docs/{'x' * 60}/{i}.md" for i in range(50)]
        preview = build_preview("index_paths", {"paths": paths})
        assert len(preview) <= 300
        assert "paths=50" in preview
        assert "/docs/49.md" not in preview

    def test_index_paths_shows_masked_values_as_they_arrive(self) -> None:
        masked = mask_args({"paths": ["/docs/a.md"]}, ["paths"])
        preview = build_preview("index_paths", masked)
        assert masked["paths"] == "***"
        assert "common_root=***" in preview
        masked_secret = mask_args(
            {"paths": ["/docs/a.md"], "token": "s3cret"}, ["token"]
        )
        preview = build_preview("index_paths", masked_secret)
        assert "s3cret" not in preview
        assert "common_root=/docs" in preview


class TestTurnLimitHint:
    def test_turn_limit_hint_multi_line_reports_chars_and_lines(self) -> None:
        hint = turn_limit_hint(omitted_chars=1234, omitted_lines=42, limit=4000)
        assert "1234 chars" in hint
        assert "42 lines" in hint
        assert "4000 chars" in hint

    def test_turn_limit_hint_single_line_reports_one_line(self) -> None:
        hint = turn_limit_hint(omitted_chars=10, omitted_lines=1, limit=100)
        assert "10 chars" in hint
        assert "1 lines" in hint
        assert "100 chars" in hint

    def test_turn_limit_hint_zero_length_edge_case(self) -> None:
        hint = turn_limit_hint(omitted_chars=0, omitted_lines=0, limit=4000)
        assert "0 chars" in hint
        assert "0 lines" in hint
        assert "4000 chars" in hint


class TestExecutionFailureText:
    def test_marker_class_and_message_present(self) -> None:
        text = build_execution_failure_text(ValueError("disk full"))
        assert "[Tool execution failed:" in text
        assert "ValueError" in text
        assert "disk full" in text
        assert text.endswith("]")

    def test_empty_message_still_usable(self) -> None:
        text = build_execution_failure_text(RuntimeError())
        assert "[Tool execution failed:" in text
        assert "RuntimeError" in text
        assert text.endswith("]")


class TestBuildGithubPreview:
    def test_owner_and_repo_included(self) -> None:
        preview = build_github_preview(
            {"owner": "myorg", "repo": "myrepo", "branch": "main"}
        )
        assert "myorg/myrepo" in preview

    def test_missing_owner_or_repo_falls_back(self) -> None:
        preview = build_github_preview({"branch": "main"})
        assert "?" in preview

    def test_extra_args_shown_as_json(self) -> None:
        preview = build_github_preview({"owner": "o", "repo": "r", "title": "Fix bug"})
        assert "title" in preview
