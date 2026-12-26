"""tests/mcp_servers/git/test_git_models.py

Characterization tests for scripts/mcp_servers/git/git_models.py.

These tests lock the exact validation behavior of ``GitConfig.from_dict``
(the three type-guard branches were previously uncovered by any test) so a
later refactor of this module can be verified not to change behavior. The
load-time root rules (REQ-001) and the request-model ``extra`` policy
(REQ-004) are asserted through the typed error the load reports, so no case
pins message text.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from mcp_servers.git.errors import GitServiceError
from mcp_servers.git.git_models import (
    RULE_CANONICAL_ROOT,
    RULE_DUPLICATE_ROOT,
    RULE_EXISTING_ROOT,
    RULE_POSITIVE_WINDOW,
    GitConfig,
    GitPullRequest,
    GitPushRequest,
    GitStatusRequest,
)
from pydantic import ValidationError
from shared.config_field_types import ConfigFieldTypeError


class TestAllowedRepoPathsHomeExpansion:
    def test_leading_tilde_is_expanded_to_the_home_directory(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        # Every entry has to exist at load, so the asserted roots are created under the
        # patched HOME rather than pointing at paths that may or may not exist on the host.
        monkeypatch.setenv("HOME", str(tmp_path))
        expanded = tmp_path / "llmagent"
        expanded.mkdir()
        other = tmp_path / "opt-llm"
        other.mkdir()
        cfg = GitConfig.from_dict({"allowed_repo_paths": ["~/llmagent", str(other)]})
        assert cfg.allowed_repo_paths == [str(expanded.resolve()), str(other.resolve())]

    def test_entries_without_tilde_are_stored_as_canonical_values(
        self, tmp_path: Path
    ) -> None:
        root = tmp_path / "repos"
        root.mkdir()
        cfg = GitConfig.from_dict({"allowed_repo_paths": [str(root)]})
        assert cfg.allowed_repo_paths == [str(root.resolve())]

    def test_relative_entry_is_refused_at_load(self) -> None:
        cfg_input = {"allowed_repo_paths": ["rel/path"]}
        with pytest.raises(ConfigFieldTypeError) as excinfo:
            GitConfig.from_dict(cfg_input)
        assert excinfo.value.field_path == "allowed_repo_paths[0]"
        assert excinfo.value.rule == RULE_CANONICAL_ROOT.name
        # The error names the field path and the rule, never the configured value (REQ-005).
        assert "rel/path" not in str(excinfo.value)

    def test_checked_in_configuration_resolves_under_the_current_home(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        import tomllib

        monkeypatch.setenv("HOME", str(tmp_path))
        (tmp_path / "llmagent").mkdir()
        raw = tomllib.loads(
            (
                Path(__file__).resolve().parents[3] / "config" / "git_mcp_server.toml"
            ).read_text(encoding="utf-8")
        )
        cfg = GitConfig.from_dict(raw)
        assert cfg.allowed_repo_paths == [str((tmp_path / "llmagent").resolve())]


class TestGitConfigFromDict:
    def test_valid_dict_populates_all_fields(self, tmp_path: Path) -> None:
        root = tmp_path / "repos"
        root.mkdir()
        cfg = GitConfig.from_dict(
            {
                "allowed_repo_paths": [str(root)],
                "read_only": False,
                "auth_token": "secret",
                "max_log_entries": 100,
            }
        )
        assert cfg.allowed_repo_paths == [str(root.resolve())]
        assert cfg.read_only is False
        assert cfg.auth_token == "secret"
        assert cfg.max_log_entries == 100

    def test_missing_optional_fields_use_defaults(self) -> None:
        cfg = GitConfig.from_dict(
            {"allowed_repo_paths": [], "read_only": True, "max_log_entries": 50}
        )
        assert cfg.auth_token == ""

    def test_allowed_repo_paths_not_a_list_raises(self) -> None:
        with pytest.raises(ValueError, match="'allowed_repo_paths' must be a list"):
            GitConfig.from_dict(
                {
                    "allowed_repo_paths": "not-a-list",
                    "read_only": True,
                    "max_log_entries": 50,
                }
            )

    def test_allowed_repo_paths_missing_uses_default(self) -> None:
        cfg = GitConfig.from_dict({"read_only": True, "max_log_entries": 50})
        assert cfg.allowed_repo_paths == []

    def test_read_only_not_a_bool_raises(self) -> None:
        with pytest.raises(ValueError, match="'read_only' must be a boolean"):
            GitConfig.from_dict(
                {"allowed_repo_paths": [], "read_only": "true", "max_log_entries": 50}
            )

    def test_max_log_entries_not_an_int_raises(self) -> None:
        with pytest.raises(ValueError, match="'max_log_entries' must be an integer"):
            GitConfig.from_dict(
                {"allowed_repo_paths": [], "read_only": True, "max_log_entries": "50"}
            )

    def test_allowed_remote_urls_parsed_from_dict(self) -> None:
        cfg = GitConfig.from_dict(
            {
                "allowed_repo_paths": [],
                "read_only": True,
                "max_log_entries": 50,
                "allowed_remote_urls": ["https://example.com/repo.git"],
            }
        )
        assert cfg.allowed_remote_urls == ["https://example.com/repo.git"]

    def test_allowed_remote_urls_missing_uses_default(self) -> None:
        cfg = GitConfig.from_dict(
            {"allowed_repo_paths": [], "read_only": True, "max_log_entries": 50}
        )
        assert cfg.allowed_remote_urls == []

    def test_removed_audit_log_path_is_rejected_by_name(self) -> None:
        """The removed key is rejected by name; the message never carries its value."""
        with pytest.raises(ConfigFieldTypeError) as excinfo:
            GitConfig.from_dict(
                {
                    "allowed_repo_paths": ["/opt/repos"],
                    "audit_log_path": "/should/not/appear/in/the/message",
                }
            )
        message = str(excinfo.value)
        assert "audit_log_path" in message
        assert "was removed" in message
        assert excinfo.value.rule == "unknown_key"
        assert "/should/not/appear" not in message

    def test_termination_windows_use_the_documented_defaults_when_absent(self) -> None:
        cfg = GitConfig.from_dict({"read_only": True, "max_log_entries": 50})
        assert cfg.termination_grace_seconds == 3.0
        assert cfg.final_wait_seconds == 3.0

    def test_negative_termination_window_is_refused_by_the_positive_rule(self) -> None:
        """Each window is asserted through the typed error and its rule, not message text."""
        with pytest.raises(ConfigFieldTypeError) as excinfo:
            GitConfig.from_dict({"termination_grace_seconds": -1.0})
        assert excinfo.value.field_path == "termination_grace_seconds"
        assert excinfo.value.rule == RULE_POSITIVE_WINDOW.name

    def test_negative_final_wait_window_is_refused_by_the_positive_rule(self) -> None:
        with pytest.raises(ConfigFieldTypeError) as excinfo:
            GitConfig.from_dict({"final_wait_seconds": -1.0})
        assert excinfo.value.field_path == "final_wait_seconds"
        assert excinfo.value.rule == RULE_POSITIVE_WINDOW.name

    def test_zero_window_is_refused_because_a_zero_bound_is_no_wait(self) -> None:
        with pytest.raises(ConfigFieldTypeError) as excinfo:
            GitConfig.from_dict({"final_wait_seconds": 0})
        assert excinfo.value.field_path == "final_wait_seconds"
        assert excinfo.value.rule == RULE_POSITIVE_WINDOW.name


class TestAllowedRepoPathsLoadTimeRules:
    """REQ-001: config load is the single validation point for the root list.

    Each case asserts one rule at the stage that reports it, through the typed error and
    its field path and rule, so the test does not pin message text.
    """

    def test_canonical_existing_entry_is_accepted(self, tmp_path: Path) -> None:
        root = tmp_path / "repos"
        root.mkdir()
        cfg = GitConfig.from_dict({"allowed_repo_paths": [str(root)]})
        assert cfg.allowed_repo_paths == [str(root.resolve())]

    def test_non_canonical_entry_is_refused(self, tmp_path: Path) -> None:
        root = tmp_path / "repos"
        root.mkdir()
        with pytest.raises(ConfigFieldTypeError) as excinfo:
            GitConfig.from_dict({"allowed_repo_paths": [f"{root}/.."]})
        assert excinfo.value.field_path == "allowed_repo_paths[0]"
        assert excinfo.value.rule == RULE_CANONICAL_ROOT.name

    def test_duplicate_entry_is_refused(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setenv("HOME", str(tmp_path))
        root = tmp_path / "repos"
        root.mkdir()
        # The duplicate is detected through the normalization, not through string equality.
        with pytest.raises(ConfigFieldTypeError) as excinfo:
            GitConfig.from_dict({"allowed_repo_paths": ["~/repos", str(root)]})
        assert excinfo.value.field_path == "allowed_repo_paths[1]"
        assert excinfo.value.rule == RULE_DUPLICATE_ROOT.name

    def test_nonexistent_root_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigFieldTypeError) as excinfo:
            GitConfig.from_dict({"allowed_repo_paths": [str(tmp_path / "missing")]})
        assert excinfo.value.field_path == "allowed_repo_paths[0]"
        assert excinfo.value.rule == RULE_EXISTING_ROOT.name

    def test_empty_entry_is_refused_by_the_canonical_rule(self) -> None:
        """An empty entry is refused, but by the canonical rule, not the non-empty rule.

        Normalization runs before the emptiness check, and `normalize_path("")` resolves to the
        current directory, so the `RULE_NON_EMPTY` branch in `GitConfig.from_dict` is unreachable
        for an empty string; the entry is refused as a non-canonical spelling. Recorded as a
        finding in this procedure's Blocker Log rather than changed here (the implementation is
        another row of this Plan).
        """
        with pytest.raises(ConfigFieldTypeError) as excinfo:
            GitConfig.from_dict({"allowed_repo_paths": [""]})
        assert excinfo.value.field_path == "allowed_repo_paths[0]"
        assert excinfo.value.rule == RULE_CANONICAL_ROOT.name

    def test_empty_list_still_denies_all(self) -> None:
        """The deny-all convention is unchanged: an empty list loads and reports no root."""
        cfg = GitConfig.from_dict({"allowed_repo_paths": []})
        assert cfg.allowed_repo_paths == []


class TestRequestModelExtraPolicy:
    """REQ-004: an undeclared argument is a typed argument-validation rejection."""

    def test_undeclared_argument_is_refused(self) -> None:
        with pytest.raises(ValidationError):
            GitStatusRequest(  # type: ignore[call-arg]  # — negative test: the undeclared member is the asserted rejection
                repo_path="/tmp/allowed/repo", unexpected="x"
            )

    def test_declared_argument_is_accepted(self) -> None:
        req = GitStatusRequest(repo_path="/tmp/allowed/repo")
        assert req.repo_path == "/tmp/allowed/repo"

    def test_git_pull_rejects_dry_run(self) -> None:
        """git_pull has no preview mode, so `dry_run` is an undeclared argument."""
        with pytest.raises(ValidationError):
            GitPullRequest(  # type: ignore[call-arg]  # — negative test: the undeclared dry_run member is the asserted rejection
                repo_path="/tmp/allowed/repo",
                remote="origin",
                branch="main",
                dry_run=True,
            )


class TestGitConfigDefaults:
    def test_default_construction(self) -> None:
        cfg = GitConfig()
        assert cfg.allowed_repo_paths == []
        assert cfg.read_only is True
        assert cfg.auth_token == ""
        assert cfg.max_log_entries == 50
        assert cfg.termination_grace_seconds == 3.0
        assert cfg.final_wait_seconds == 3.0


class TestGitConfigLoad:
    def test_load_reads_protected_branches_from_shipped_config(self) -> None:
        cfg = GitConfig.load()
        assert cfg.protected_branches == ["main", "master", "release"]

    def test_load_reads_allowed_remote_urls_from_shipped_config(self) -> None:
        cfg = GitConfig.load()
        assert cfg.allowed_remote_urls == []

    def test_load_reads_both_windows_from_shipped_config(self) -> None:
        cfg = GitConfig.load()
        assert cfg.termination_grace_seconds == 3.0
        assert cfg.final_wait_seconds == 3.0

    @staticmethod
    def _patch_loader(monkeypatch: pytest.MonkeyPatch, raw: dict) -> None:
        """Replace the module-level ConfigLoader so load() sees a fixed dict."""

        class _FakeLoader:
            def load(self, name: str) -> dict:
                return raw

        monkeypatch.setattr("mcp_servers.git.git_models.ConfigLoader", _FakeLoader)

    def test_load_rejects_empty_protected_branches(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._patch_loader(monkeypatch, {"protected_branches": []})
        with pytest.raises(ValueError, match="protected_branches"):
            GitConfig.load()

    def test_load_rejects_absent_protected_branches(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._patch_loader(monkeypatch, {})
        with pytest.raises(ValueError, match="protected_branches"):
            GitConfig.load()

    def test_load_accepts_non_empty_protected_branches(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._patch_loader(monkeypatch, {"protected_branches": ["main"]})
        cfg = GitConfig.load()
        assert cfg.protected_branches == ["main"]


class TestGitServiceError:
    def test_is_a_runtime_error(self) -> None:
        err = GitServiceError("boom")
        assert isinstance(err, RuntimeError)
        assert str(err) == "boom"


class TestWriteRequestBranchRequired:
    """REQ-004: git_pull/git_push require a non-empty branch (mirrors the JSON
    schema in git_tools.py, which lists ``branch`` in ``required`` with no
    default)."""

    def test_git_pull_requires_branch(self) -> None:
        with pytest.raises(ValidationError):
            GitPullRequest(  # type: ignore[call-arg]  # — negative test: the required branch member is deliberately absent
                repo_path="/tmp/allowed/repo", remote="origin"
            )

    def test_git_push_requires_branch(self) -> None:
        with pytest.raises(ValidationError):
            GitPushRequest(  # type: ignore[call-arg]  # — negative test: the required branch member is deliberately absent
                repo_path="/tmp/allowed/repo", remote="origin"
            )

    def test_git_pull_accepts_explicit_branch(self) -> None:
        req = GitPullRequest(
            repo_path="/tmp/allowed/repo", remote="origin", branch="develop"
        )
        assert req.branch == "develop"

    def test_git_push_accepts_explicit_branch(self) -> None:
        req = GitPushRequest(
            repo_path="/tmp/allowed/repo", remote="origin", branch="develop"
        )
        assert req.branch == "develop"
