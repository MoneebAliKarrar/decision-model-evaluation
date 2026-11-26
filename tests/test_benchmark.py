import json
from pathlib import Path
import unittest
from unittest.mock import patch

from benchmark import Decision, Entry, evaluate, retrieve, select


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "synthetic.json"
        fixture = json.loads(path.read_text(encoding="utf-8"))
        cls.catalog = [Entry(**entry) for entry in fixture["catalog"]]
        cls.cases = {case["id"]: case for case in fixture["cases"]}

    def test_duplicate_name_requires_context(self):
        self.assertEqual(select("Find Blue Lamp", self.catalog), Decision("clarify"))
        self.assertEqual(
            select("Find Blue Lamp in Linen Hall", self.catalog),
            Decision("select", frozenset({"item-b"})),
        )

    def test_retrieval_is_deterministic_and_capped(self):
        result = retrieve("Find Blue Lamp", list(reversed(self.catalog)), 1)
        self.assertEqual([entry.id for entry in result], ["item-a"])
        scores = evaluate(self.catalog, [self.cases["ambiguous"]], "direct", 1)
        self.assertEqual(scores["clarify"], "0/1")

    def test_multiple_recognition_and_exact_ids_are_separate(self):
        wrong_pair = Decision("multiple", frozenset({"item-a", "item-c"}))
        with patch("benchmark.select", return_value=wrong_pair):
            scores = evaluate(self.catalog, [self.cases["pair"]], "baseline", 4)
        self.assertEqual(scores["multiple_recognized"], "1/1")
        self.assertEqual(scores["multiple_exact"], "0/1")
        self.assertEqual(scores["candidate_recall"], "2/2")

    def test_kind_filter_can_remove_a_required_target(self):
        case = [self.cases["cross-kind"]]
        direct = evaluate(self.catalog, case, "direct", 4)
        two_step = evaluate(self.catalog, case, "two-step", 4)
        self.assertEqual((direct["candidate_recall"], direct["multiple_exact"]), ("2/2", "1/1"))
        self.assertEqual((two_step["candidate_recall"], two_step["multiple_exact"]), ("1/2", "0/1"))

    def test_fixture_totals(self):
        for mode, expected in {"baseline": "7/8", "direct": "7/8", "two-step": "6/8"}.items():
            with self.subTest(mode=mode):
                result = evaluate(self.catalog, list(self.cases.values()), mode, 4)
                self.assertEqual(result["exact"], expected)
