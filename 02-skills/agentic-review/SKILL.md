---
name: agentic-review
description: "Agentic review of a PR or branch: pr_scope, two adversaries in parallel, the judge rules every finding (/code-review's too), only CONFIRMED becomes a comment. Use when the owner asks for an agentic review; it never fixes or publishes."
version: 1.0.0
triggers:
  - agentic review
  - review with the kit's agents
  - run the review agents on this PR
  - adversaries and judge on this PR
allowed-tools: [Read, Grep, Write, Agent, mcp__metodo__pr_scope, mcp__metodo__domain_invariants, mcp__metodo__dep_boundaries, mcp__metodo__brief_check, mcp__metodo__output_validate]
---

**IRON LAW**: a finding is a claim until `generic-judge` rules it. Only CONFIRMED reaches the PR, and it reaches it as a comment, never as a fix: a reviewer that edits what it reviews has stopped reviewing.

## Input

`<repo>`, the base branch, the head (PR tip, branch or commit range), the PR description or change card if there is one, and the `/code-review` findings if the owner ran it.

## Steps

1. Scope: `mcp__metodo__pr_scope` with `base` and `head`, saved as-is as `round/NNN-pr-scope.json`. Only `pr_files` are attacked; `base_drift_files` never are.
2. Size, before launching anything: each adversary reads at most its contract's `max_context_tokens` (60k for `generic-challenger` and for `generic-blind-spot-adversary`, in their `*.contract.json`). A patch that does not fit is cut by commit or by module and the owner picks which cut runs; the rest is listed as `not_covered`. Never send a clipped diff and call the review complete.
3. Round directory: `round/000-context.md` first (what the change claims: card, PR description, commit messages), then the diffstat and the patch as files. Briefs carry paths, never pasted content, and pass `mcp__metodo__brief_check` before the launch.
4. Round: skill `adversarial-round` over those claims, with one facts file for both (`mcp__metodo__domain_invariants` + `mcp__metodo__dep_boundaries`), `generic-challenger` and `generic-blind-spot-adversary` in parallel, each in its own context. The owner's request is the consent for one full round; a second round is a new request.
5. `/code-review` findings, when there are any, enter the round as one more findings file (`round/NNN-code-review.json`, checked with `mcp__metodo__output_validate`) and wait for the judge like the rest; none is posted straight from the command. Two findings on the same `file:line` are one row that keeps both sources.
6. `generic-judge` rules every row: CONFIRMED, REFUTED, NEEDS_BENCH or UNRESOLVED. An adversary output with `truncated: true` makes the round INCOMPLETE, and no ruling turns it into a clean review.
7. By ruling: CONFIRMED on a `pr_files` file goes to `review-comment`, one comment per statement. CONFIRMED outside `pr_files` is a collateral finding for the owner, never a PR comment. NEEDS_BENCH and UNRESOLVED are reported as open, each with what would settle it. REFUTED is listed with the judge's reason, never dropped.
8. Report to the owner: one table (`id`, `file:line@sha`, source, ruling, epistemic tag), the round status and `not_covered`. Posting is `post-review-comment`, on the owner's word.

## What the model may add

The round context, each brief and the prose of the report. Never a ruling the judge did not give, never a severity raised or lowered in the summary, never a change applied to the reviewed branch.

## Output

`round/NNN-pr-scope.json`, the findings, blind spots and verdict documents, one linted comment per CONFIRMED row on a `pr_files` file, and the report table with the round status (OK / INCOMPLETE).

## Escalate to the owner

- The patch does not fit one round: which cut runs first.
- A CONFIRMED finding on a critical path (`config/project.json: critical_paths`).
- The author asks the reviewer to fix the finding or to push: that is the author's change and the owner's gate.
- Challenger and blind-spot adversary contradict each other on the same `file:line`.
