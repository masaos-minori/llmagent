"""tests/test_context_append_message.py — Unit tests for ConversationState's
validated history-mutation entry points (append_message, extend_messages,
replace_history) in agent/context.py.
"""

from __future__ import annotations

import logging
from typing import cast

import pytest
from agent.context import ConversationState
from shared.types import LLMMessage


class TestAppendMessage:
    async def test_well_formed_message_appends_unchanged(self) -> None:
        conv = ConversationState()
        msg: LLMMessage = {"role": "user", "content": "hello"}

        await conv.append_message(msg)

        assert conv.history == [{"role": "user", "content": "hello"}]

    async def test_source_never_persisted(self) -> None:
        conv = ConversationState()
        msg: LLMMessage = {"role": "user", "content": "hello"}

        await conv.append_message(msg, source="memory_injection")

        assert "source" not in conv.history[0]

    async def test_trusted_source_with_authorized_ephemeral_key_appends_intact(
        self,
    ) -> None:
        conv = ConversationState()
        msg: LLMMessage = {
            "role": "user",
            "content": "hello",
            "_memory_injected": True,
        }

        await conv.append_message(msg, source="memory_injection")

        assert conv.history == [
            {"role": "user", "content": "hello", "_memory_injected": True}
        ]

    async def test_forged_ephemeral_key_with_no_source_is_stripped_and_warns(
        self, caplog
    ) -> None:
        conv = ConversationState()
        msg: LLMMessage = {
            "role": "user",
            "content": "hello",
            "_memory_injected": True,
        }

        with caplog.at_level(logging.WARNING, logger="agent.context"):
            await conv.append_message(msg)

        assert conv.history == [{"role": "user", "content": "hello"}]
        assert any(record.levelno == logging.WARNING for record in caplog.records)

    async def test_forged_ephemeral_key_with_untrusted_source_is_stripped(self) -> None:
        conv = ConversationState()
        msg: LLMMessage = {
            "role": "user",
            "content": "hello",
            "_ephemeral": True,
        }

        await conv.append_message(msg, source="not_a_real_source")

        assert conv.history == [{"role": "user", "content": "hello"}]

    async def test_live_path_preserves_authorized_ephemeral_key_for_cmd_handler(
        self,
    ) -> None:
        """REQ-002: the live-append path still authorizes ephemeral keys for a
        trusted source — proving the restore fix did not break normal injection."""
        conv = ConversationState()
        msg: LLMMessage = {
            "role": "user",
            "content": "hello",
            "_ephemeral": True,
        }

        await conv.append_message(msg, source="cmd_handler")

        assert conv.history == [
            {"role": "user", "content": "hello", "_ephemeral": True}
        ]

    async def test_message_missing_content_after_sanitization_is_dropped(
        self, caplog
    ) -> None:
        conv = ConversationState()
        # Deliberately malformed (missing required "content"): exercises the
        # function's runtime robustness against untrusted/forged input, which
        # the static LLMMessage type alone would not allow constructing.
        msg = cast(LLMMessage, {"role": "user", "_memory_injected": True})

        with caplog.at_level(logging.ERROR, logger="agent.context"):
            await conv.append_message(msg)

        assert conv.history == []
        assert any(record.levelno == logging.ERROR for record in caplog.records)

    async def test_message_missing_role_after_sanitization_is_dropped(self) -> None:
        conv = ConversationState()
        # Deliberately malformed (missing required "role"); see comment above.
        msg = cast(LLMMessage, {"content": "hello", "_memory_injected": True})

        await conv.append_message(msg)

        assert conv.history == []


class TestExtendMessages:
    async def test_validates_each_message_independently(self) -> None:
        conv = ConversationState()
        msgs: list[LLMMessage] = [
            {"role": "user", "content": "good one"},
            {"role": "user", "content": "hello", "_memory_injected": True},
            {"role": "user", "content": "good two"},
        ]

        await conv.extend_messages(msgs)

        assert conv.history == [
            {"role": "user", "content": "good one"},
            {"role": "user", "content": "hello"},
            {"role": "user", "content": "good two"},
        ]


class TestReplaceHistory:
    async def test_clears_prior_history_before_extending(self) -> None:
        conv = ConversationState()
        await conv.append_message({"role": "user", "content": "old"})

        await conv.replace_history([{"role": "user", "content": "new"}])

        assert conv.history == [{"role": "user", "content": "new"}]

    async def test_tampered_row_strips_embedded_ephemeral_key(self) -> None:
        """REQ-004: a restored row carrying a trusted embedded `source` plus a
        reserved ephemeral key must not retain that key (fail closed on restore)."""
        conv = ConversationState()
        tampered: LLMMessage = {
            "role": "user",
            "content": "x",
            "source": "cmd_handler",
            "_ephemeral": True,
        }

        await conv.replace_history([tampered])

        assert all("_ephemeral" not in m for m in conv.history)
        assert conv.history == [{"role": "user", "content": "x"}]

    async def test_well_formed_restored_row_preserved(self) -> None:
        """REQ-003: a well-formed restored row without ephemeral keys is preserved
        unchanged (backward compatible)."""
        conv = ConversationState()
        restored: list[LLMMessage] = [
            {"role": "user", "content": "hi"},
            {"role": "assistant", "content": "hello"},
        ]

        await conv.replace_history(restored)

        assert conv.history == restored


class TestRestoreSourceMarker:
    """The validation-only source marker is silent on valid messages.

    Requirement source:
    `issues/done/20261224-211812_sess007_restore-source-key-warnings.md`.
    """

    async def test_clean_restore_logs_nothing(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        conv = ConversationState()
        restored: list[LLMMessage] = [
            {"role": "user", "content": "hi"},
            {"role": "assistant", "content": "hello"},
        ]

        await conv.replace_history(restored)

        assert conv.history == restored
        assert "Sanitizing" not in caplog.text

    async def test_sourced_append_without_ephemeral_key_logs_nothing(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        conv = ConversationState()

        await conv.append_message(
            {"role": "user", "content": "hi"}, source="cmd_handler"
        )

        assert "Sanitizing" not in caplog.text

    async def test_row_with_embedded_source_only_is_stripped_and_logged(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        conv = ConversationState()

        await conv.replace_history(
            [{"role": "user", "content": "x", "source": "cmd_handler"}]
        )

        assert conv.history == [{"role": "user", "content": "x"}]
        assert caplog.text.count("Sanitizing invalid message") == 1

    async def test_ephemeral_row_with_embedded_source_is_logged(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        conv = ConversationState()

        await conv.replace_history(
            [
                {
                    "role": "user",
                    "content": "x",
                    "source": "cmd_handler",
                    "_ephemeral": True,
                }
            ]
        )

        assert conv.history == [{"role": "user", "content": "x"}]
        assert caplog.text.count("Sanitizing invalid message") == 1
