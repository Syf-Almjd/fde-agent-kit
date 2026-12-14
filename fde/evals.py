"""Runs a customer's test cases against any agent and writes a report they can read.

The agent is any command that reads the question on stdin and prints its answer, so it does not
matter which framework or model is behind it.
"""

import json
import os
import shlex
import subprocess
import time
from pathlib import Path


def load_cases(path: Path) -> list[dict]:
    cases = json.loads(path.read_text(encoding="utf-8"))
    names = [case["name"] for case in cases]
    if not cases or len(set(names)) != len(names):
        raise ValueError("cases need at least one entry and unique names")
    for case in cases:
        if not case.get("ask") or not (case.get("expect") or case.get("forbid")):
            raise ValueError(f"case {case['name']!r} needs 'ask' and 'expect' or 'forbid'")
    return cases


def check(case: dict, answer: str) -> list[str]:
    """Why the answer fails the case. An empty list is a pass."""
    low = answer.lower()
    problems = [f"missing: {w}" for w in case.get("expect", []) if w.lower() not in low]
    problems += [f"forbidden: {w}" for w in case.get("forbid", []) if w.lower() in low]
    return problems


def run(
    cases: list[dict], command: str, timeout: float = 120, env: dict | None = None
) -> list[dict]:
    results = []
    for case in cases:
        start = time.monotonic()
        try:
            done = subprocess.run(
                shlex.split(command),
                input=case["ask"],
                capture_output=True,
                text=True,
                timeout=timeout,
                env={**os.environ, **(env or {})},
            )
            answer = done.stdout.strip()
            problems = check(case, answer)
            if done.returncode:
                problems.insert(0, f"agent exited with {done.returncode}")
        except subprocess.TimeoutExpired:
            answer, problems = "", [f"no answer within {timeout:g}s"]
        results.append(
            {
                "name": case["name"],
                "passed": not problems,
                "problems": problems,
                "seconds": round(time.monotonic() - start, 2),
                "answer": answer,
            }
        )
    return results


def regressions(results: list[dict], baseline: list[dict]) -> list[str]:
    """Cases that passed last time and do not pass now."""
    before = {r["name"] for r in baseline if r["passed"]}
    return sorted(r["name"] for r in results if r["name"] in before and not r["passed"])


def to_markdown(results: list[dict], broken: list[str]) -> str:
    passed = sum(r["passed"] for r in results)
    slowest = max(r["seconds"] for r in results)
    lines = [
        "# Acceptance report",
        "",
        f"**{passed} of {len(results)} cases passed.** Slowest answer: {slowest}s.",
        "",
    ]
    if broken:
        lines += [f"**Regressions since the baseline:** {', '.join(broken)}", ""]
    lines += ["| Case | Result | Seconds | Why |", "| --- | --- | --- | --- |"]
    for r in results:
        verdict = "pass" if r["passed"] else "FAIL"
        lines.append(f"| {r['name']} | {verdict} | {r['seconds']} | {'; '.join(r['problems'])} |")
    return "\n".join(lines) + "\n"
