"""
tests/mcp_servers/test_llm_endpoint_agreement.py
Resolved-value agreement between the two shipped configs' LLM endpoints:
`config/rag_pipeline_mcp_server.toml` and `config/agent.toml` must resolve to the same base URL,
so a solo host migration of either file fails in CI (REQ-002, AC-2).

The comparison runs each file's top-level `llm_url` through `resolve_env_ref` first, so a future
`${ENV:...}` value on either side stays comparable. Drift behavior is proven from fixture copies,
never by editing the shipped files inside a test, and the shared assertion helper embeds both
file paths and both resolved values in its failure message, so a CI failure names the drifted
file.

Source issue: issues/20261220-094200_ragcfg001_rag-pipeline-llm-host.md.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest
from shared.config_utils import resolve_env_ref

pytestmark = pytest.mark.contract

_CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"

_RAG_CFG = _CONFIG_DIR / "rag_pipeline_mcp_server.toml"
_AGENT_CFG = _CONFIG_DIR / "agent.toml"


def _read_llm_url(path: Path) -> str:
    """Read one shipped config's top-level llm_url at test time, not at module import."""
    with path.open("rb") as handle:
        data = tomllib.load(handle)
    return str(data["llm_url"])


def _assert_llm_urls_agree(
    left_path: Path, left_value: str, right_path: Path, right_value: str
) -> None:
    """Assert equality with a message naming both files and both resolved values (AC-2)."""
    assert left_value == right_value, (
        f"LLM endpoint drift: {left_path} resolves to {left_value!r} but "
        f"{right_path} resolves to {right_value!r}; the two shipped configs must "
        "resolve to the same LLM base URL."
    )


class TestShippedConfigs:
    def test_shipped_llm_urls_agree(self) -> None:
        """The shipped pair resolves equal; the helper's message names both shipped files."""
        left = resolve_env_ref(_read_llm_url(_RAG_CFG))
        right = resolve_env_ref(_read_llm_url(_AGENT_CFG))
        _assert_llm_urls_agree(_RAG_CFG, left, _AGENT_CFG, right)


class TestEnvironmentIndirection:
    def test_environment_indirection_values_agree(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A literal on one side and a ${ENV:...} reference on the other compare equal."""
        monkeypatch.setenv("RAGCFG001_TEST_LLM", "http://llm.test:8080")
        left_path = tmp_path / "literal.toml"
        right_path = tmp_path / "indirected.toml"
        left_path.write_text('llm_url = "http://llm.test:8080"\n', encoding="utf-8")
        right_path.write_text(
            'llm_url = "${ENV:RAGCFG001_TEST_LLM}"\n', encoding="utf-8"
        )

        left = resolve_env_ref(_read_llm_url(left_path))
        right = resolve_env_ref(_read_llm_url(right_path))
        _assert_llm_urls_agree(left_path, left, right_path, right)

    def test_unset_environment_variable_raises(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """resolve_env_ref names the unset variable in its ValueError, as the shared helper does."""
        monkeypatch.delenv("RAGCFG001_TEST_UNSET", raising=False)
        with pytest.raises(ValueError, match="RAGCFG001_TEST_UNSET"):
            resolve_env_ref("${ENV:RAGCFG001_TEST_UNSET}")


class TestDriftMessage:
    def test_drift_failure_names_both_files(self, tmp_path: Path) -> None:
        """The AssertionError text carries both fixture paths and both values (AC-2 message shape)."""
        left_path = tmp_path / "rag.toml"
        right_path = tmp_path / "agent.toml"
        left_path.write_text('llm_url = "http://old.test:8080"\n', encoding="utf-8")
        right_path.write_text('llm_url = "http://new.test:8080"\n', encoding="utf-8")

        with pytest.raises(AssertionError) as excinfo:
            _assert_llm_urls_agree(
                left_path,
                resolve_env_ref(_read_llm_url(left_path)),
                right_path,
                resolve_env_ref(_read_llm_url(right_path)),
            )
        message = str(excinfo.value)
        assert str(left_path) in message
        assert str(right_path) in message
        assert "http://old.test:8080" in message
        assert "http://new.test:8080" in message
