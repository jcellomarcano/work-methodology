# Skill evals: does this skill work?

One command answers it per skill: `works`, `review` or `not measured`, with why. It runs fixed cases with and without the skill on Claude Code's `claude plugin eval` and scores them itself.

All 18 skills have a BUILD and a case [Tested: `03-tools/bin/skill-build.sh test --all`]. At five runs per arm eight read `works`, nine `review`, and `agentic-review` has no run yet (sections 6, 7); the nine cases with mocks reran after they changed. The whole kit against plain Claude Code: [09-measurement.md](09-measurement.md). Tags as in `08-benchmark/METRICS.md`.

## 1. The two files you write

- A BUILD, `02-skills/<skill>/BUILD.json`, one per skill: what it ships and what it needs from the kit. Checked by `03-tools/bin/skill-build.sh test`.
- A case, `08-benchmark/evals/<skill>/<case>/case.json`, any number: one task and how its result is checked. Checked by `08-benchmark/lib/skill_eval.py validate`.

## 2. A BUILD

Every skill declares the same five targets. Copy `02-skills/change-card/BUILD.json` and edit `deps`.

| Target | PASS when | SKIP when |
|---|---|---|
| `agent_skill` | every file in `srcs` exists, and `deps` names the MCP tools of its `allowed-tools` line plus each kit file it calls | never |
| `validate_skill_test` | the front matter is well formed and `name` is the folder | never |
| `py_type_test` | a strict type check accepts its Python | no Python, or no checker installed |
| `py_test` | the declared unittest modules pass | none declared |
| `eval_suite` | every case of the skill is valid | it has no case |

A SKIP is no pass.

```bash
03-tools/bin/skill-build.sh test --all  # per target: PASS, FAIL or SKIP and why
03-tools/bin/skill-build.sh test change-card --no-cache  # one skill, no cache
03-tools/bin/skill-build.sh build change-card  # the zip, in the tools folder's out/skill-build/dist/
```

The zip is the plugin the eval runs: what is measured is what ships. `BUILD.json` and `EVAL-RESULTS.json` are neither packed nor installed.

## 3. A case

| Piece | What it is |
|---|---|
| `prompt.md` | what a user would type; it does not name the skill |
| `case.json` | the tier (`smoke`, `core`, `deep`), `expected_skills`, `setup.files`, `validators`, `expectations`, limits |
| `setup/` | files the run starts from |
| `testdata/` | the answer key, never given to the run: a run that reads it is `cheated` |
| `validators/` | scripts that compare the files the run left with `testdata/`; exit 0 passes |
| `mocks/` | optional `mocks/metodo/<tool>.md`, the eval tool's own format: the real server's answer on the scenario's data, in both arms, no server. It fits only a tool whose answer does not depend on what the run changes; a declared tool with no mock is unavailable to a mocked run. Nine cases carry mocks |

To write one, copy `08-benchmark/evals/post-review-comment/smoke-render/`. Run its validator by hand on a wrong output first: a case that cannot fail measures nothing.

## 4. The commands

```bash
08-benchmark/bin/skill-eval.sh list  # each skill, its cases and tiers
08-benchmark/bin/skill-eval.sh validate  # every case is valid
08-benchmark/bin/skill-eval.sh run change-card  # its plan; several names, or --all
08-benchmark/bin/skill-eval.sh run --all --kit-mcp --real --max-cost-usd 0.25
08-benchmark/bin/skill-eval.sh report  # the verdicts from stored results
08-benchmark/bin/skill-eval.sh results  # write each skill's EVAL-RESULTS.json
```

- `--real` is the only flag that spends. It prints its ceiling first (USD 0.50 a skill by default) [Measured: `08-benchmark/lib/skill_eval_run.py`].
- `--kit-mcp` starts this checkout's MCP server for a skill that declares its tools, as 15 of the 18 do [Measured: the `deps` of each `BUILD.json`], and has no mock. It runs as you, outside the tool's sandbox. A skill with mocks answers from them under any flag, so `run --all --kit-mcp --real` runs all; the plan says which. With a server, mocks or `--kit-plugin` (section 8) the tool runs twice on one ceiling: the arm without the skill is the plugin less its folder, so it keeps the tools.
- `results` writes `02-skills/<skill>/EVAL-RESULTS.json`: the runner's counts, scores, spend and verdict, no path, prompt, answer or timestamp. No stored result reads `not_measured` and why; a malformed entry stops it. The case hash leaves it out.
- A case reruns only when its files, the skill's, the plugin's or the settings (model, judge, runs, server, form) change; `--no-cache` forces it.

