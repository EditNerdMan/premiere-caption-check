import unittest
import numpy as np

import edit_pass as ep


class EditPassTest(unittest.TestCase):
    def sheet(self, phrase):
        words = [
            [i * 0.4, i * 0.4 + 0.39, w, 0.96] for i, w in enumerate(phrase.split())
        ]
        return [q["cue"][3] for q in ep.beatsheet(words, 30, 400)]

    def test_quantity(self):
        self.assertIn("약 12분", self.sheet("여기서 12분 정도 걸립니다"))

    def test_bound(self):
        self.assertNotIn("약 12분", self.sheet("최대 12분 정도 걸립니다"))

    def test_negative(self):
        self.assertFalse(self.sheet("12분 정도 걸리지 않습니다"))

    def test_particle(self):
        self.assertIn("비용은요?", self.sheet("비용이 어떻게 되세요?"))
        self.assertIn("주소는요?", self.sheet("주소가 어떻게 되세요?"))

    def test_connection(self):
        self.assertIn(
            "침착함 + 흔들리지 않는 자세", self.sheet("침착함이랑 흔들리지 않는 자세.")
        )

    def test_no_silence_hit(self):
        self.assertFalse(ep.propose([], [1, 3, 5], np.zeros(400), 8))

    def test_gap(self):
        x = np.tile([-0.5, -1.4, -2.5, -1.8], 250)
        r = ep.propose([[1.5, 2.8, "talk", 1]], [2, 5, 5.2, 12], x, 20)
        self.assertTrue(r)
        self.assertTrue(all(q["at"] > 3 for q in r))
        self.assertTrue(all(b["at"] - a["at"] >= 4.5 for a, b in zip(r, r[1:])))

    def test_review(self):
        self.assertEqual(
            ep.rewrite([dict(text="설명", check="ASR", start=0, end=44)], 30)[0][
                "decision"
            ],
            "review",
        )
