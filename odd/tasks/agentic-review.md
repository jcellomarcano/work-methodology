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
| T5 | S3 | inline | done (L8, L9) | `feat/agentic-review` pushed to `origin` at f40962e after the independent verifier; not merged to `main` |

## Log

- L1 (2026-12-09, owner): "crea un skill con evals de revision agentica"
- L2 (2026-12-09, owner): "corre, desarrolla, y coloca resultados en de las correidas de todos los evals y dentro de los skills que estan en la metodologia\ny pushea"
- L3 (2026-12-09) [Measured]: the `claude` CLI returns "You've hit your weekly limit · resets Dec 11 at 6am (Europe/Madrid)" for every model, so no eval run and no native review capture can start before the reset. `agentic-review` reads `not_measured` in its results file.
- L4 (2026-12-09, owner, asked where to push because the working tree the skill was first written in has no remote): "Al kit en inglés".
- L5 (2026-12-09) [Tested]: the stored results read 8 `works`, 9 `review` and 1 not measured before and after the results file was left out of the case hash; a rerun of `skill_eval.py results` writes 0 files.
- L6 (2026-12-09) [Measured]: all three installers copied every file of a skill folder except `BUILD.json`, so the results file reached `.claude/skills/`, `.pi/` and the agy plugin until T3. The plugin zip packs a BUILD's `srcs` only and never carried it.
- L7 (2026-12-09) [Assumed]: in the skill, "the owner's request is the consent for one full round" is the agent's reading of how the owner has used the review, not the owner's words.
- L8 (2026-12-09, independent verifier, read-only, baseline 6d7a909 against 5d054ec) [Tested]: S1 PASS, S2 PASS, no blocker; S3 not verified (no remote command run). Installs with the baseline and the head scripts differ only by the new skill and the absent kit-only files on claude, pi and agy; install twice then uninstall restores the repo; a baseline install followed by a head uninstall leaves nothing; owner-placed `EVAL-RESULTS.json` and `BUILD.json` survive. `results` over a copy of the store reproduces the 17 measured files byte for byte and a malformed entry exits 2 writing nothing. Not blocking: `results` against an empty or foreign store rewrites every file as `not_measured`; `check_judge_rows.py` accepts prose in `posted-now.txt` when it names no finding id; `allowed-tools` omits `Skill`, as `receipt-review` does. Of its probes, the hash and malformed-store ones were already tests; the owner-file survival one was added (it fails when the claude installer stops treating the results file as kit-only).
- L9 (2026-12-09): native assess of `origin/main..HEAD` read `risk: high`, `review_due: true` (shell scripts under `03-tools/bin/`). No review started: the reviewer runs on the exhausted credential (L3). Pending for after the reset, on the owner's consent.
- L10 (2026-12-10, owner, to "¿Abro el PR de feat/agentic-review hacia main?"): "haz push directamente y quiero ver los benchmarks". Read as: no pull request; `main` was fast-forwarded from 6d7a909 to 8f2049b and pushed to `origin`. Both full suites had passed at 8f2049b (03-tools 1858 OK with 4 skipped and 2 expected failures, 08-benchmark 656 OK). The native review of L9 and the first real run of the `agentic-review` cases (T4) stay pending.