## 5. Reading the verdict

A run passes three scorers in order: the skill was invoked, the validators pass, an independent model accepts the answer. A later one counts only after the earlier ones pass.

| The report says | It means | What to do |
|---|---|---|
| `works`: the result is better than without it | it triggered and passed more often than without it | keep it; confirm with `--runs 3` |
| `review`: it does not trigger when it should | the agent never called it | rewrite its `description` |
| `review`: changes nothing | the same score with and without it | shrink or cut it, or harden the case |
| `review`: the result is worse than without it | it hurts on this case | read the run's line under the case, fix the steps |
| `review`: its output fails a validator | the files it left are wrong | fix the skill, or a strict validator |
| `review`: the judge rejects it | the answer misses an expectation | fix the output, or reword the expectation |
| `not measured` | nothing stored, the run failed, every run cheated, or no MCP tools | the reason names what to run next |

`[signal]` beside a verdict means fewer than three scored runs per arm. The limits: a trigger, validator and judge rate of 0.8, a difference of 0.1 [Measured: `THRESHOLDS` in `08-benchmark/lib/skill_eval_run.py`]. A run that did not pass lists the tools it called: its trace is deleted once scored.

## 6. What a run costs, and what leaves your machine

| Run, model and judge `haiku` | USD | Verdict |
|---|---|---|
| 17 skills, five per arm, before the mocks | 1.42 | 7 `works`, 10 `review` |
| run 10: the nine cases with mocks, five per arm | 0.64 | with the eight stored: 8 `works`; 9 `review`: 3 do not always trigger, 5 trigger and fail, 1 does no better than without |

Source: the `spend:` lines, 2026-11-24, in `odd/research/skill-evals-bench-2026-11/`, whose README has the table per skill [Tested]. One run per arm cost USD 0.007 to 0.013.

The eval tool publishes its HTML report to claude.ai by default. The kit passes `--no-publish` on every command line; a test fails without it [Tested: `08-benchmark/tests/test_skill_eval_run.py`]. Never call `claude plugin eval` by hand without it. Each run is a session on your credential; results stay in the tools folder's `out/skill-evals/`.

## 7. What is not measured yet

| Gap | State | Tag |
|---|---|---|
| A run of `agentic-review` | none: the weekly usage limit was reached on 2026-12-09 first | Measured |
| A verdict beyond one case | every skill but `agentic-review` (two, unrun) has one, on one model, `haiku` | Measured |
| A steady verdict at three runs | 0.8 needs three of three, so one judge vote flips it; five held for `change-card` | Tested |
| Live tool calls and role agents | nine cases begin at the skill's first step through mocks; nine carry none: `change-card` and `human-reply` (the tool reruns on the file the run rewrites), `adversarial-round` (the answer differs per document), `benchmark-release` (its arguments are the measure), `harness-benchmark` (it starts with its own script), `human-review`, `init-kit`, `post-review-comment` (no kit tool in their text), `agentic-review` (its cases begin at the judge's rulings). Role agents are still not exercised | Tested |
| `--kit-plugin` with the server in both arms | stub tests only; `--kit-mcp` has a real run | Unknown |
| Why the shell calls of `post-review-comment` failed | a stored result keeps tool names, not commands | Unknown |
| Strict typing of a skill's Python | no checker installed; the command lines in `03-tools/lib/skill_build.py` are unverified | Measured |
| A forbidden file read unseen | `cheated` needs a call naming it or a result showing 12+ characters of a line; a count or a hash is not seen | Tested |

## 8. The kit plugin

The package per skill stays the unit evaluated, but carries no server. One more target packs the kit as one plugin, `metodo`: every skill, the server under `tools/`, and each tool name as the plugin exposes it. Use it to hand the skills over, or to measure a skill as it ships (`run --kit-plugin`; the report names the form). Limits: the server writes under the plugin's `tools/out`, which an update replaces, and no one setting moves it [Measured: `03-tools/mcp/registry.py`]; its config is the kit's default; hooks and role agents are not in it; it is unpublished.

```bash
03-tools/bin/skill-build.sh build --kit-plugin --out <dir>  # <dir>/metodo/: the zip (same bytes each time) and marketplace/
claude plugin validate <dir>/metodo/marketplace/plugins/metodo --strict
claude plugin marketplace add <dir>/metodo/marketplace && claude plugin install metodo@metodo-kit  # the user's two; the kit never runs them
```
