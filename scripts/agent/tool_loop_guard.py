"""scripts/agent/tool_loop_guard.py

Tool-loop guard: duplicate call detection, cycle detection, retry suppression,
and consecutive error limiting.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import logging
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal

import orjson
from shared.json_utils import (
    dumps as json_dumps,
)
from shared.json_utils import (
    now_iso_raw,
)
from shared.tool_executor_helpers import tool_hash_key
from shared.transport_dto import ToolCallResult
from shared.types import LLMMessage, ToolCallFunction
from shared.write_outcome import NO_AUTO_RETRY_OUTCOMES, WriteOutcome

from agent.tool_enums import ToolCallStopReason

if TYPE_CHECKING:
    from agent.context import AgentContext

logger = logging.getLogger(__name__)

# Fires report_effective_state() exactly once per process (see __init__). The guard
# is constructed per turn (llm_turn_executor.py), so a module-level flag — not a
# session-start hook — is the reliable once-per-process mechanism.
_STARTUP_REPORTED: bool = False

# Human-readable descriptions of guard events stored in the diagnostic channel.
DEDUP_HINT = (
    "[System] The same tool was called with identical arguments multiple times."
    " Stop retrying and provide your best answer with the information already available."
)

RETRY_HINT = (
    "[System] A tool call that previously failed is being retried with the same arguments."
    " Stop retrying and provide your best answer with the information already available."
)

NO_AUTO_RETRY_HINT = (
    "[System] A tool call whose write outcome must be resolved by a human is being"
    " repeated with the same arguments. Stop retrying and report the outcome instead."
)

CYCLE_HINT = (
    "[System] A cyclic planning pattern was detected: the same set of tool calls"
    " is being requested repeatedly across multiple rounds. Stop and provide your"
    " best answer with the information already available."
)

STAGNATION_HINT = (
    "[System] Progress stagnation detected: the same subset of tools is being"
    " invoked repeatedly without introducing new capabilities."
    " Stop retrying and provide your best answer with the information already available."
)

GUARD_HINT = (
    "You have made repeated tool calls that were not executed. Please provide your"
    " best answer based on the information already available in this conversation."
    " Do not make any more tool calls."
)

EMPTY_RESULT_REPEAT_HINT = (
    "[System] A tool returned an empty result repeatedly. Stop retrying and"
    " provide your best answer with the information already available."
)

UNAVAILABLE_REPEAT_HINT = (
    "[System] The same MCP server was unavailable repeatedly. Stop selecting its"
    " tools in this turn and provide your best answer with the information already"
    " available."
)


# A round with fewer distinct tools cannot show stagnation.
_MIN_TOOLS_FOR_STAGNATION = 2


@dataclass
class TurnLoopState:
    """Mutable per-turn loop state passed through each inner turn."""

    seen_calls: dict[str, int] = field(default_factory=dict)
    failed_calls: set[str] = field(default_factory=set)
    consecutive_errors: int = 0
    round_fingerprints: list[str] = field(default_factory=list)
    round_tool_names: list[frozenset[str]] = field(default_factory=list)
    _round_tool_names: set[str] | None = field(default=None)


class ToolLoopGuard:
    """Guards the tool-call loop against dedup, cycle, retry, consecutive errors, and progress stagnation.

    One instance exists per LLM turn (created by handle_llm_turn). It owns the
    per-tool empty-result counts in ``_empty_result_counts``, filled by
    ``record_tool_result`` as each tool call produces its result; the other
    per-turn loop state lives in TurnLoopState.
    """

    def __init__(self, ctx: AgentContext, *, defer_hints: bool = False) -> None:
        """Initialize the tool loop guard with the agent context for diagnostic tracking.

        ``defer_hints=True`` defers hint writes to ``flush_guard_hints`` (off-loop SQLite).
        """
        self._ctx = ctx
        self._defer_hints = defer_hints
        self._pending_guard_hints: list[dict[str, object]] = []
        global _STARTUP_REPORTED
        if not _STARTUP_REPORTED:
            _STARTUP_REPORTED = True
            # emit must never propagate a logging failure: an unavailable logger must
            # not fail startup.
            with contextlib.suppress(Exception):
                state = self.report_effective_state()
                if "empty_result_detection=off" in state:
                    logger.warning("%s startup diagnostic: %s", __name__, state)
                else:
                    logger.info("%s startup diagnostic: %s", __name__, state)
        self._empty_result_counts: dict[str, int] = {}
        self._round_fired: bool = False
        self._unavailable_counts: dict[str, int] = {}
        # Call keys whose classified outcome forbids automatic retry
        # (filemcp003 REQ-008), populated by record_no_auto_retry.
        self._no_auto_retry_keys: set[str] = set()

    def report_effective_state(self) -> str:
        """Return a concise summary of the effective on/off state of both guards.

        Reports the resolved (not default) values of the retry-suppression and
        empty-result-repeat guards so their effective protection state is
        observable at startup. Does not change any gating, threshold, or default.
        """
        cfg = self._ctx.cfg.tool
        retry_on = cfg.tool_error_retry_max > 0
        empty_on = cfg.tool_empty_result_max_repeats > 0
        return (
            f"retry_suppression={'on' if retry_on else 'off'}({cfg.tool_error_retry_max}) "
            f"empty_result_detection={'on' if empty_on else 'off'}("
            f"{cfg.tool_empty_result_max_repeats})"
        )

    # ── Diagnostic save helper ────────────────────────────────────────────────

    @staticmethod
    def _save_guard_hint(
        ctx: AgentContext,
        guard_type: str,
        **fields: object,
    ) -> None:
        """Persist guard event to the diagnostic channel."""
        payload = {
            **fields,
            "guard_type": guard_type,
            "timestamp": now_iso_raw(),
        }
        ToolLoopGuard._persist_guard_hint_payload(ctx, payload)

    @staticmethod
    def _persist_guard_hint_payload(
        ctx: AgentContext, payload: dict[str, object]
    ) -> None:
        """Contained persist step for a guard-hint payload."""
        if ctx.diagnostics is None:
            return
        try:
            ctx.diagnostics.save(
                ctx.session.session_id, "guard_hint", json_dumps(payload)
            )
        except Exception:  # noqa: BLE001 — best-effort diagnostic; a refusal or I/O failure must not break the turn
            logger.warning(
                "Failed to persist guard_hint diagnostic for %s (kind=guard_hint)",
                ctx.session.session_id,
                exc_info=True,
            )

    def _record_guard_hint(self, guard_type: str, **fields: object) -> None:
        """Build the event-time payload; queue it (defer on) or persist it now."""
        payload = {
            **fields,
            "guard_type": guard_type,
            "timestamp": now_iso_raw(),
        }
        if self._defer_hints:
            self._pending_guard_hints.append(payload)
            return
        self._persist_guard_hint_payload(self._ctx, payload)

    async def flush_guard_hints(self) -> None:
        """Persist queued hints in recorded order off the loop via ``asyncio.to_thread``.

        A failing save degrades to its contained warning; remaining hints flush.
        """
        if not self._pending_guard_hints:
            return
        payloads = list(self._pending_guard_hints)
        self._pending_guard_hints.clear()
        for payload in payloads:
            await asyncio.to_thread(
                self._persist_guard_hint_payload, self._ctx, payload
            )

    # ── Empty result repeat guard helpers ─────────────────────────────────────

    @staticmethod
    def _is_empty_result(result: object) -> bool:
        """Return True if result is an empty value."""
        if result is None:
            return True
        if isinstance(result, str) and result == "":
            return True
        return isinstance(result, (dict, list)) and len(result) == 0

    def record_tool_result(self, tool_name: str, result: object) -> None:
        """Record a tool result for empty-result repeat detection."""
        ctx = self._ctx
        if ctx.cfg.tool.tool_empty_result_max_repeats <= 0:
            return
        if not self._is_empty_result(result):
            # Reset counter on successful result
            self._empty_result_counts[tool_name] = 0
            return
        self._empty_result_counts[tool_name] = (
            self._empty_result_counts.get(tool_name, 0) + 1
        )

    def scan_empty_result_repeat(self) -> tuple[str, int] | None:
        """Return the first (tool_name, count) at the repeat threshold; record nothing."""
        limit = self._ctx.cfg.tool.tool_empty_result_max_repeats
        if limit <= 0:
            return None
        return next(
            ((n, c) for n, c in self._empty_result_counts.items() if c >= limit), None
        )

    def begin_round(self) -> None:
        """Clear the round-scoped fact that a scan tripped."""
        self._round_fired = False

    def mark_fired(self) -> None:
        """Record that a scan tripped and stopped the current round."""
        self._round_fired = True

    def round_stop_reason(self) -> ToolCallStopReason:
        """Return the stop reason for unanswered calls: the guard text if a scan tripped this round, else round-not-completed."""
        if self._round_fired:
            return ToolCallStopReason.GUARD_STOP
        return ToolCallStopReason.ROUND_NOT_COMPLETED

    def check_empty_result_repeat(self, message: LLMMessage) -> str | None:
        """Check if any tool has exceeded the empty result repeat threshold."""
        if (hit := self.scan_empty_result_repeat()) is None:
            return None
        tool_name, count = hit
        logger.warning(
            "Empty result repeat detected: %r (%s times)",
            tool_name,
            count,
        )
        self._record_guard_hint(
            "empty_result_repeat",
            tool_name=tool_name,
            repeat_count=count,
            hint=EMPTY_RESULT_REPEAT_HINT,
        )
        return f"Repeated empty result from '{tool_name}' detected."

    # ── Unavailable repeat guard helpers ──────────────────────────────────────

    def observe_availability(self, result: ToolCallResult) -> None:
        """Track per-server unavailable repeats from the advisory result hint.

        A hinted result (``availability_hint`` set) increments the count for
        its ``server_key``; any unhinted result — success or non-health error
        — resets that key to 0. The reset is both recovery clearing (a
        successful or trial-successful call ends the accumulation) and the
        false-positive protection: only the fixed hint channel is counted,
        never server-supplied text.
        """
        hint = result.availability_hint
        server_key = result.server_key
        if hint is None:
            self._unavailable_counts[server_key] = 0
            return
        self._unavailable_counts[server_key] = (
            self._unavailable_counts.get(server_key, 0) + 1
        )

    def scan_unavailable_repeat(self) -> tuple[str, int] | None:
        """Return the first (server_key, count) at the repeat threshold; record nothing."""
        limit = self._ctx.cfg.tool.tool_unavailable_repeat_max_repeats
        if limit <= 0:
            return None
        return next(
            ((k, c) for k, c in self._unavailable_counts.items() if c >= limit), None
        )

    def check_unavailable_repeat(self) -> str | None:
        """Check if any server has exceeded the unavailable repeat threshold.

        Uses its own bound (``tool_unavailable_repeat_max_repeats``), independent
        of ``tool_empty_result_max_repeats``; limit <= 0 disables the check
        entirely (default-off).
        """
        if (hit := self.scan_unavailable_repeat()) is None:
            return None
        server_key, count = hit
        logger.warning(
            "Unavailable repeat detected: %r (%s times)",
            server_key,
            count,
        )
        self._record_guard_hint(
            "unavailable_repeat",
            server_key=server_key,
            repeat_count=count,
            hint=UNAVAILABLE_REPEAT_HINT,
        )
        return f"Repeated unavailability from server '{server_key}' detected."

    # ── No-auto-retry outcome record (filemcp003 REQ-008) ────────────────────

    def record_no_auto_retry(
        self,
        tool_name: str,
        args: dict,
        outcome: WriteOutcome | Literal[""],
    ) -> None:
        """Record that one call ended in a never-auto-retried outcome.

        Keyed by the same canonical key `check_retry` uses, so the outcome
        override applies to the same (tool, args) pair as the failed-call set.
        Only members of `NO_AUTO_RETRY_OUTCOMES` are recorded; an outcome outside
        the set records nothing, so a result with no classified outcome keeps
        current guard behavior (AC-4). The declared retry policy is not consulted
        here: the set overrides it at the decision point.
        """
        if outcome in NO_AUTO_RETRY_OUTCOMES:
            self._no_auto_retry_keys.add(tool_hash_key(tool_name, args))

    # ── Guard checks ──────────────────────────────────────────────────────────

    @staticmethod
    def _canonical_key(name: str, arguments_str: str) -> str:
        """Return a stable MD5 hash for (name, args), normalizing arg key order.

        Uses orjson.loads + tool_hash_key to match the hash used in failed_calls.
        Falls back to {} on parse failure so check_dedup and check_retry share
        a consistent key space.
        """
        try:
            parsed = orjson.loads(arguments_str)
        except orjson.JSONDecodeError, TypeError:
            parsed = {}
        return tool_hash_key(name, parsed)

    def _iter_tool_call_keys(
        self, message: LLMMessage
    ) -> Iterator[tuple[ToolCallFunction, str]]:
        """Yield (function_dict, canonical_key) for each tool call in message."""
        for tc in message.get("tool_calls", []):
            func = tc.get("function", {})
            key = self._canonical_key(
                func.get("name", ""),
                func.get("arguments", "{}"),
            )
            yield func, key

    def check_cycle(
        self,
        round_fingerprints: list[str],
        message: LLMMessage,
    ) -> str | None:
        """Detect repeating round-level tool fingerprints; return exit msg when hit."""
        ctx = self._ctx
        if ctx.cfg.tool.tool_cycle_detect_window <= 0:
            return None
        round_key = hashlib.md5(
            "|".join(
                sorted(
                    f"{tc.get('function', {}).get('name', '')}:{tc.get('function', {}).get('arguments', '{}')}"
                    for tc in message.get("tool_calls", [])
                ),
            ).encode(),
            usedforsecurity=False,
        ).hexdigest()
        repeat_count = round_fingerprints.count(round_key)
        if repeat_count >= ctx.cfg.tool.tool_cycle_detect_window:
            logger.warning(
                "Cyclic planning detected: round fingerprint %r repeated %s times",
                round_key,
                repeat_count,
            )
            self._record_guard_hint(
                "cycle",
                round_key=round_key,
                repeat_count=repeat_count,
                hint=CYCLE_HINT,
            )
            return "Cyclic tool call pattern detected."
        round_fingerprints.append(round_key)
        return None

    def _check_progress_stagnation(
        self,
        round_fingerprints: list[str],
        round_tool_names: list[frozenset[str]],
        message: LLMMessage,
    ) -> str | None:
        """Detect when the same subset of tools is invoked repeatedly without progress."""
        ctx = self._ctx
        if ctx.cfg.tool.progress_stagnation_window <= 0:
            return None

        # Get unique tool names for this round
        tool_names: frozenset[str] = frozenset()
        for func, _key in self._iter_tool_call_keys(message):
            name = func.get("name", "")
            if name:
                tool_names |= {name}

        # Skip if no tool calls or single tool (can't stagnate with one tool)
        if len(tool_names) < _MIN_TOOLS_FOR_STAGNATION:
            return None

        # Check against recent rounds' tool name sets
        recent_rounds = [
            tn
            for tn in round_tool_names[-(ctx.cfg.tool.progress_stagnation_window + 1) :]
        ]

        # Count how many times the same tool name set appeared in recent rounds
        same_set_count = sum(1 for tn in recent_rounds if tn == tool_names)
        if same_set_count >= ctx.cfg.tool.progress_stagnation_window:
            logger.warning(
                "Progress stagnation detected: tool set %r repeated %s times",
                tool_names,
                same_set_count,
            )
            self._record_guard_hint(
                "stagnation",
                tool_names=str(tool_names),
                repeat_count=same_set_count,
                hint=STAGNATION_HINT,
            )
            return "Progress stagnation detected."

        # Append current tool name set for future rounds
        round_tool_names.append(tool_names)
        return None

    def check_dedup(
        self,
        seen_calls: dict[str, int],
        message: LLMMessage,
    ) -> str | None:
        """Block re-execution of identical (tool, args); return exit msg when hit."""
        ctx = self._ctx
        if ctx.cfg.tool.tool_dedup_max_repeats <= 0:
            return None
        for func, key in self._iter_tool_call_keys(message):
            seen_calls[key] = seen_calls.get(key, 0) + 1
            if seen_calls[key] >= ctx.cfg.tool.tool_dedup_max_repeats:
                name = func.get("name", "<unknown>")
                logger.warning("Duplicate tool call blocked: %r", name)
                self._record_guard_hint(
                    "dedup",
                    tool_name=name,
                    repeat_count=seen_calls[key],
                    hint=DEDUP_HINT,
                )
                return "Repeated tool call detected."
        return None

    def check_retry(
        self,
        failed_calls: set[str],
        message: LLMMessage,
    ) -> str | None:
        """Block retry of already-failed (tool, args); return exit msg when hit.

        Distinction from WorkflowEngine retry: this is ToolLoopGuard's own
        per-turn retry suppression — it prevents the same (tool, args) pair
        from being retried within a single turn. It is NOT the same as
        WorkflowEngine.retry_policy.max_attempts, which governs stage-level
        retries across turns. These are two independent mechanisms at different
        granularities.

        A recorded no-auto-retry outcome is checked before the failed-call set
        (filemcp003 REQ-008): a call whose outcome is a member of
        `NO_AUTO_RETRY_OUTCOMES` is never eligible for automatic retry,
        independent of the declared `RetryPolicy`. The config gate above stays
        first, so a disabled guard keeps its current behavior (AC-4).
        """
        ctx = self._ctx
        if ctx.cfg.tool.tool_error_retry_max <= 0:
            return None
        for func, key in self._iter_tool_call_keys(message):
            if key in self._no_auto_retry_keys:
                name = func.get("name", "<unknown>")
                logger.warning(
                    "Retry blocked by no-auto-retry outcome: %r",
                    name,
                )
                self._record_guard_hint(
                    "retry",
                    tool_name=name,
                    hint=NO_AUTO_RETRY_HINT,
                )
                return "Tool call with a no-auto-retry outcome is not retried."
            if key in failed_calls:
                name = func.get("name", "<unknown>")
                logger.warning("Retry of failed tool call blocked: %r", name)
                self._record_guard_hint(
                    "retry",
                    tool_name=name,
                    hint=RETRY_HINT,
                )
                return "Repeated failed tool call detected."
        return None

    def check_all(
        self,
        seen_calls: dict[str, int],
        round_fingerprints: list[str],
        round_tool_names: list[frozenset[str]],
        failed_calls: set[str],
        message: LLMMessage,
    ) -> str | None:
        """Run cycle, stagnation, dedup, and retry guards in order; return first hit or None. The empty-result guard is evaluated once per turn, after execution, in LLMTurnRunner.run."""
        if msg := self.check_cycle(round_fingerprints, message):
            return msg
        if msg := self._check_progress_stagnation(
            round_fingerprints, round_tool_names, message
        ):
            return msg  # NEW: check stagnation before dedup/retry
        if msg := self.check_dedup(seen_calls, message):
            return msg
        return self.check_retry(failed_calls, message)

    # ── Consecutive-error counter ─────────────────────────────────────────────

    @staticmethod
    def update_errors(
        consecutive_errors: int,
        n_errors: int,
        n_tool_calls: int,
    ) -> int:
        """Increment counter when all calls failed; maintain when partial; reset when no errors."""
        if n_errors == n_tool_calls:
            return consecutive_errors + 1
        if n_errors > 0:
            return consecutive_errors  # partial failure: maintain count
        return 0

    def check_error_limit(self, consecutive_errors: int) -> str | None:
        """Return exit message when consecutive all-error turns exceed configured max."""
        ctx = self._ctx
        if (
            ctx.cfg.tool.tool_error_max_consecutive <= 0
            or consecutive_errors < ctx.cfg.tool.tool_error_max_consecutive
        ):
            return None
        logger.warning(
            "Aborting turn: %s consecutive all-error tool turns (max=%s)",
            consecutive_errors,
            ctx.cfg.tool.tool_error_max_consecutive,
        )
        return "Too many consecutive tool errors."
