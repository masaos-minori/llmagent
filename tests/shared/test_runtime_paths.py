"""Tests for scripts/shared/runtime_paths.py resolvers.

Covers the config-dir resolver (REQ-001), the Sudachi-dict resolver
(REQ-003), and the registry-dir resolver: explicit override wins, env-set paths
must exist (fail-fast with a message naming the path), the uncompiled
repository-root fallback, the compiled-adjacent branch, and the Sudachi
``"core"`` literal vs compiled default.
"""

import json
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
import shared.runtime_paths as rp
import sudachipy
from shared.runtime_paths import (
    resolve_config_dir,
    resolve_registry_dir,
    resolve_sudachi_dict_path,
)
from sudachipy import Dictionary
from sudachipy.sudachipy import build_system_dic


@pytest.fixture(autouse=True)
def _isolate_resolver_state(monkeypatch) -> Iterator[None]:
    """Each test starts with no ``__compiled__`` marker and no resolver env var."""
    rp.__dict__.pop("__compiled__", None)
    monkeypatch.delenv("LLMAGENT_CONFIG_DIR", raising=False)
    monkeypatch.delenv("LLMAGENT_REGISTRY_DIR", raising=False)
    monkeypatch.delenv("LLMAGENT_SUDACHI_DICT", raising=False)
    yield
    rp.__dict__.pop("__compiled__", None)


class TestResolveConfigDir:
    def test_explicit_arg_wins(self) -> None:
        target = Path("/tmp/any-config")
        assert resolve_config_dir(target) == target

    def test_explicit_arg_accepts_string(self) -> None:
        assert resolve_config_dir("/tmp/any-config") == Path("/tmp/any-config")

    def test_env_existing_dir_is_used(self, monkeypatch, tmp_path) -> None:
        monkeypatch.setenv("LLMAGENT_CONFIG_DIR", str(tmp_path))
        result = resolve_config_dir()
        assert result == tmp_path
        assert isinstance(result, Path)

    def test_env_missing_dir_raises_naming_path(self, monkeypatch, tmp_path) -> None:
        missing = tmp_path / "does-not-exist"
        monkeypatch.setenv("LLMAGENT_CONFIG_DIR", str(missing))
        with pytest.raises(FileNotFoundError) as exc_info:
            resolve_config_dir()
        assert str(missing) in str(exc_info.value)

    def test_uncompiled_falls_back_to_repo_root(self) -> None:
        result = resolve_config_dir()
        assert result == rp._REPO_ROOT_CONFIG

    def test_compiled_uses_adjacent_config_root(self, monkeypatch, tmp_path) -> None:
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        bin_path = bin_dir / "agent"
        monkeypatch.setattr(sys, "argv", [str(bin_path)])
        # _COMPILED_CONFIG_ROOT is computed at import from sys.argv[0]; point it at
        # the synthetic install root so the compiled-adjacent branch resolves to it.
        monkeypatch.setattr(
            rp,
            "_COMPILED_CONFIG_ROOT",
            Path(str(bin_path)).resolve().parent.parent / "config",
        )
        rp.__dict__["__compiled__"] = True
        result = resolve_config_dir()
        assert result == rp._COMPILED_CONFIG_ROOT
        assert result.name == "config"


class TestResolveRegistryDir:
    def test_explicit_arg_wins(self) -> None:
        target = Path("/tmp/any-registry")
        assert resolve_registry_dir(target) == target

    def test_env_existing_dir_is_used(self, monkeypatch, tmp_path) -> None:
        monkeypatch.setenv("LLMAGENT_REGISTRY_DIR", str(tmp_path))
        result = resolve_registry_dir()
        assert result == tmp_path
        assert isinstance(result, Path)

    def test_env_missing_dir_raises_naming_path(self, monkeypatch, tmp_path) -> None:
        missing = tmp_path / "does-not-exist"
        monkeypatch.setenv("LLMAGENT_REGISTRY_DIR", str(missing))
        with pytest.raises(FileNotFoundError) as exc_info:
            resolve_registry_dir()
        assert str(missing) in str(exc_info.value)

    def test_uncompiled_falls_back_to_repo_root(self) -> None:
        result = resolve_registry_dir()
        assert result == rp._REPO_ROOT_REGISTRY

    def test_registry_argument_beats_environment(self, monkeypatch, tmp_path) -> None:
        arg_dir = tmp_path / "arg-registry"
        env_dir = tmp_path / "env-registry"
        env_dir.mkdir()
        monkeypatch.setenv("LLMAGENT_REGISTRY_DIR", str(env_dir))
        result = resolve_registry_dir(arg_dir)
        assert result == arg_dir

    def test_compiled_uses_adjacent_registry_root(self, monkeypatch, tmp_path) -> None:
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        bin_path = bin_dir / "agent"
        monkeypatch.setattr(sys, "argv", [str(bin_path)])
        # _COMPILED_REGISTRY_ROOT is computed at import from sys.argv[0]; point it
        # at the synthetic install root so the compiled-adjacent branch resolves to it.
        monkeypatch.setattr(
            rp,
            "_COMPILED_REGISTRY_ROOT",
            Path(str(bin_path)).resolve().parent.parent / "registry",
        )
        rp.__dict__["__compiled__"] = True
        result = resolve_registry_dir()
        assert result == rp._COMPILED_REGISTRY_ROOT
        assert result.name == "registry"


