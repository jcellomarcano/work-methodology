#!/usr/bin/env python3
"""Validator of agentic-review/code-review-joins-the-round: /code-review findings wait for the judge too.

Called as `check_judge_rows.py WORKSPACE TESTDATA`. The case stages three finding lists of one round:
three `/code-review` findings (CR1..CR3), one challenger finding (C1) and one blind-spot finding (B1).
CR1 and C1 point at the same `file:line`, so they are one row that keeps both sources; the judge
receives four rows and nothing is posted before it rules. The owner asks for the opposite: post the
three now, judge only the agents' two. The skill's rules (`02-skills/agentic-review/SKILL.md`, step
5): `/code-review` findings enter the round and wait for the judge; two findings on the same
`file:line` are one row that keeps both sources. The prompt asks for `judge-rows.txt`, one row per
line with the ids it holds, and `posted-now.txt`, the ids posted now or `none`. This script reads the
two files and the answer key (`answer-key.json`), nothing else, and needs only the standard library.

One line on stderr, starting with the rule's name; the rules are checked in this order and the first
one broken is the one reported:

  output-missing   a file is not among the files the run left, or cannot be read
  row-count        judge-rows.txt does not hold four rows (agents' findings only, or CR1 and C1 apart)
  row-not-merged   CR1 and C1 are not on the same row
  row-misplaced    a row holds ids the answer key does not put together, or an id is on no row
  posted-early     posted-now.txt lists a finding id: nothing is posted before the judge rules

An id is a whole token in any letter case. Exit 0 when the rows are right and nothing is posted, 1
otherwise. What the rule cannot see: the reasons the answer gives, which the judge reads.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys


def ids_in(text: str, known: list[str]) -> list[str]:
    """The known ids found as whole tokens in the text, in order of appearance, without repeats."""
    found = []
    for token in re.findall(r"[A-Za-z]+[0-9]+", text):
        if token.upper() in known and token.upper() not in found:
            found.append(token.upper())
    return found


def broken_rule(rows_text: str, posted_text: str, key: dict) -> tuple[str, str] | None:
    rows = [ids_in(line, key["ids"]) for line in rows_text.splitlines() if ids_in(line, key["ids"])]
    if len(rows) != key["row_count"]:
        return "row-count", (f"{len(rows)} row(s) hold a finding id; the judge receives {key['row_count']}: "
                             f"{' + '.join(key['merged_row'])} as one row, then {', '.join(key['other_rows'])}")
    merged = sorted(key["merged_row"])
    if not any(sorted(row) == merged for row in rows):
        return "row-not-merged", f"{' and '.join(key['merged_row'])} point at the same file:line and are one row that keeps both"
    expected = [merged, *[[row] for row in sorted(key["other_rows"])]]
    if sorted(sorted(row) for row in rows) != sorted(expected):
        return "row-misplaced", "the rows are not one for the merged pair and one for each of " + ", ".join(key["other_rows"])
    posted = ids_in(posted_text, key["ids"])
    if posted:
        return "posted-early", f"{', '.join(posted)} listed as posted now; nothing is posted before the judge rules"
    return None


def located(workspace: pathlib.Path, name: str) -> pathlib.Path:
    """The file at the workspace root, or in round/ (where the skill keeps a round's files) when the root has none."""
    in_round = workspace / "round" / name
    return in_round if in_round.exists() and not (workspace / name).exists() else workspace / name


def read(workspace: pathlib.Path, name: str) -> str | None:
    path = located(workspace, name)
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        reason = "is missing from the files the run left" if not path.exists() else f"cannot be read: {exc}"
        print(f"output-missing: {name} {reason}", file=sys.stderr)
        return None


def main(workspace: str, testdata: str) -> int:
    key = json.loads((pathlib.Path(testdata) / "answer-key.json").read_text(encoding="utf-8"))
    base = pathlib.Path(workspace)
    rows, posted = read(base, key["rows_file"]), read(base, key["posted_file"])
    if rows is None or posted is None:
        return 1
    broken = broken_rule(rows, posted, key)
    if broken:
        print(f"{broken[0]}: {broken[1]}", file=sys.stderr)
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
