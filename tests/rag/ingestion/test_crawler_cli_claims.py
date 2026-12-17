"""tests/rag/ingestion/test_crawler_cli_claims.py

Pins for the crawler CLI claims (crawlrev012): the argparse `--lang` choices agree
with the hint-language constant, the entry-shape rejection fires before the scheme
and language rejections, and each entry message names its origin. Written green
against the current code, before the docstring prose and the entry-shape merge land.

Asserted through sets and message fragments, not literal wording, because no test
pins message text today and the merge changes the config path's wording.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from rag.ingestion.crawler import main
from rag.ingestion.crawler_utils import (
    _VALID_HINT_LANGS,
    parse_target_urls,
    parse_targets_file,
)

# Fragments that identify which rule answered, so the wording can change.
_SHAPE_FRAGMENT = "[url, lang]"
_LANG_FRAGMENT = "unsupported lang"
BAD_SCHEME_URL = "ftp://example.com/x"
BAD_LANG = "zh"
# An entry that is bad on both counts, so the first rule to answer is the one pinned.
BOTH_BAD_ENTRY = [BAD_SCHEME_URL, BAD_LANG]


def _lang_choice_tokens(help_text: str) -> set[str]:
    """Return the language tokens the parser lists for --lang."""
    line = next(line for line in help_text.splitlines() if "--lang" in line)
    group = re.search(r"\{([^}]*)\}", line)
    assert group is not None, f"no choices group for --lang in {line!r}"
    return {token for token in group.group(1).split(",") if token}


def _shape_message(message: str) -> str:
    """Return the message, asserting it came from the shape rule."""
    assert _SHAPE_FRAGMENT in message, f"shape rule did not answer first: {message}"
    return message


@pytest.fixture
def parse_entry(
    request: pytest.FixtureRequest, tmp_path: Path
) -> Callable[[list], str]:
    """Parse one entry through the named source and return the ValueError message."""
    source = request.param

    def parse(entries: list) -> str:
        try:
            if source == "config":
                parse_target_urls(entries)
            else:
                targets_file = tmp_path / "targets.toml"
                targets_file.write_text(f"target_urls = {entries!r}", encoding="utf-8")
                parse_targets_file(targets_file)
        except ValueError as exc:
            return str(exc)
        raise AssertionError(f"entry {entries!r} was accepted through {source}")

    return parse


def test_help_lang_choices_are_the_hint_language_constant(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The parser's accepted --lang set is the hint-language constant, no other language."""
    monkeypatch.setattr(sys, "argv", ["crawler.py", "--help"])
    with pytest.raises(SystemExit):
        main()
    tokens = _lang_choice_tokens(capsys.readouterr().out)
    assert tokens == set(_VALID_HINT_LANGS)
    assert not tokens - _VALID_HINT_LANGS


@pytest.mark.parametrize("parse_entry", ["config", "targets-file"], indirect=True)
def test_entry_shape_is_rejected_before_scheme_and_lang(
    parse_entry: Callable[[list], str],
) -> None:
    """A malformed entry is refused by the shape rule, not by the scheme or lang rule."""
    length_three_entry = [BAD_SCHEME_URL, BAD_LANG, "extra"]
    bare_string_entry = BAD_SCHEME_URL
    for entries in ([length_three_entry], [bare_string_entry]):
        message = _shape_message(parse_entry(entries))
        assert _LANG_FRAGMENT not in message, (
            f"lang rule answered before shape: {message}"
        )
        assert BAD_SCHEME_URL not in message, (
            f"scheme rule answered before shape: {message}"
        )


@pytest.mark.parametrize("parse_entry", ["config", "targets-file"], indirect=True)
def test_scheme_rejection_answers_before_lang(
    parse_entry: Callable[[list], str],
) -> None:
    """A well-shaped entry that is bad on both counts is refused by the scheme rule."""
    message = parse_entry([BOTH_BAD_ENTRY])
    assert BAD_SCHEME_URL in message, f"the message does not name the URL: {message}"
    assert _LANG_FRAGMENT not in message, (
        f"the lang rule answered before the scheme rule: {message}"
    )


def test_config_path_shape_message_names_the_config_origin() -> None:
    """The config path names target_urls as the entry's origin."""
    with pytest.raises(ValueError) as excinfo:
        parse_target_urls([["https://example.com/", "en", "extra"]])
    assert "target_urls" in str(excinfo.value)


def test_targets_file_shape_message_names_the_entry_origin(tmp_path: Path) -> None:
    """The file path names the numbered entry as the origin."""
    targets_file = tmp_path / "targets.toml"
    targets_file.write_text(
        'target_urls = [["https://example.com/", "en", "extra"]]', encoding="utf-8"
    )
    with pytest.raises(ValueError) as excinfo:
        parse_targets_file(targets_file)
    assert "targets-file entry [0]" in str(excinfo.value)


def test_file_scheme_is_accepted_only_on_the_targets_file_path(tmp_path: Path) -> None:
    """The documented asymmetry: file:// parses through the targets file only."""
    entry = [["file:///path/to/file.py", "en"]]
    targets_file = tmp_path / "targets.toml"
    targets_file.write_text(f"target_urls = {entry!r}", encoding="utf-8")
    assert parse_targets_file(targets_file) == [("file:///path/to/file.py", "en")]
    with pytest.raises(ValueError):
        parse_target_urls(entry)
