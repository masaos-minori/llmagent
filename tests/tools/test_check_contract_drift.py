"""tests/tools/test_check_contract_drift.py

Fixture-based unit tests for tools/check_contract_drift.py (Plan ragrem010,
REQ-008): each sub-check gets a passing fixture tree and a drifting fixture
tree, and every drift finding must name the mismatched key and both source
files. Fixture trees reuse the real mapping shapes with repo-relative paths
replaced on the checker module via monkeypatch, so the checker logic itself is
what the fixtures exercise.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from tools._contract_manifests import (
    TOOL_REGISTRY_SOURCES,
    ArtifactContractPair,
    ConfigDtoContract,
    ToolRegistrySource,
)
from tools.check_contract_drift import (
    ROOT_DIR,
    Issue,
    _artifact_key_drift,
    _config_dto_drift,
    _tool_registry_drift,
    main,
)


def _write(root: Path, rel: str, text: str) -> Path:
    """Create parent directories and write fixture *text* at root/rel."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# ── sub-check 1: tool registry ───────────────────────────────────────────────

_DEMO_SOURCE = ToolRegistrySource(
    server="demo",
    catalog="config/tool_catalog.toml",
    tool_list_file="scripts/mcp_servers/demo/demo_tools.py",
)

_DEMO_TOOLS = """TOOL_LIST = [
    {"name": "demo_a", "description": "first demo tool"},
    {"name": "demo_b", "description": "second demo tool"},
]
"""