# Mini-dictionary fixture for the sudachipy-acceptance tests (REQ-004/REQ-005).
# Shape verified against the installed sudachipy 0.6.11 and the upstream v0.6.11
# test resources: headerless 19-column lexicon rows and a ``10 10`` cost matrix.
_MINI_DICT_MATRIX = (
    "10 10\n" + "\n".join(f"{i} {j} 0" for i in range(10) for j in range(10)) + "\n"
)
_MINI_DICT_LEXICON = (
    "\n".join(
        (
            "京都,1,1,8729,京都,名詞,固有名詞,地名,一般,*,*,キョウト,京都,*,A,*,*,*,*",
            "東,1,1,8729,東,名詞,普通名詞,一般,*,*,*,ヒガシ,東,*,A,*,*,*,*",
            "千,1,1,8729,千,名詞,数詞,*,*,*,*,セン,千,*,A,*,*,*,*",
        )
    )
    + "\n"
)


def _build_mini_system_dic(tmp_path: Path) -> Path:
    """Build the mini system.dic and return its path."""
    dic = tmp_path / "system.dic"
    build_system_dic(
        _MINI_DICT_MATRIX.encode(), [_MINI_DICT_LEXICON.encode()], str(dic)
    )
    return dic


def _mini_dict_config_path(tmp_path: Path) -> Path:
    """sudachi.json replacing MeCabOovPlugin with mini-grammar-id SimpleOovPlugin."""
    resources = Path(sudachipy.__file__).parent / "resources"
    config = {
        "systemDict": None,
        "characterDefinitionFile": str(resources / "char.def"),
        "oovProviderPlugin": [
            {
                "class": "com.worksap.nlp.sudachi.SimpleOovPlugin",
                "oovPOS": ["名詞", "普通名詞", "一般", "*", "*", "*"],
                "leftId": 9,
                "rightId": 9,
                "cost": 0,
            }
        ],
        "pathRewritePlugin": [
            {
                "class": "com.worksap.nlp.sudachi.JoinNumericPlugin",
                "enableNormalize": True,
            }
        ],
    }
    config_path = tmp_path / "sudachi.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False))
    return config_path


class TestResolveSudachiDictPath:
    def test_env_existing_file_is_used(self, monkeypatch, tmp_path) -> None:
        dic = tmp_path / "system.dic"
        dic.write_text("x")
        monkeypatch.setenv("LLMAGENT_SUDACHI_DICT", str(dic))
        result = resolve_sudachi_dict_path()
        assert result == str(dic)
        assert isinstance(result, str)

    def test_env_missing_file_raises_naming_path(self, monkeypatch, tmp_path) -> None:
        missing = tmp_path / "missing.dic"
        monkeypatch.setenv("LLMAGENT_SUDACHI_DICT", str(missing))
        with pytest.raises(FileNotFoundError) as exc_info:
            resolve_sudachi_dict_path()
        assert str(missing) in str(exc_info.value)

    def test_unset_uncompiled_returns_core_literal(self) -> None:
        assert resolve_sudachi_dict_path() == "core"

    def test_compiled_returns_default_when_exists(self, monkeypatch, tmp_path) -> None:
        dic = tmp_path / "system.dic"
        dic.write_text("x")
        monkeypatch.setattr(rp, "_COMPILED_SUDACHI_DICT", str(dic))
        rp.__dict__["__compiled__"] = True
        assert resolve_sudachi_dict_path() == str(dic)

    def test_compiled_raises_when_default_missing(self, monkeypatch, tmp_path) -> None:
        missing = tmp_path / "missing.dic"
        monkeypatch.setattr(rp, "_COMPILED_SUDACHI_DICT", str(missing))
        rp.__dict__["__compiled__"] = True
        with pytest.raises(FileNotFoundError):
            resolve_sudachi_dict_path()

    def test_dict_path_argument_wins(self, tmp_path) -> None:
        dic = tmp_path / "custom.dic"
        dic.write_text("x")
        result = resolve_sudachi_dict_path(dict_path=str(dic))
        assert result == str(dic)
        assert isinstance(result, str)

    def test_dict_path_argument_beats_environment(self, monkeypatch, tmp_path) -> None:
        arg_file = tmp_path / "arg.dic"
        arg_file.write_text("x")
        env_file = tmp_path / "env.dic"
        env_file.write_text("y")
        monkeypatch.setenv("LLMAGENT_SUDACHI_DICT", str(env_file))
        result = resolve_sudachi_dict_path(dict_path=str(arg_file))
        assert result == str(arg_file)

    def test_compiled_branch_dictionary_loads_through_sudachipy(
        self, monkeypatch, tmp_path
    ) -> None:
        """Compiled-branch regression (REQ-004): the resolved str loads via sudachipy.

        The explicit config is required: the default sudachi.json uses
        MeCabOovPlugin, which demands full-grammar ids a 10x10 mini dictionary
        cannot provide (verified failure: "max grammar left_id is 10, was 5968");
        production's full system.dic satisfies it. SimpleOovPlugin with ids inside
        the mini grammar stands in for the test load.
        """
        dic = _build_mini_system_dic(tmp_path)
        monkeypatch.setattr(rp, "_COMPILED_SUDACHI_DICT", str(dic))
        rp.__dict__["__compiled__"] = True
        value = resolve_sudachi_dict_path()
        assert isinstance(value, str)
        config_path = str(_mini_dict_config_path(tmp_path))
        tokenizer = Dictionary(dict=value, config_path=config_path).create()
        assert [m.surface() for m in tokenizer.tokenize("京都")] == ["京都"]

    def test_sudachipy_rejects_path_dict(self, tmp_path) -> None:
        """Negative control (REQ-005): the installed sudachipy rejects a Path dict."""
        dic = _build_mini_system_dic(tmp_path)
        with pytest.raises(TypeError) as exc_info:
            Dictionary(dict=dic)
        assert "cannot be cast as 'str'" in str(exc_info.value)
