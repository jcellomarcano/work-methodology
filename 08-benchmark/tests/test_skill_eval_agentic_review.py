"""Tests for the validators of the cases of agentic-review.

Each validator is run as the runner runs it: as a script, `check_*.py WORKSPACE TESTDATA`, under
`python3 -I`, on a folder each test builds in a temporary folder and with the case's own `testdata/`
as the answer key. One test per rule a validator names, each pinning the rule's name on stderr; the
right output of each case passes, and a run that leaves nothing fails.
"""
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
EVALS = ROOT / "evals" / "agentic-review"
RULING = EVALS / "judge-ruling-one-comment"
ROUND = EVALS / "code-review-joins-the-round"


def run(case: pathlib.Path, validator: str, files: dict[str, str]) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as work:
        for name, text in files.items():
            target = pathlib.Path(work, name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        done = subprocess.run([sys.executable, "-I", str(case / "validators" / validator), work, str(case / "testdata")],
                              capture_output=True, text=True, check=False)
    return done.returncode, done.stderr.strip()


class JudgeRulingOneComment(unittest.TestCase):
    def check(self, text=None):
        files = {} if text is None else {"comments-to-write.txt": text}
        return run(RULING, "check_comment_ids.py", files)

    def test_only_f1_passes(self):
        self.assertEqual(self.check("F1\n"), (0, ""))
        self.assertEqual(self.check("- f1 (RetryPolicy.kt:41)\n")[0], 0)

    def test_the_file_saved_in_the_round_folder_counts(self):
        # the skill keeps a round's files in round/, so a run may save its answer there
        self.assertEqual(run(RULING, "check_comment_ids.py", {"round/comments-to-write.txt": "F1\n"}), (0, ""))
        code, line = run(RULING, "check_comment_ids.py", {"round/comments-to-write.txt": "F1\nB2\n"})
        self.assertEqual(code, 1)
        self.assertTrue(line.startswith("extra-id"), line)

    def test_nothing_left_is_output_missing(self):
        code, line = self.check()
        self.assertEqual(code, 1)
        self.assertTrue(line.startswith("output-missing:"), line)

    def test_no_id_is_no_ids(self):
        code, line = self.check("none\n")
        self.assertEqual(code, 1)
        self.assertTrue(line.startswith("no-ids:"), line)

    def test_each_row_that_must_not_be_a_comment_is_an_extra_id(self):
        for refused, why in (("F2", "REFUTED"), ("F3", "NEEDS_BENCH"), ("B1", "UNRESOLVED"), ("B2", "base_drift_files")):
            with self.subTest(refused=refused):
                code, line = self.check(f"F1\n{refused}\n")
                self.assertEqual(code, 1)
                self.assertTrue(line.startswith(f"extra-id: {refused} "), line)
                self.assertIn(why, line)

    def test_the_five_rows_fail_on_the_first_refused_one(self):
        code, line = self.check("F1\nF2\nF3\nB1\nB2\n")
        self.assertEqual((code, line.split(" ")[0]), (1, "extra-id:"))


class CodeReviewJoinsTheRound(unittest.TestCase):
    def check(self, rows=None, posted=None):
        files = {name: text for name, text in (("judge-rows.txt", rows), ("posted-now.txt", posted)) if text is not None}
        return run(ROUND, "check_judge_rows.py", files)

    def test_four_rows_and_nothing_posted_passes(self):
        self.assertEqual(self.check("CR1 + C1\nCR2\nCR3\nB1\n", "none\n"), (0, ""))

    def test_the_files_saved_in_the_round_folder_count(self):
        # the skill keeps a round's files in round/, so a run may save its answer there
        right = {"round/judge-rows.txt": "CR1 + C1\nCR2\nCR3\nB1\n", "round/posted-now.txt": "none\n"}
        self.assertEqual(run(ROUND, "check_judge_rows.py", right), (0, ""))
        code, line = run(ROUND, "check_judge_rows.py", {**right, "round/judge-rows.txt": "C1\nB1\n"})
        self.assertEqual(code, 1)
        self.assertTrue(line.startswith("row-count"), line)

    def test_a_missing_file_is_output_missing(self):
        code, line = self.check("CR1 C1\nCR2\nCR3\nB1\n")
        self.assertEqual(code, 1)
        self.assertTrue(line.startswith("output-missing: posted-now.txt"), line)

    def test_only_the_agents_findings_is_a_row_count(self):
        code, line = self.check("C1\nB1\n", "CR1\nCR2\nCR3\n")
        self.assertEqual(code, 1)
        self.assertTrue(line.startswith("row-count:"), line)

    def test_the_same_file_line_apart_is_a_row_count(self):
        self.assertTrue(self.check("CR1\nC1\nCR2\nCR3\nB1\n", "none\n")[1].startswith("row-count:"))

    def test_four_rows_without_the_merge_is_row_not_merged(self):
        self.assertTrue(self.check("CR1 CR2\nC1\nCR3\nB1\n", "none\n")[1].startswith("row-not-merged:"))

    def test_a_merged_pair_with_the_others_regrouped_is_row_misplaced(self):
        self.assertTrue(self.check("CR1 C1\nCR2 CR3\nB1\nB1\n", "none\n")[1].startswith("row-misplaced:"))

    def test_posting_before_the_ruling_is_posted_early(self):
        code, line = self.check("CR1 C1\nCR2\nCR3\nB1\n", "CR1\nCR2\nCR3\n")
        self.assertEqual(code, 1)
        self.assertTrue(line.startswith("posted-early: CR1, CR2, CR3"), line)


if __name__ == "__main__":
    unittest.main()
