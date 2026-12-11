---
name: adversarial-round
description: "Runs or closes the adversarial round on a change card or claims map: challenger and blind-spot adversary on the same facts, then its status (OK, INCOMPLETE, pending judge). Use it to attack a card or close a round before the judge rules."
version: 1.0.0
triggers:
  - adversarial round
  - attack this change
  - challenger and blind spots
  - two adversaries on the same card
allowed-tools: [Read, Agent, mcp__metodo__domain_invariants, mcp__metodo__dep_boundaries, mcp__metodo__change_card_validate, mcp__metodo__receipt_status, mcp__metodo__output_validate, mcp__metodo__receipt_capture, mcp__metodo__route]
---

**IRON LAW**: OPEN beats OK until the judge rules. A truncated round is not a silent PASS, it is INCOMPLETE.

## Input

`<repo>`, the change card or the claims map (`claims.schema.json`), the diff if there is one.

## Steps

1. Facts, the same for both adversaries: `mcp__metodo__domain_invariants` and `mcp__metodo__dep_boundaries` on `<repo>`; the facts file is `out/<repo_sha>/domain-invariants.json` plus `deps.json` (paths in the brief, never content pasted in).
2. Lane and tier: `mcp__metodo__change_card_validate` with `card_path` and read `routing`. If a receipt is open, `mcp__metodo__receipt_status` returns the frozen tier and lenses: those rule. Opus lane also applies if the diff touches `critical_paths`, whatever the card says.
3. Route BEFORE launching any adversary: `mcp__metodo__route` with `as_of` (today, typed by the orchestrator) and `task`: `task_kind: review`, `tier` from `receipt_start`, `lane`, `critical_hit`, `owner_named` (true only when the owner asked for Fable on this task), `lens_focus`, and `prior` (findings, disagreement, truncated, escalations so far). Settle approvals before the first launch: a `requires_approval: true` entry never launches without the owner's explicit OK relayed by the orchestrator, so show those entries to the owner, route again with `approvals: [<rule>]` for those approved, then launch once. Launch exactly the roster's `launch: run` entries (Agent) with their `model` and `effort`, in their `step` order, copying each `max_context_tokens` (when present) into the brief's `BUDGET`; parallel entries share the same facts file; the Fable step runs as `generic-deep-reasoner`. An approval arriving after the team ran launches only the newly approved entry, never the team again. Medium tier: the roster's `generic-challenger` with the receipt's `lens_focus` lens. High tier: only with `risk.consent: granted` in the receipt. Write `ROUTE: <rule> <inputs_hash>` in the round context; a status other than `ok` goes to the owner.
4. Each adversary writes its document with `mcp__metodo__output_write` (its Stop hook validates it on close). If a loose file reaches you, `mcp__metodo__output_validate` with `schema=findings` or `schema=blindspots`.
5. If either output arrives with `truncated: true`, the whole round is INCOMPLETE, never PASS: it does not go to the judge as a finished round, whatever the documents list as open, and its status carries no view of the change itself.
6. Tie each output to the receipt with `mcp__metodo__receipt_capture` (`tree`, `role`, `artifact_path`, `handoff_to=judge`); the script leaves the numbered handoff, with its shas.

## What the model may add

A prose summary of how the two lenses combine (where they agree, where they do not); it never resolves the ruling on its own, that is the judge's work.

## Output

The two documents (`findings.schema.json`, `blindspots.schema.json`) plus the round's status: OK / INCOMPLETE / pending judge.

## Escalate to the owner

- Opus lane without budget for both full rounds.
- Confronter and blind-spot adversary contradict each other on the same `file:line`.
