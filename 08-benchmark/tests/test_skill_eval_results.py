"""Tests for `skill_eval.py results`: lib/skill_eval_results.py writes one EVAL-RESULTS.json per skill.

The file is the sanitized summary of a skill's stored eval runs, kept inside its folder. The numbers
and the verdict come from the runner's own `summarize`, `verdict` and `skill_report`; these tests pin
the shape, the `not_measured` state, what is left out, determinism and the refusal of a malformed
store. A last class pins the kit itself: every skill folder holds a valid file. Every command runs
under `python3 -I`; nothing starts `claude`.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
KIT = ROOT.parent
sys.path.insert(0, str(ROOT / "lib"))
import skill_eval  # noqa: E402
import skill_eval_run as runner  # noqa: E402

LIB = ROOT / "lib" / "skill_eval.py"
FIXTURES = ROOT / "tests" / "fixtures" / "skill-evals"
RESULTS = "EVAL-RESULTS.json"
ABSOLUTE = re.compile(r"/(?:Users|home|private|var|tmp|etc|opt)/")
SECRET_DETAIL = "answer text: the refund is capped at /Users/jdoe/work/refund.kt line 4"


def run_record(status, detail=""):
    return {"status": status, "cost_usd": 0.01, "judge_cost_usd": 0.001, "judge_counted": status in ("passed", "judge_rejected"),
            "detail": detail, "tools_called": ["Read", "Skill", "Bash: cat /Users/jdoe/prompt.md"], "mcp_calls": 0}


class ResultsTest(unittest.TestCase):
    """A private kit, evals root and store under one temp folder."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(os.path.realpath(tmp.name))
        self.kit = self.tmp / "kit"
        shutil.copytree(FIXTURES / "kit", self.kit)
        self.root = self.tmp / "evals"
        shutil.copytree(FIXTURES / "good", self.root)
        self.out = self.tmp / "out"

    def store(self, case="smoke-basic", with_runs=("passed",) * 3, without_runs=("judge_rejected",) * 3, detail=""):
        loaded = skill_eval.load_case(self.root / "demo-skill" / case, self.kit)
        digest = skill_eval.case_hash(loaded, self.kit / "02-skills" / "demo-skill")
        record = {"case": loaded["id"], "tier": loaded["tier"], "expected_skills": ["demo-skill"],
                  "hash": digest, "stored_at": "2026-12-01T10:00:00Z", "skill_tokens": 40,
                  "arms": {"with": [run_record(s, detail) for s in with_runs],
                           "without": [run_record(s, detail) for s in without_runs]}}
        runner.save_record(self.out, loaded, digest, record)

    def results(self, *extra):
        args = ["results", "--root", str(self.root), "--kit", str(self.kit), "--out", str(self.out), *extra]
        return subprocess.run([sys.executable, "-I", str(LIB), *args], capture_output=True, text=True)

    def file(self, skill="demo-skill"):
        return self.kit / "02-skills" / skill / RESULTS

    def data(self, skill="demo-skill"):
        return json.loads(self.file(skill).read_text(encoding="utf-8"))