class TestToolRegistrySubCheck:
    def _fixture(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, owned: str
    ) -> None:
        _write(
            tmp_path,
            "config/tool_catalog.toml",
            f"[server.demo]\nowned_tools = [{owned}]\n",
        )
        _write(tmp_path, "scripts/mcp_servers/demo/demo_tools.py", _DEMO_TOOLS)
        monkeypatch.setitem(TOOL_REGISTRY_SOURCES, "demo", _DEMO_SOURCE)

    def test_matching_registry_reports_no_drift(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._fixture(tmp_path, monkeypatch, '"demo_a", "demo_b"')
        assert _tool_registry_drift(tmp_path) == []

    def test_extra_catalog_tool_names_key_and_both_files(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._fixture(tmp_path, monkeypatch, '"demo_a", "demo_b", "demo_ghost"')
        findings = _tool_registry_drift(tmp_path)
        assert len(findings) == 1
        issue = findings[0]
        assert isinstance(issue, Issue)
        assert issue.key == "demo_ghost"
        assert issue.file == "config/tool_catalog.toml"
        assert issue.other_file == "scripts/mcp_servers/demo/demo_tools.py"


# ── sub-check 2: config versus DTO ───────────────────────────────────────────

_DEMO_CONTRACT = ConfigDtoContract(
    config_file="config/demo.toml",
    dto_class="DemoConfig",
    dto_file="scripts/demo/dto.py",
    excluded_keys=frozenset(),
    sections=frozenset(),
)

_DEMO_DTO = """from dataclasses import dataclass


@dataclass
class DemoConfig:
    alpha: int
    beta: str
"""


class TestConfigDtoSubCheck:
    def _fixture(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, config_text: str
    ) -> None:
        _write(tmp_path, "config/demo.toml", config_text)
        _write(tmp_path, "scripts/demo/dto.py", _DEMO_DTO)
        monkeypatch.setattr(
            "tools.check_contract_drift.CONFIG_DTO_CONTRACTS", (_DEMO_CONTRACT,)
        )

    def test_matching_keys_report_no_drift(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._fixture(tmp_path, monkeypatch, 'alpha = 1\nbeta = "x"\n')
        assert _config_dto_drift(tmp_path) == []

    def test_undocumented_key_names_key_and_both_files(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._fixture(tmp_path, monkeypatch, 'alpha = 1\nbeta = "x"\nghost = 2\n')
        findings = _config_dto_drift(tmp_path)
        assert len(findings) == 1
        issue = findings[0]
        assert issue.key == "ghost"
        assert issue.file == "config/demo.toml"
        assert issue.other_file == "scripts/demo/dto.py"


# ── sub-check 3: artifact writer versus reader ───────────────────────────────

_DEMO_PAIR = ArtifactContractPair(
    writer_file="scripts/demo/writer.py",
    writer_symbol="build_payload",
    reader_file="scripts/demo/reader.py",
    reader_symbol="read_payload",
    artifact_type="demo",
)

_DEMO_READER = """ENVELOPE_KEYS = frozenset({"alpha_key"})


def read_payload(data: dict) -> None:
    required_keys = {"beta_key"}
    missing = required_keys - set(data)
    if missing:
        raise ValueError(sorted(missing))
"""


def _writer_source(extra: str) -> str:
    return (
        "def build_payload(url: str) -> dict:\n"
        "    payload = {\n"
        '        "alpha_key": url,\n'
        '        "beta_key": 1,\n'
        f"{extra}"
        "    }\n"
        "    return payload\n"
    )


def _reader_source(extra: str) -> str:
    return (
        'ENVELOPE_KEYS = frozenset({"alpha_key"})\n\n\n'
        "def read_payload(data: dict) -> None:\n"
        f'    required_keys = {{"beta_key"{extra}}}\n'
        "    missing = required_keys - set(data)\n"
        "    if missing:\n"
        "        raise ValueError(sorted(missing))\n"
    )


# Fixture for the imported-TypedDict case: the writer consumes a shared TypedDict.
_SHARED_SOURCE = (
    "from typing import TypedDict\n\n\nclass Meta(TypedDict):\n"
    "    alpha_key: str\n    beta_key: int\n"
)

_SHARED_SOURCE_WITHOUT_BETA = (
    "from typing import TypedDict\n\n\nclass Meta(TypedDict):\n    alpha_key: str\n"
)

_IMPORTER_WRITER_SOURCE = (
    "from demo.shared import Meta\n\n\ndef build_payload(meta: Meta) -> dict:\n"
    "    payload = {**meta}\n    return payload\n"
)


class TestArtifactPairSubCheck:
    def _fixture(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        writer_extra: str,
        reader_extra: str,
    ) -> None:
        _write(tmp_path, "scripts/demo/writer.py", _writer_source(writer_extra))
        _write(tmp_path, "scripts/demo/reader.py", _reader_source(reader_extra))
        monkeypatch.setattr(
            "tools.check_contract_drift.ARTIFACT_CONTRACT_PAIRS", (_DEMO_PAIR,)
        )

    def test_matching_key_sets_report_no_drift(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._fixture(tmp_path, monkeypatch, "", "")
        assert _artifact_key_drift(tmp_path) == []

    def test_written_but_unread_key_names_both_files(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._fixture(tmp_path, monkeypatch, '        "ghost_key": 2,\n', "")
        findings = _artifact_key_drift(tmp_path)
        assert len(findings) == 1
        issue = findings[0]
        assert issue.key == "ghost_key"
        assert issue.file == "scripts/demo/writer.py"
        assert issue.other_file == "scripts/demo/reader.py"

    def test_read_but_unwritten_key_names_both_files(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._fixture(tmp_path, monkeypatch, "", ', "orphan_key"')
        findings = _artifact_key_drift(tmp_path)
        assert len(findings) == 1
        issue = findings[0]
        assert issue.key == "orphan_key"
        assert issue.file == "scripts/demo/reader.py"
        assert issue.other_file == "scripts/demo/writer.py"

    def test_imported_typed_dict_resolves_the_spread(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A writer that imports its TypedDict from another module still resolves {**meta}."""
        _write(tmp_path, "scripts/demo/shared.py", _SHARED_SOURCE)
        _write(tmp_path, "scripts/demo/writer.py", _IMPORTER_WRITER_SOURCE)
        _write(tmp_path, "scripts/demo/reader.py", _reader_source(""))
        monkeypatch.setattr(
            "tools.check_contract_drift.ARTIFACT_CONTRACT_PAIRS", (_DEMO_PAIR,)
        )
        assert _artifact_key_drift(tmp_path) == []

    def test_imported_typed_dict_missing_a_key_names_both_files(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _write(tmp_path, "scripts/demo/shared.py", _SHARED_SOURCE_WITHOUT_BETA)
        _write(tmp_path, "scripts/demo/writer.py", _IMPORTER_WRITER_SOURCE)
        _write(tmp_path, "scripts/demo/reader.py", _reader_source(""))
        monkeypatch.setattr(
            "tools.check_contract_drift.ARTIFACT_CONTRACT_PAIRS", (_DEMO_PAIR,)
        )
        findings = _artifact_key_drift(tmp_path)
        assert len(findings) == 1
        issue = findings[0]
        assert issue.key == "beta_key"
        assert issue.file == "scripts/demo/reader.py"
        assert issue.other_file == "scripts/demo/writer.py"


# ── mapping completeness (row 22 contract) ───────────────────────────────────


def test_mapping_covers_every_catalog_server_key() -> None:
    catalog = tomllib.loads((ROOT_DIR / "config/tool_catalog.toml").read_text("utf-8"))
    servers = set(catalog["server"])
    assert servers <= set(TOOL_REGISTRY_SOURCES)


def test_mapping_paths_exist() -> None:
    rels = {source.tool_list_file for source in TOOL_REGISTRY_SOURCES.values()}
    for contract in _all_contracts():
        rels.update((contract.config_file, contract.dto_file))
    for pair in _all_pairs():
        rels.update((pair.writer_file, pair.reader_file))
    missing = [rel for rel in sorted(rels) if not (ROOT_DIR / rel).exists()]
    assert missing == []


def _all_contracts():  # read the mapping module's live containers, not the checker's copy
    from tools import _contract_manifests

    return _contract_manifests.CONFIG_DTO_CONTRACTS


def _all_pairs():
    from tools import _contract_manifests

    return _contract_manifests.ARTIFACT_CONTRACT_PAIRS


# ── main() exit codes ─────────────────────────────────────────────────────────


def test_main_returns_1_for_drifting_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(
        tmp_path,
        "config/tool_catalog.toml",
        '[server.demo]\nowned_tools = ["demo_a", "demo_ghost"]\n',
    )
    _write(tmp_path, "scripts/mcp_servers/demo/demo_tools.py", _DEMO_TOOLS)
    monkeypatch.setitem(TOOL_REGISTRY_SOURCES, "demo", _DEMO_SOURCE)
    monkeypatch.setattr("tools.check_contract_drift.CONFIG_DTO_CONTRACTS", ())
    monkeypatch.setattr("tools.check_contract_drift.ARTIFACT_CONTRACT_PAIRS", ())
    assert main(["--root", str(tmp_path)]) == 1
    assert "demo_ghost" in capsys.readouterr().out


def test_main_returns_0_for_live_repository() -> None:
    assert main(["--root", str(ROOT_DIR)]) == 0
