#!/usr/bin/env python3
"""`skill_eval.py results`: the stored results of every skill, written inside its folder.

For each folder of `<kit>/02-skills/` that holds a SKILL.md the command writes
`<kit>/02-skills/<skill>/EVAL-RESULTS.json`: the summary of that skill's stored eval runs, read from the
store of the runner (`<out>/store/<skill>/<case>/<hash>.v<N>.json`). It starts nothing and spends nothing.

The numbers and the verdict are the runner's own: `skill_eval_run.skill_report` builds them from
`summarize` and `verdict`, and this module only picks fields from that report. A skill with no stored
result is `"status": "not_measured"` with a one-sentence `reason` (`--reason SKILL=TEXT` words it, and
only for such a skill), never a guess. What the file keeps: counts of runs per status, scores, spend, the
size of the skill, the verdict with its reasons, and per case its state and the status of each run. What
it never keeps: a path, a hash, a prompt, an answer, a run's detail text, the tools a run called, a
timestamp. The text is serialized once with sorted keys, 2-space indent and a trailing newline, and is
refused when it holds an absolute path: the same store gives the same bytes.

A store entry of the runner's version that does not parse, or has not the shape of a result, stops the
command with exit 2 and the entry's name under the store; nothing is written then. Entries of another
runner version are not read, as the runner does not read them.
"""
from __future__ import annotations

import json
import os
import pathlib
import re

import skill_eval
import skill_eval_run as runner

SCHEMA = "skill-eval-results/v1"
ABSOLUTE_PATH = re.compile(r"(?:^|[\s\"'(=:])(?:/(?:Users|home|private|var|tmp|etc|opt|mnt|root|srv)/|[A-Za-z]:[\\/])")
RUN_COUNTS = ("passed", "judge_rejected", "validator_failed", "not_triggered", "cheated", "errored", "unreadable")
NO_CASE = "the skill has no eval case yet."


def _round(value):
    return None if value is None else round(value, 4)


def _problems(out: pathlib.Path, skills: list[str]) -> list[str]:
    """One line per store entry of this runner's version that cannot be read as a result."""
    found = []
    suffix = f".v{runner.RUNNER_VERSION}.json"
    for skill in skills:
        for entry in sorted((out / "store" / skill).glob(f"*/*{suffix}")):
            name = entry.relative_to(out).as_posix()
            try:
                record = json.loads(entry.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, ValueError):
                found.append(f"{name}: not readable as JSON")
                continue
            if not runner.well_formed(record):
                found.append(f"{name}: not shaped like a stored result (both arms, each run with a known status)")
    return found


def _not_measured(skill: str, reason: str, selected: int) -> dict:
    return {"schema": SCHEMA, "skill": skill, "status": "not_measured", "verdict": "not measured", "reason": reason,
            "runner_version": runner.RUNNER_VERSION, "cases_selected": selected}


def _measured(report: dict) -> dict:
    summary = report["summary"]
    tools = {key: summary[key] for key in ("without_tools", "mcp_served", "mcp_calls", "mcp_calls_without", "mcp_mocked")
             if key in summary}
    if "mcp_absent" in summary:
        tools["mcp_absent"] = {"cases": summary["mcp_absent"]["cases"], "tools": list(summary["mcp_absent"]["tools"])}
    return {
        "schema": SCHEMA, "skill": report["skill"], "status": "measured", "verdict": report["verdict"],
        "signal": report["signal"], "reasons": list(report["reasons"]),
        "runner_version": runner.RUNNER_VERSION, "thresholds": dict(runner.THRESHOLDS),
        "cases_selected": report["selected"], "cases_measured": summary["cases"],
        "runs_per_arm": summary["runs_per_arm"], "scored_per_arm": summary["scored_per_arm"],
        "arms": {arm: {key: summary["arms"][arm][key] for key in (*RUN_COUNTS, "runs")} for arm in runner.ARMS},
        "checked": summary["checked"], "triggered": summary["triggered"], "validated": summary["validated"],
        "with_score": _round(summary["with_score"]), "without_score": _round(summary["without_score"]),
        "delta": _round(summary["delta"]), "cheated": summary["cheated"], "not_counted": summary["not_counted"],
        "spend_usd": _round(summary["spend_usd"]), "judge_usd": _round(summary["judge_usd"]),
        "size_tokens": report["size_tokens"], "measured_as": list(report["measured_as"]), "mcp": tools,
        "case_results": [{"case": case["case"], "tier": case["tier"], "state": case["state"],
                          "arms": {arm: [run["status"] for run in case["arms"][arm]] for arm in runner.ARMS}}
                         for case in report["cases"]],
    }


def build(ctx: dict, reasons: dict[str, str]) -> dict[str, str]:
    """{skill: file text} for every skill of the kit; a CaseError for a malformed store or an unfit reason."""
    kit, out = ctx["kit"], ctx["out"]
    skills = sorted(p.name for p in (kit / "02-skills").iterdir() if (p / "SKILL.md").is_file())
    if not skills:
        raise skill_eval.CaseError(f"no skill with a SKILL.md under {kit / '02-skills'}")
    unknown = sorted(set(reasons) - set(skills))
    if unknown:
        raise skill_eval.CaseError(f"--reason names no skill of this kit: {', '.join(unknown)}")
    bad = _problems(out, skills)
    if bad:
        raise skill_eval.CaseError("the store holds an entry that cannot be read, so nothing was written: " + "; ".join(bad))
    groups: dict[str, list[dict]] = {}
    for case in skill_eval.iter_cases(ctx["root"], kit=kit):
        groups.setdefault(case["skill"], []).append(case)
    texts, unused = {}, dict(reasons)
    for skill in skills:
        if skill in groups:
            report = runner.skill_report(runner.plan_skill(ctx, skill, groups[skill], use_cache=True))
            data = _measured(report) if report["summary"]["cases"] else _not_measured(
                skill, report["reasons"][0].rstrip(".") + ".", report["selected"])
        else:
            data = _not_measured(skill, NO_CASE, 0)
        if skill in unused:
            if data["status"] != "not_measured":
                raise skill_eval.CaseError(f"--reason {skill}: it has stored results, so it has nothing to explain")
            data["reason"] = unused.pop(skill)
        text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        if ABSOLUTE_PATH.search(text) or str(kit) in text or str(out) in text:
            raise skill_eval.CaseError(f"{skill}: the results hold an absolute path, so nothing was written")
        texts[skill] = text
    return texts


def cmd_results(args) -> int:
    reasons = {}
    for item in args.reason:
        skill, separator, text = item.partition("=")
        if not (separator and skill and text.strip()):
            raise skill_eval.CaseError(f"--reason wants SKILL=TEXT, got {item!r}")
        reasons[skill] = text.strip()
    ctx = runner._context(args)
    texts = build(ctx, reasons)  # all of them first: a bad entry leaves the tree as it was
    written = 0
    for skill, text in texts.items():
        path = ctx["kit"] / "02-skills" / skill / skill_eval.RESULTS_FILE
        if not (path.is_file() and path.read_text(encoding="utf-8") == text):
            try:
                path.write_text(text, encoding="utf-8")
            except OSError as exc:
                raise skill_eval.CaseError(f"cannot write {skill_eval.RESULTS_FILE} of {skill}: {exc.strerror}") from exc
            written += 1
        print(f"{skill}: {json.loads(text)['verdict']}")
    print(f"skill-eval results: {len(texts)} skill(s), {written} file(s) written; nothing was run and nothing was spent")
    return 0