class Summary(ResultsTest):
    def test_a_measured_skill_carries_the_runners_own_numbers_and_verdict(self):
        self.store()
        res = self.results()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        data = self.data()
        self.assertEqual((data["schema"], data["skill"], data["status"]), ("skill-eval-results/v1", "demo-skill", "measured"))
        self.assertEqual((data["verdict"], data["signal"]), ("works", False))
        self.assertEqual(data["reasons"], ["it triggers and the result is better than without it"])
        self.assertEqual((data["with_score"], data["without_score"], data["delta"]), (1.0, 0.0, 1.0))
        self.assertEqual((data["runs_per_arm"], data["triggered"], data["checked"]), (3, 3, 3))
        self.assertEqual(data["arms"]["with"]["passed"], 3)
        self.assertEqual(data["arms"]["without"]["judge_rejected"], 3)
        self.assertEqual((data["cases_measured"], data["cases_selected"]), (1, 2))
        self.assertAlmostEqual(data["spend_usd"], 0.06, places=4)
        self.assertEqual(data["runner_version"], runner.RUNNER_VERSION)
        self.assertEqual(data["thresholds"], runner.THRESHOLDS)

    def test_the_verdict_is_the_one_the_report_computes(self):
        self.store(with_runs=("passed",) * 3, without_runs=("passed",) * 3)
        self.results()
        res = subprocess.run([sys.executable, "-I", str(LIB), "report", "--skill", "demo-skill", "--root", str(self.root),
                              "--kit", str(self.kit), "--out", str(self.out)], capture_output=True, text=True)
        self.assertIn("demo-skill: review", res.stdout)
        self.assertEqual(self.data()["verdict"], "review")
        self.assertIn("changes nothing", self.data()["reasons"][0])

    def test_cases_list_their_state_and_run_statuses_only(self):
        self.store()
        self.results()
        cases = {c["case"]: c for c in self.data()["case_results"]}
        self.assertEqual(sorted(cases), ["demo-skill/core-trigger", "demo-skill/smoke-basic"])
        self.assertEqual(cases["demo-skill/core-trigger"]["state"], "not run")
        self.assertEqual(cases["demo-skill/smoke-basic"]["arms"]["with"], ["passed"] * 3)
        self.assertEqual(sorted(cases["demo-skill/smoke-basic"]), ["arms", "case", "state", "tier"])

    def test_a_skill_with_no_stored_result_is_not_measured_with_a_reason(self):
        res = self.results()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        data = self.data("other-skill")
        self.assertEqual((data["status"], data["verdict"]), ("not_measured", "not measured"))
        self.assertTrue(data["reason"].endswith("."), data["reason"])
        self.assertIn("no stored result", data["reason"])
        self.assertNotIn("with_score", data)

    def test_a_reason_given_for_the_skill_replaces_the_default_one(self):
        res = self.results("--reason", "other-skill=no run yet, the usage limit was reached first.")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.data("other-skill")["reason"], "no run yet, the usage limit was reached first.")

    def test_a_reason_for_a_skill_that_has_a_result_is_refused(self):
        self.store()
        res = self.results("--reason", "demo-skill=because")
        self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
        self.assertFalse(self.file().exists())


class Sanitized(ResultsTest):
    def test_no_path_prompt_answer_or_user_name_reaches_the_file(self):
        self.store(detail=SECRET_DETAIL, with_runs=("passed", "judge_rejected", "passed"))
        self.results()
        text = self.file().read_text(encoding="utf-8")
        for forbidden in ("jdoe", "refund", "answer text", "prompt.md", "Bash", "stored_at", "2026-12-01", str(self.tmp)):
            self.assertNotIn(forbidden, text, forbidden)
        self.assertIsNone(ABSOLUTE.search(text))
        for key in ("detail", "tools_called", "hash", "prompt"):
            self.assertNotIn(f'"{key}"', text)

    def test_a_reason_with_an_absolute_path_is_refused_and_nothing_is_written(self):
        res = self.results("--reason", "other-skill=see /Users/jdoe/notes")
        self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
        self.assertIn("path", res.stderr)
        self.assertFalse(self.file("other-skill").exists())


