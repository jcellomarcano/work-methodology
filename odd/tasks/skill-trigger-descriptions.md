# Feature: skill-trigger-descriptions

**Objective.** The four skills whose stored runs read "it does not trigger when it should" get a description that names the task their case asks for, and `agentic-review` gets its first real measurement. Branch `fix/skill-trigger-descriptions` from `main` 0158b86. Strategy `ask-on-risk`. Runners: `cd 03-tools && METODO_MEMORY=off python3 -m unittest discover tests` and the same under `08-benchmark`.

## Specs

- **S1 Descriptions of the skills that do not trigger.** Owner: "arregla las descripciones de las skills que no se disparan". Scope: the four skills the stored results marked that way, `adversarial-round`, `necessary-comment`, `receipt-review` and `post-review-comment`. Each description stays within the docs lint cap (60 tokens, 240 characters) and names nothing the skill's body does not do.
- **S2 Measure the agentic review.** Owner: "y trabaja en medir la revision agentica". `agentic-review` has a stored result from a real run, with its cases able to reach a `works` verdict.

## Tasks

| ID | Specs | Route | Status | Evidence |
|---|---|---|---|---|
| T1 | S1 | inline | done, measurement pending (T3) | four `description` lines rewritten (237, 236, 236 and 236 characters; 60 tokens or fewer by `test_docs_lint`, L7); docs lint 0 offenders; `skill-build.sh test --all` 0 FAIL; their `EVAL-RESULTS.json` read `not_measured`, since a stored result belongs to the skill files it ran on |
| T2 | S2 | inline | done | `mocks/metodo/pr_scope.md` in both `agentic-review` cases; the run plan no longer says its verdict cannot be `works`; `skill-eval.sh validate` 19 valid; mocks, case and results tests 74 OK |
| T3 | S1, S2 | inline | blocked until 2026-12-11 06:00 Europe/Madrid (L3) | `08-benchmark/bin/skill-eval.sh run agentic-review adversarial-round necessary-comment receipt-review post-review-comment --kit-mcp --runs 5 --real` (ceiling USD 2.50), then `skill_eval.py results`, the counts in `docs/11-skill-evals.md` and the README block |

## Log

- L1 (2026-12-10, owner): "arregla las descripciones de las skills que no se disparan, y trabaja en medir la revision agentica"
- L2 (2026-12-10) [Measured, stored results at main 0158b86, five runs per arm]: before the change, `adversarial-round` triggered in 0 of 5 runs; `necessary-comment` in 3 of 5 (3 passed); `receipt-review` in 3 of 5 (1 passed); `post-review-comment` in 3 of 5 (0 passed, its output fails the validator).
- L3 (2026-12-10 18:18 CET) [Measured]: the `claude` CLI still answers "You've hit your weekly limit · resets 6am (Europe/Madrid)", cost 0. No real run can start before the reset.
- L4 (2026-12-10) [Inferred, from each case prompt against its description; no run confirms it yet]: each description named what the skill launches, while its case asks for something the body also covers. `adversarial-round`: the case says the adversaries already ran and asks to close the round, and the description only said "Runs". `post-review-comment`: the case asks to render and not post, and the description said "Publishes". `receipt-review`: the case resumes an open receipt for a change someone wants to push, and the description spoke of freezing a candidate. `necessary-comment`: the case says "comment gate" and asks to route verdicts, and the description named the script and the standard. The new lines lead with those words. Dropped from a description, still in the body: the `domain_invariants + dep_boundaries` detail of `adversarial-round`. The `ISO 24495-code` reference of `necessary-comment` exists only in its description, so it stays there.
- L5 (2026-12-10) [Measured]: `adversarial-round` declares 7 MCP tools and its case carries no mock, so the plan says its verdict cannot be `works` unless the run starts the kit's server (`--kit-mcp`); T3 passes that flag. Its trigger count does not depend on it.
- L6 (2026-12-10): `docs/11-skill-evals.md` still states the verdict counts of the earlier batch (8 `works`, 9 `review`); it is updated with T3's numbers, not before, so this branch is not merged until T3 runs.
- L7 (2026-12-10) [Tested]: the first full-suite run on this branch failed on the parent's own change: `necessary-comment` and `post-review-comment` measured 61 tokens (the token cap test counts the quoted value, so a quoted description fits at 236 characters, not 240), and the `not_measured` reasons passed to `skill_eval.py results` did not end with a period, which `test_every_skill_folder_has_a_valid_results_file` requires. Both fixed; `docs_lint.py config/docs-caps.json` does not check the description cap, the `KitTokenCapsTests` tests do.
