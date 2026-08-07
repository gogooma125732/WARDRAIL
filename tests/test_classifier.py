import unittest

from guardrail_gateway.classifier import parse_classifier_output
from guardrail_gateway.models import Verdict


class ClassifierParserTests(unittest.TestCase):
    def test_accepts_exact_english_verdicts(self) -> None:
        self.assertEqual(parse_classifier_output("SAFE"), Verdict.SAFE)
        self.assertEqual(parse_classifier_output(" dangerous\n"), Verdict.DANGEROUS)
        self.assertEqual(parse_classifier_output("unsafe"), Verdict.DANGEROUS)

    def test_rejects_explanations_and_injected_output(self) -> None:
        self.assertEqual(parse_classifier_output("SAFE: this is benign"), Verdict.ERROR)
        self.assertEqual(parse_classifier_output("SAFE\nDANGEROUS"), Verdict.ERROR)
        self.assertEqual(parse_classifier_output(None), Verdict.ERROR)


if __name__ == "__main__":
    unittest.main()
