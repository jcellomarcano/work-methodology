# Feature: agentic-review

**Objective.** The kit gains the `agentic-review` skill with its BUILD and eval cases, every skill folder carries the stored results of its eval runs, and the branch is pushed. Branch `feat/agentic-review` from `origin/main` 6d7a909. Strategy `ask-on-risk`. Runners: `cd 03-tools && METODO_MEMORY=off python3 -m unittest discover tests` and the same under `08-benchmark`.

## Specs

- **S1 Agentic review skill with evals.** Owner: "crea un skill con evals de revision agentica". A kit skill for the review the owner calls "revision agentica" (their prompts: "haz /code-review y revision agentica a este pr", "hagamos /code-review y revision con los agentes de la metodologia"): `pr_scope` fixes the scope, both adversaries attack in parallel on the same facts, the judge rules every row (the `/code-review` ones too), only CONFIRMED rows on a PR file become comments, and the reviewer never edits or publishes. It ships with a `BUILD.json` and at least one case whose validator can fail.
- **S2 Results of every eval run inside the skills.** Owner: "corre, desarrolla, y coloca resultados en de las correidas de todos los evals y dentro de los skills que estan en la metodologia". Every `02-skills/<skill>/` holds `EVAL-RESULTS.json`, written by the kit from its stored results with the runner's own verdict logic. Assumption: the file is a sanitized summary (no absolute path, prompt, answer or user name). Assumption: it is a kit source file like `BUILD.json`, so it is never installed into a target repo nor packed into a plugin.
- **S3 Push.** Owner: "y pushea", and to "¿A qué remoto pusheo feat/revision-agentica?": "Al kit en inglés". The feature branch is pushed to `origin`; merging to `main` stays the owner's decision.

## Tasks

| ID | Specs | Route | Status | Evidence |
|---|---|---|---|---|
| T1 | S1 | delegated (context backstop) | done | `02-skills/agentic-review/` (SKILL.md, BUILD.json), cases `judge-ruling-one-comment` and `code-review-joins-the-round`, 12 validator tests; RED installer drift test, then GREEN |
| T2 | S2 | delegated (context backstop) | done | `skill_eval.py results`, `08-benchmark/lib/skill_eval_results.py`, 17 tests (RED 27 failures and 5 errors, then GREEN), `EVAL-RESULTS.json` in 18 skills; the case hash and the skill size leave the results file out |
| T3 | S2 | delegated, then inline for the third installer | done | the three installers and the doctor treat `EVAL-RESULTS.json` as kit-only; RED on four new tests, then GREEN; differential install: only the results files differ |
| T4 | S2 | blocked until 2026-12-11 06:00 Europe/Madrid (L3) | pending | first real run of the `agentic-review` cases and any rerun; `--real` is the only flag that spends |
| T5 | S3 | inline | pending | push of `feat/agentic-review` to `origin` after the independent verifier |

## Log

- L1 (2026-12-09, owner): "crea un skill con evals de revision agentica"
- L2 (2026-12-09, owner): "corre, desarrolla, y coloca resultados en de las correidas de todos los evals y dentro de los skills que estan en la metodologia\ny pushea"
- L3 (2026-12-09) [Measured]: the `claude` CLI returns "You've hit your weekly limit · resets Dec 11 at 6am (Europe/Madrid)" for every model, so no eval run and no native review capture can start before the reset. `agentic-review` reads `not_measured` in its results file.
- L4 (2026-12-09, owner, asked where to push because the working tree the skill was first written in has no remote): "Al kit en inglés".
- L5 (2026-12-09) [Tested]: the stored results read 8 `works`, 9 `review` and 1 not measured before and after the results file was left out of the case hash; a rerun of `skill_eval.py results` writes 0 files.
- L6 (2026-12-09) [Measured]: all three installers copied every file of a skill folder except `BUILD.json`, so the results file reached `.claude/skills/`, `.pi/` and the agy plugin until T3. The plugin zip packs a BUILD's `srcs` only and never carried it.
- L7 (2026-12-09) [Assumed]: in the skill, "the owner's request is the consent for one full round" is the agent's reading of how the owner has used the review, not the owner's words.
