import json
import unittest
from pathlib import Path

from evaluator import evaluate, score_answer


class EvalLabTests(unittest.TestCase):
    def test_distinguishes_generation_from_retrieval(self):
        requirements = {"page size": ["page_size"], "token": ["resume_token"]}
        partial = score_answer("Set page_size.", ["Set page_size and resume_token."], requirements)
        self.assertEqual(partial["answer_coverage"]["score"], 0.5)
        self.assertEqual(partial["evidence_coverage"]["score"], 1)
        unsupported = score_answer("Set page_size and resume_token.", ["Set page_size."], requirements)
        self.assertEqual(unsupported["answer_coverage"]["score"], 1)
        self.assertEqual(unsupported["support_for_matched_requirements"]["score"], 0.5)

    def test_boundary_and_unsupported_score(self):
        result = score_answer("old_resume_token", [], {"token": ["resume_token"]})
        self.assertEqual(result["answer_coverage"]["score"], 0)
        self.assertIsNone(result["support_for_matched_requirements"]["score"])

    def test_repeat_agreement_and_summary(self):
        cases = json.loads(Path(__file__).with_name("examples.json").read_text())
        report = evaluate(cases)
        self.assertEqual(report["summary"][0]["mean_case_answer_coverage"], 0.625)
        self.assertEqual(report["summary"][1]["mean_case_answer_coverage"], 1)
        repeated = [v["coverage_agreement"] for v in report["results"] if v["system"] == "baseline"]
        self.assertEqual(repeated, [0.5, 1])

    def test_duplicate_case_rejected(self):
        cases = json.loads(Path(__file__).with_name("examples.json").read_text())
        with self.assertRaisesRegex(ValueError, "unique"):
            evaluate([cases[0], cases[0]])


if __name__ == "__main__":
    unittest.main()
