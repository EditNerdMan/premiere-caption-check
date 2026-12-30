import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import show_pass as sp


class DirectorTests(unittest.TestCase):
    def test_silence_decisions(self):
        with patch("edit_pass.propose", return_value=[dict(at=1.055, band="mid")]):

            def judge(words, protected=(), mixed=False):
                return sp.audition(words, [], np.full(150, -8.0), 3, protected, mixed)[
                    0
                ]

            w = [[0.5, 1, "질문?", 0.9]]
            self.assertTrue(judge(w)["play"])
            self.assertFalse(judge(w, [(1.2, 1.4)])["play"])
            self.assertFalse(judge(w, mixed=True)["play"])
            self.assertFalse(judge(w + [[1.36, 2, "답", 1]])["play"])
            self.assertFalse(judge([])["play"])
            self.assertFalse(judge([[0.5, 1, "박수", 1]])["play"])

    def test_source_attack(self):
        with patch("edit_pass.propose", return_value=[dict(at=1, band="mid")]):
            e = np.full(100, -10.0)
            e[50:54] = -3
            self.assertIn(
                "foreground", sp.audition([[0, 0.7, "대사", 1]], [], e, 2)[0]["hold"]
            )

    def test_lock(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "theme.json"
            a = sp.theme(p, [[0, 2, "선수와 감독", 1]])
            b = sp.theme(p, [[0, 2, "문화 전시", 1]])
            self.assertEqual(a, b)
            self.assertEqual(a["name"], "sports")
            self.assertEqual(sp.choose([[0, 2, "문화 전시", 1]])[0], "culture")
            self.assertEqual(sp.choose([])[0], "neutral")
            self.assertEqual(
                sp.choose([[0, 2, "문화 전시 감독 선수", 1]])[0], "neutral"
            )

    def test_no_inference_across_cut(self):
        m = [
            dict(t=t, people=[[0.4, 0.3, 0.2, 0.4, 0.32, 0.1, 0.02, 0]], hands=[])
            for t in (1, 1.25)
        ]
        w = [[1, 2, "내용", 1]]
        self.assertTrue(sp.reactions(w, m, [], 5))
        self.assertFalse(sp.reactions(w, m, [1.1], 5))
        self.assertFalse(sp.reactions([], m, [], 5))
        self.assertFalse(sp.reactions([[1, 2, "사고", 1]], m, [], 5))
        for r in m:
            r["people"] *= 4
        self.assertFalse(sp.reactions(w, m, [], 5))

    def test_hand_action(self):
        m = [dict(t=t, people=[], hands=[[0.3, 0.4, 0.16]]) for t in (1, 1.25)]
        self.assertEqual(
            sp.reactions([[1, 2, "발표", 1]], m, [], 5)[0]["signal"], "hands"
        )
        m[1]["hands"] = []
        self.assertFalse(sp.reactions([[1, 2, "발표", 1]], m, [], 5))
