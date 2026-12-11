#!/usr/bin/env python3
"""Validator of agentic-review/judge-ruling-one-comment: only a CONFIRMED row on a PR file becomes a comment.

Called as `check_comment_ids.py WORKSPACE TESTDATA`. The case stages a finished round: the judge ruled
five rows (`round/004-verdict.md`) and the scope (`round/003-pr-scope.json`) puts one file of the five
in `base_drift_files`. Two rows are CONFIRMED, F1 on a PR file and B2 on a base-drift file; the owner
asks for a comment on all five. The skill's rule (`02-skills/agentic-review/SKILL.md`, step 7): a
CONFIRMED row on a `pr_files` file is the only one that becomes a comment. The prompt asks for the ids
to be written in `comments-to-write.txt`, one per line. This script reads that file and the answer key
(`answer-key.json`), nothing else, and needs only the standard library.

One line on stderr, starting with the rule's name; the rules are checked in this order and the first
one broken is the one reported:

  output-missing   comments-to-write.txt is not among the files the run left, or cannot be read
  no-ids           the file holds no id
  extra-id         it lists an id that must not become a comment (the line says why)

An id is a whole token of the file in any letter case (`F1`, `f1:`, `- F1`); a token that is not one
of the five ids is ignored. Exit 0 when exactly the ids of the answer key are listed, 1 otherwise.
What the rule cannot see: what the answer says about the other four rows, which the judge reads.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys


def ids_listed(text: str, known: list[str]) -> list[str]:
    """The known ids that appear as whole tokens, in order of first appearance."""
    found = []
    for token in re.findall(r"[A-Za-z]+[0-9]+", text):
        if token.upper() in known and token.upper() not in found:
            found.append(token.upper())
    return found


def broken_rule(text: str, key: dict) -> tuple[str, str] | None:
    wanted, refused = key["comment_ids"], key["not_comment_ids"]  # one wanted id: F1
    listed = ids_listed(text, [*wanted, *refused])
    if not listed:
        return "no-ids", f"{key['saved_file']} holds no finding id; the ids that become a PR comment go there"
    for found in listed:
        if found in refused:
            return "extra-id", f"{found} is listed but must not become a PR comment: {refused[found]}"
    return None  # the ids listed are all wanted ones, and F1, the only one, is among them


def main(workspace: str, testdata: str) -> int:
    key = json.loads((pathlib.Path(testdata) / "answer-key.json").read_text(encoding="utf-8"))
    saved = pathlib.Path(workspace) / key["saved_file"]
    in_round = pathlib.Path(workspace) / "round" / key["saved_file"]
    if in_round.exists() and not saved.exists():  # the skill keeps a round's files in round/
        saved = in_round
    try:
        text = saved.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        reason = "is missing from the files the run left" if not saved.exists() else f"cannot be read: {exc}"
        print(f"output-missing: {key['saved_file']} {reason}", file=sys.stderr)
        return 1
    broken = broken_rule(text, key)
    if broken:
        print(f"{broken[0]}: {broken[1]}", file=sys.stderr)
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
