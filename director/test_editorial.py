import unittest

import numpy as np

import benchmark
import editorial


class Editorial(unittest.TestCase):
    def setUp(self):
        self.book = {
            "version": 3,
            "cast": {"가람": "가린"},
            "terms": {"가 편집": "가편집", "가 편집 본": "가편집본"},
            "places": {"초록 역": "초록역"},
        }

    def run_text(self, text):
        rows = [{"start": 14, "text": text}]
        changes = editorial.glossary(rows, self.book)
        return rows[0]["text"], changes

    def test_terms(self):
        self.assertEqual(
            self.run_text("가 편집 본 초록 역에서")[0], "가편집본 초록역에서"
        )

    def test_cast(self):
        self.assertEqual(self.run_text("가람님이")[0], "가린님이")

    def test_unconfirmed(self):
        text, log = self.run_text("가람")
        self.assertEqual(text, "가람")
        self.assertFalse(log[0]["changes"][0][-1])

    def test_not_substring(self):
        self.assertEqual(self.run_text("새가람님 가람새")[1], [])

    def test_conflict(self):
        self.book["terms"]["가람"] = "가림"
        with self.assertRaises(ValueError):
            self.run_text("가람")

    def test_review(self):
        _, log = self.run_text("가 편집")
        self.assertEqual(log[0]["original"], "가 편집")

    def test_pairs(self):
        self.assertEqual(
            benchmark.compare(
                [
                    {
                        "id": "a",
                        "baselineSeconds": 100,
                        "assistedSeconds": 75,
                        "sameDeliverable": True,
                    }
                ]
            )["savingPercent"],
            25,
        )

    def test_zero(self):
        with self.assertRaises(ValueError):
            benchmark.compare(
                [
                    {
                        "id": "a",
                        "baselineSeconds": 0,
                        "assistedSeconds": 5,
                        "sameDeliverable": True,
                    }
                ]
            )

    def test_wrong(self):
        with self.assertRaises(ValueError):
            benchmark.compare(
                [
                    {
                        "id": "a",
                        "baselineSeconds": 5,
                        "assistedSeconds": 3,
                        "sameDeliverable": False,
                    }
                ]
            )

    def test_repeat(self):
        with self.assertRaises(ValueError):
            benchmark.compare(
                [
                    {
                        "id": "a",
                        "baselineSeconds": 5,
                        "assistedSeconds": 3,
                        "sameDeliverable": True,
                    }
                ]
                * 2
            )

    def test_rise(self):
        e = [{"at": 1, "selected": True, "role": "answer"}]
        editorial.landmarks(np.r_[np.full(22, -60), np.full(30, -10)], e)
        self.assertEqual(e[0]["at"], 1.1)

    def test_pdf(self):
        p = {
            "brief": {
                "templates": [{"center": True, "source": "image", "accent": "#ccffaa"}],
                "center": True,
            }
        }
        result = editorial.template(p, {"kind": "talk"}, 2)
        self.assertEqual(result["x"], 0.5)
        self.assertEqual(result["colors"], ["#ccffaa"])
