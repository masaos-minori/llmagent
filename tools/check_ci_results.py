"""tools/check_ci_results.py
Read-only CI result reporter: queries recent GitHub Actions runs with the `gh`
CLI, groups tests that failed in two or more examined runs, and reports to
stdout.

Read-only contract: `_run_gh` is the only place that spawns a process. It
accepts an argument vector only when the first two elements are ("run", "list")
or ("run", "view") and raises ValueError before subprocess.run otherwise. No
write-capable vector (`run rerun`, `workflow run`, `api`) can reach a process
spawn. Nothing is written to disk, nothing is retried outside the explicit
`--wait` polling, and no repository content is sent to any service beyond the
read-only `gh` queries.

Report output is stdout only; stderr carries only `gh` failure lines.

Usage:
    python tools/check_ci_results.py
    python tools/check_ci_results.py --limit 100 --before 2026-10-23T03:44:13Z
    python tools/check_ci_results.py --workflow CI --branch master
    python tools/check_ci_results.py --commit <full-sha-or-prefix>
    python tools/check_ci_results.py --commit <full-sha-or-prefix> --wait --interval 30 --timeout 1200

Exit codes:
    0 - latest completed run is green and no test failed in 2+ examined runs
    1 - latest completed run is not green, or a test failed in 2+ examined runs;
        in --commit mode, 1 when that run is not green or is unfinished at the bound
    2 - any gh read failure (missing binary, non-zero gh exit, unparsable JSON);
        in --commit mode, also a selector that matches no run, or a baseline line
        that `tools/compare_test_baseline.load_baseline` rejects
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess  # nosec B404 — gh is a trusted local CLI; argv is validated against a fixed allowlist
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.compare_test_baseline import DEFAULT_BASELINE, BaselineError, load_baseline

# The only gh vectors this tool may ever spawn: read-only run queries.
_ALLOWED_VECTORS: tuple[tuple[str, str], ...] = (("run", "list"), ("run", "view"))
_RUN_LIST_FIELDS = "databaseId,conclusion,status,createdAt,headSha,workflowName"
# pytest's `short test summary info` line: `FAILED <nodeid> - <message>`
# (`--tb=short` in the pyproject addopts keeps this block present and stable).
_FAILED_RE = re.compile(r"^FAILED (\S+)(?: - .*)?$")
# Per-commit mode summary lines: `FAILED|ERROR <nodeid> - <message>`.
_SUMMARY_RE = re.compile(r"^(FAILED|ERROR) (\S+)(?: - (.*))?$")
# pre-commit writes `- hook id: <id>` inside a failed job's log output.
_HOOK_ID_RE = re.compile(r"^\s*-\s+hook id:\s+(\S+)\s*$")
_SKILL_POINTER = "skills/python-test-and-fix/SKILL.md"


@dataclass
class RunRecord:
    """One examined CI run with its failed jobs and failed test identifiers."""

    run_id: int
    head_sha: str
    conclusion: str
    status: str
    created_at: str
    failed_jobs: list[str] = field(default_factory=list)
    failed_tests: list[str] = field(default_factory=list)


def _run_gh(args: list[str]) -> subprocess.CompletedProcess[str]:
    """Run one allowlisted read-only gh command; the only process spawn point."""
    if len(args) < 2 or (args[0], args[1]) not in _ALLOWED_VECTORS:
        raise ValueError(f"gh argument vector not allowlisted: {args[:2]!r}")
    return subprocess.run(  # nosec B603 B607 — argv validated against the fixed allowlist above; no shell
        ["gh", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _split_prefixed(line: str) -> tuple[str | None, str]:
    """Split a gh log line into (job, content), stripping the prefix.

    gh prefixes log lines with `<job>\\t<step>\\t<timestamp> `; the timestamp is
    a single space-free token. Lines without the prefix yield (None, line).
    """
    parts = line.split("\t", 2)
    if len(parts) == 3:
        rest = parts[2].split(" ", 1)
        return parts[0], rest[1] if len(rest) == 2 else ""
    return None, line


def _log_line_content(line: str) -> str:
    """Strip the `<job>\\t<step>\\t<timestamp> ` prefix gh adds to log lines."""
    return _split_prefixed(line)[1]


def _nodeid_from_line(line: str) -> str | None:
    """Return the failed-test nodeid of a summary line, or None."""
    match = _FAILED_RE.match(_log_line_content(line))
    return match.group(1) if match else None


def parse_failed_tests(log: str) -> list[str]:
    """Extract `FAILED <nodeid>` test identifiers from a `gh run view --log-failed` log.

    Only the fixed `short test summary info` block is counted; verbose progress
    lines never match. Everything after ` - ` is a message and is dropped. A run
    with no summary match yields an empty list (still reported red).
    Identifiers are returned deduplicated, in order of first appearance.
    """
    identifiers: list[str] = []
    seen: set[str] = set()
    for line in log.splitlines():
        nodeid = _nodeid_from_line(line)
        if nodeid is None or nodeid in seen:
            continue
        seen.add(nodeid)
        identifiers.append(nodeid)
    return identifiers


def _failed_job_names(log: str) -> list[str]:
    """Collect the distinct job names that produced FAILED summary lines."""
    jobs: list[str] = []
    seen: set[str] = set()
    for line in log.splitlines():
        job, content = _split_prefixed(line)
        if job is not None and _FAILED_RE.match(content) and job not in seen:
            seen.add(job)
            jobs.append(job)
    return jobs


def group_repeats(runs: list[RunRecord]) -> Counter[str]:
    """Count how many examined runs each failed test identifier appears in.

    A test counts once per run (Counter over each run's *set* of identifiers);
    in-progress runs carry no identifiers and never contribute.
    """
    counter: Counter[str] = Counter()
    for run in runs:
        counter.update(set(run.failed_tests))
    return counter


def _parse_iso_utc(value: str) -> datetime:
    """Parse an ISO-8601 timestamp, treating a naive value as UTC."""
    ts = datetime.fromisoformat(value)
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=UTC)
    return ts


def _first_line(text: str) -> str:
    return text.splitlines()[0] if text.strip() else "(no stderr output)"


def parse_summary_lines(log: str) -> list[tuple[str, str, str]]:
    """Extract `(kind, nodeid, message)` from pytest summary lines.

    Both the `FAILED` and the `ERROR` form are accepted, so grouping does not
    depend on whether a run ever emits an `ERROR` line. Everything after ` - ` is
    the message; a following detail line never joins the key, and a line with no
    message yields an empty message. Entries are deduplicated by nodeid, keeping
    the first message seen and the order of first appearance.
    """
    entries: list[tuple[str, str, str]] = []
    seen: set[str] = set()
    for line in log.splitlines():
        match = _SUMMARY_RE.match(_log_line_content(line))
        if match is None:
            continue
        nodeid = match.group(2)
        if nodeid in seen:
            continue
        seen.add(nodeid)
        entries.append((match.group(1), nodeid, match.group(3) or ""))
    return entries


def group_by_error_message(
    entries: list[tuple[str, str, str]],
) -> list[tuple[str, int, str]]:
    """Group summary entries as `(message, count, example nodeid)`.

    Sorted by descending count then by the message text; the example is the first
    nodeid seen for that message. The key is the error text only.
    """
    counts: Counter[str] = Counter()
    example: dict[str, str] = {}
    for _, nodeid, message in entries:
        counts[message] += 1
        example.setdefault(message, nodeid)
    return [
        (message, counts[message], example[message])
        for message in sorted(counts, key=lambda m: (-counts[m], m))
    ]


def _hook_ids_by_job(log: str) -> dict[str, list[str]]:
    """Map each job name to its hook ids, in order of appearance, distinct per job.

    The hook line is matched on the content after the log prefix, because
    pre-commit indents it in some outputs. A log with no hook line yields `{}`.
    """
    hooks: dict[str, list[str]] = {}
    for line in log.splitlines():
        job, content = _split_prefixed(line)
        if job is None:
            continue
        match = _HOOK_ID_RE.match(content)
        if match is None:
            continue
        hook = match.group(1)
        ids = hooks.setdefault(job, [])
        if hook not in ids:
            ids.append(hook)
    return hooks


def _resolve_commit_runs(
    raw_runs: list[dict[str, object]], commit: str
) -> list[dict[str, object]]:
    """Select the runs whose head sha matches the commit selector.

    A 40-hex value is filtered server-side by `gh run list --commit`, so the
    response is returned as-is. A shorter value is matched client-side against the
    already-listed runs, keeping the window's newest-first order.
    """
    if re.fullmatch(r"[0-9a-f]{40}", commit):
        return list(raw_runs)
    return [run for run in raw_runs if str(run.get("headSha", "")).startswith(commit)]


def _run_view_json(run_id: int) -> dict[str, object] | None:
    """Fetch one run's state and jobs through the allowlisted `run view` vector.

    Returns the decoded payload, or None after printing one stderr line for a
    non-zero gh exit or unparsable JSON, which `main` maps to exit 2.
    """
    view = _run_gh(["run", "view", str(run_id), "--json", "status,conclusion,jobs"])
    if view.returncode != 0:
        print(
            f"gh run view failed (exit {view.returncode}): {_first_line(view.stderr)}",
            file=sys.stderr,
        )
        return None
    try:
        payload = json.loads(view.stdout)
    except json.JSONDecodeError:
        print("gh run view returned unparsable JSON", file=sys.stderr)
        return None
    if not isinstance(payload, dict):
        print("gh run view returned unparsable run data", file=sys.stderr)
        return None
    return payload


def _failed_steps_by_job(payload: dict[str, object]) -> list[tuple[str, list[str]]]:
    """Collect `(job name, failed step names)` for each failed job of a run payload.

    A failed job with no failed step yields an empty list and is still reported:
    a step with `continue-on-error: true` reports `success`, so its failure only
    appears in the log, never as a failed step.
    """
    jobs = payload.get("jobs")
    if not isinstance(jobs, list):
        return []
    reported: list[tuple[str, list[str]]] = []
    for job in jobs:
        if not isinstance(job, dict) or str(job.get("conclusion", "")) != "failure":
            continue
        steps = job.get("steps")
        failed = (
            [
                str(step.get("name", ""))
                for step in steps
                if isinstance(step, dict)
                and str(step.get("conclusion", "")) == "failure"
            ]
            if isinstance(steps, list)
            else []
        )
        reported.append((str(job.get("name", "")), failed))
    return reported


def _normalize_nodeid(nodeid: str) -> str:
    """Turn a pytest nodeid into the `classname::name` form the baseline records.

    The first segment becomes a dotted module name (`tests/tools/test_x.py` becomes
    `tests.tools.test_x`, dropping `.py`) and the remaining segments are kept
    unchanged. A nodeid with no `::` is returned as it is. `tools/check_test_taxonomy.py`
    builds the inverse mapping.
    """
    if "::" not in nodeid:
        return nodeid
    parts = nodeid.split("::")
    module = parts[0]
    if module.endswith(".py"):
        module = module[:-3]
    parts[0] = module.replace("/", ".")
    return "::".join(parts)


def _poll_until_complete(
    run_id: int, interval: int, timeout: int
) -> dict[str, object] | None:
    """Poll one run until it completes, bounded by the elapsed budget.

    There is no `time.sleep` before the first poll; the sleep happens only between
    polls. Returns the completed payload, or None when the bound passes with the run
    still running, which `main` reports as `unfinished`. A gh failure inside
    `_run_view_json` also yields None, and the failure line it prints is what tells
    the two cases apart on stderr.
    """
    deadline = time.monotonic() + timeout
    while True:
        payload = _run_view_json(run_id)
        if payload is None:
            return None
        if str(payload.get("status", "")) == "completed":
            return payload
        if time.monotonic() >= deadline:
            return None
        time.sleep(interval)


def _report_per_commit(
    run: dict[str, object],
    payload: dict[str, object],
    log: str,
    baseline: dict[str, str],
    match_count: int,
) -> int:
    """Print one commit's report on stdout and return its exit code.

    Header first, then each failed job with its failed step names and its hook ids
    (degraded to the job name when the job carries no hook line), then the failed
    tests grouped by error text with counts and one example nodeid each, then each
    failed test marked `known` or `not in baseline`. The skill pointer line is
    printed only when the run is not green, matching `REQ-005`.
    """
    run_id = int(str(run["databaseId"]))
    head_sha = str(run.get("headSha", ""))
    status = str(payload.get("status", "")) or str(run.get("status", ""))
    conclusion = str(payload.get("conclusion", "")) or status
    print(f"run {run_id}  {head_sha}  {status}  {conclusion}  matches: {match_count}")

    entries = parse_summary_lines(log)
    hooks = _hook_ids_by_job(log)
    for job, steps in _failed_steps_by_job(payload):
        print(f"  job: {job}")
        print(f"    failed steps: {', '.join(steps) if steps else '(none)'}")
        hook_ids = hooks.get(job)
        for hook in hook_ids or [job]:
            print(f"    hook: {hook}")

    groups = group_by_error_message(entries)
    print("failed tests grouped by error text:")
    for message, count, example in groups:
        print(f"  {count}  {message or '(no message)'}  example: {example}")

    print("failed tests against the baseline:")
    for _, nodeid, _ in entries:
        key = _normalize_nodeid(nodeid)
        mark = "known" if key in baseline else "not in baseline"
        print(f"  {key}  {mark}")

    if conclusion != "success":
        print(f"Next: {_SKILL_POINTER}")
        return 1
    return 0


def _per_commit(args: argparse.Namespace) -> int:
    """Resolve one commit's run, wait for it when asked, then report it."""
    argv = [
        "run",
        "list",
        "--workflow",
        args.workflow,
        "--branch",
        args.branch,
        "--limit",
        str(args.limit),
        "--json",
        _RUN_LIST_FIELDS,
    ]
    if re.fullmatch(r"[0-9a-f]{40}", args.commit):
        argv.append("--commit")
        argv.append(args.commit)
    try:
        listed = _run_gh(argv)
    except FileNotFoundError:
        print("gh binary not found on PATH", file=sys.stderr)
        return 2
    if listed.returncode != 0:
        print(
            f"gh run list failed (exit {listed.returncode}): {_first_line(listed.stderr)}",
            file=sys.stderr,
        )
        return 2
    try:
        raw_runs = json.loads(listed.stdout)
    except json.JSONDecodeError:
        print("gh run list returned unparsable JSON", file=sys.stderr)
        return 2
    if not isinstance(raw_runs, list):
        print("gh run list returned unparsable run data", file=sys.stderr)
        return 2

    matches = _resolve_commit_runs(
        [run for run in raw_runs if isinstance(run, dict)], args.commit
    )
    if not matches:
        print(f"--commit {args.commit} matched no run in the window", file=sys.stderr)
        return 2
    run = matches[0]
    try:
        run_id = int(str(run["databaseId"]))
    except (KeyError, TypeError, ValueError):
        print("gh run list returned unparsable run data", file=sys.stderr)
        return 2

    if args.wait:
        # The first poll is immediate, so the wait path fetches once here rather
        # than fetching twice. A None from the bound and a None from a gh failure
        # both reach the unfinished line; the failure line `_run_view_json` prints
        # on stderr is what tells the two cases apart.
        payload = _poll_until_complete(run_id, args.interval, args.timeout)
        if payload is None:
            print(f"run {run_id}  {str(run.get('headSha', ''))}  unfinished")
            return 1
    else:
        payload = _run_view_json(run_id)
        if payload is None:
            return 2

    log = ""
    if str(payload.get("conclusion", "")) == "failure":
        view = _run_gh(["run", "view", str(run_id), "--log-failed"])
        if view.returncode != 0:
            print(
                f"gh run view failed (exit {view.returncode}): {_first_line(view.stderr)}",
                file=sys.stderr,
            )
            return 2
        log = view.stdout

    # REQ-004: mark each failed test against the known-failure baseline, read once
    # and never written.
    try:
        baseline = load_baseline(DEFAULT_BASELINE)
    except BaselineError as exc:
        print(f"baseline {DEFAULT_BASELINE}: {exc}", file=sys.stderr)
        return 2

    return _report_per_commit(run, payload, log, baseline, len(matches))


def main(argv: list[str] | None = None) -> int:
    """Query runs, parse failures, group repeats, report, and pick the exit code."""
    parser = argparse.ArgumentParser(
        description="Read-only CI result reporter: group tests failing in 2+ recent runs."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="number of recent runs to examine (default 10)",
    )
    parser.add_argument(
        "--workflow", default="CI", help="workflow name or file to filter (default CI)"
    )
    parser.add_argument(
        "--branch", default="master", help="branch to filter (default master)"
    )
    parser.add_argument(
        "--before",
        default=None,
        help="ISO-8601 timestamp; drop runs created at or after it (client-side filter)",
    )
    parser.add_argument(
        "--commit",
        default=None,
        type=str,
        help="full sha or prefix; report only that commit's run (default: recent-run window)",
    )
    parser.add_argument(
        "--wait",
        action="store_true",
        help="with --commit, poll until the run completes (default: off)",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=30,
        help="seconds between polls when --wait is set (default 30)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=1200,
        help="seconds a --wait may spend before reporting unfinished (default 1200)",
    )
    args = parser.parse_args(argv)
    if args.limit < 1:
        parser.error("--limit must be >= 1")
    if args.interval < 1:
        parser.error("--interval must be >= 1")
    if args.timeout < 1:
        parser.error("--timeout must be >= 1")
    before: datetime | None = None
    if args.before is not None:
        try:
            before = _parse_iso_utc(args.before)
        except ValueError:
            parser.error(f"--before is not ISO-8601: {args.before!r}")

    # Per-commit mode is behind --commit; the window report below is unchanged.
    if args.commit is not None:
        return _per_commit(args)

    # REQ-002: query recent runs (allowlisted read-only gh call).
    try:
        listed = _run_gh(
            [
                "run",
                "list",
                "--workflow",
                args.workflow,
                "--branch",
                args.branch,
                "--limit",
                str(args.limit),
                "--json",
                _RUN_LIST_FIELDS,
            ]
        )
    except FileNotFoundError:
        print("gh binary not found on PATH", file=sys.stderr)
        return 2
    if listed.returncode != 0:
        print(
            f"gh run list failed (exit {listed.returncode}): {_first_line(listed.stderr)}",
            file=sys.stderr,
        )
        return 2
    try:
        raw_runs = json.loads(listed.stdout)
    except json.JSONDecodeError:
        print("gh run list returned unparsable JSON", file=sys.stderr)
        return 2

    if before is not None:
        try:
            raw_runs = [
                r for r in raw_runs if _parse_iso_utc(str(r["createdAt"])) < before
            ]
        except (KeyError, TypeError, ValueError):
            print("gh run list returned unparsable run data", file=sys.stderr)
            return 2

    # REQ-003: fetch failed logs for red runs and extract test identifiers.
    runs: list[RunRecord] = []
    for raw in raw_runs:
        try:
            record = RunRecord(
                run_id=int(raw["databaseId"]),
                head_sha=str(raw["headSha"]),
                conclusion=str(raw["conclusion"] or ""),
                status=str(raw["status"]),
                created_at=str(raw["createdAt"]),
            )
        except (KeyError, TypeError, ValueError):
            print("gh run list returned unparsable run data", file=sys.stderr)
            return 2
        if record.conclusion == "failure":
            view = _run_gh(["run", "view", str(record.run_id), "--log-failed"])
            if view.returncode != 0:
                print(
                    f"gh run view failed (exit {view.returncode}): {_first_line(view.stderr)}",
                    file=sys.stderr,
                )
                return 2
            record.failed_tests = parse_failed_tests(view.stdout)
            record.failed_jobs = _failed_job_names(view.stdout)
        runs.append(record)

    repeats = group_repeats(runs)
    repeated = {nodeid: count for nodeid, count in repeats.items() if count >= 2}
    completed = [run for run in runs if run.status == "completed"]
    red_runs = [run for run in completed if run.conclusion == "failure"]

    # REQ-005: stdout-only report. Red runs first, then repeated failures.
    window = f"workflow={args.workflow} branch={args.branch} limit={args.limit}"
    if args.before is not None:
        window += f" before={args.before}"
    print(f"CI runs ({window}):")
    for run in runs:
        state = run.conclusion if run.conclusion else run.status
        print(f"  run {run.run_id}  {run.head_sha[:7]}  {state}  {run.created_at}")
        for job in run.failed_jobs:
            print(f"    job: {job}")
        for nodeid in run.failed_tests:
            print(f"    failed test: {nodeid}")
    if repeated:
        print("Repeated failures (failed in 2+ examined runs):")
        for nodeid, count in sorted(repeated.items(), key=lambda kv: (-kv[1], kv[0])):
            print(f"  {nodeid}  {count} runs")

    # Exit-code selection; in-progress runs never decide.
    exit_code = 0
    if not completed:
        print("No completed runs in window; nothing to judge.")
    else:
        latest = completed[0]
        if latest.conclusion == "success":
            print("Latest completed run is green.")
        else:
            print(
                f"Latest completed run (run {latest.run_id}) is not green: {latest.conclusion or latest.status}"
            )
            exit_code = 1
    if repeated:
        exit_code = 1
    if red_runs or repeated:
        print(f"Next: {_SKILL_POINTER}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