class Deterministic(ResultsTest):
    def test_the_same_store_gives_the_same_bytes_and_the_file_has_a_fixed_shape(self):
        self.store()
        self.results()
        first = self.file().read_bytes()
        self.results()
        self.assertEqual(self.file().read_bytes(), first)
        text = first.decode("utf-8")
        self.assertTrue(text.endswith("}\n"))
        self.assertEqual(text, json.dumps(json.loads(text), indent=2, sort_keys=True) + "\n")

    def test_the_file_does_not_change_the_hash_of_a_case_or_the_size_of_the_skill(self):
        loaded = skill_eval.load_case(self.root / "demo-skill" / "smoke-basic", self.kit)
        folder = self.kit / "02-skills" / "demo-skill"
        before = skill_eval.case_hash(loaded, folder), runner.skill_tokens(folder)
        (folder / RESULTS).write_text('{"skill": "demo-skill", "padding": "' + "x" * 400 + '"}\n', encoding="utf-8")
        self.assertEqual((skill_eval.case_hash(loaded, folder), runner.skill_tokens(folder)), before)

    def test_a_results_file_deeper_in_the_skill_still_counts(self):
        loaded = skill_eval.load_case(self.root / "demo-skill" / "smoke-basic", self.kit)
        folder = self.kit / "02-skills" / "demo-skill"
        before = skill_eval.case_hash(loaded, folder)
        (folder / "refs").mkdir()
        (folder / "refs" / RESULTS).write_text("{}\n", encoding="utf-8")
        self.assertNotEqual(skill_eval.case_hash(loaded, folder), before)


class MalformedStore(ResultsTest):
    def assert_refused(self, res, needle):
        self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
        self.assertIn(needle, res.stderr)
        self.assertNotIn("Traceback", res.stderr)
        self.assertFalse(self.file().exists() or self.file("other-skill").exists(), "nothing is written when one entry is bad")
        self.assertNotIn(str(self.tmp), res.stderr)

    def bad(self, name, text):
        folder = self.out / "store" / "demo-skill" / "smoke-basic"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")

    def test_an_entry_that_is_not_json_is_named_and_refused(self):
        self.store()
        self.bad(f"deadbeef.v{runner.RUNNER_VERSION}.json", "{not json")
        self.assert_refused(self.results(), "store/demo-skill/smoke-basic/deadbeef")

    def test_an_entry_of_the_wrong_shape_is_named_and_refused(self):
        self.store()
        self.bad(f"cafe.v{runner.RUNNER_VERSION}.json", json.dumps({"arms": {"with": [{"status": "bogus"}], "without": []}}))
        self.assert_refused(self.results(), "cafe")

    def test_an_entry_of_another_runner_version_is_not_read(self):
        self.store()
        self.bad("old.v1.json", "{not json")
        res = self.results()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_a_store_that_is_missing_gives_not_measured_for_every_skill(self):
        res = self.results()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual({self.data(s)["status"] for s in ("demo-skill", "other-skill")}, {"not_measured"})


class TheKit(unittest.TestCase):
    """Every skill folder of this kit holds its stored results, valid and free of absolute paths."""

    def test_every_skill_folder_has_a_valid_results_file(self):
        folders = sorted(p for p in (KIT / "02-skills").iterdir() if (p / "SKILL.md").is_file())
        self.assertGreaterEqual(len(folders), 18)
        for folder in folders:
            with self.subTest(skill=folder.name):
                path = folder / RESULTS
                self.assertTrue(path.is_file(), f"{folder.name} has no {RESULTS}: run `08-benchmark/bin/skill-eval.sh results`")
                text = path.read_text(encoding="utf-8")
                data = json.loads(text)
                self.assertEqual(data["skill"], folder.name)
                self.assertEqual(data["schema"], "skill-eval-results/v1")
                self.assertIn(data["status"], ("measured", "not_measured"))
                self.assertIn(data["verdict"], ("works", "review", "not measured"))
                if data["status"] == "not_measured":
                    self.assertTrue(data["reason"].strip().endswith("."))
                self.assertEqual(text, json.dumps(data, indent=2, sort_keys=True) + "\n")
                self.assertIsNone(ABSOLUTE.search(text), "an absolute path")

    def test_a_skill_with_no_run_is_never_marked_as_working(self):
        for folder in sorted(p for p in (KIT / "02-skills").iterdir() if (p / "SKILL.md").is_file()):
            with self.subTest(skill=folder.name):
                data = json.loads((folder / RESULTS).read_text(encoding="utf-8"))
                # a verdict other than "not measured" needs a stored run, and a stored run always has one
                self.assertEqual(data["status"] == "not_measured", data["verdict"] == "not measured")


if __name__ == "__main__":
    unittest.main()
