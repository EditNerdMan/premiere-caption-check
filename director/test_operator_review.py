import unittest
from unittest.mock import patch

import numpy as np

import operator_review as op
import show_pass as sp


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.plan = {
            "notes": [
                {"cue": [i, i + 1, "reply", "대답", ""], "source": "근거"}
                for i in (1, 4, 7)
            ],
            "approved_fx": [1],
        }
        self.rows = op.rows_for(self.plan)

    def test_unknown(self):
        self.assertIsNone(op.review(self.plan, self.rows)["operator"]["adoption"])

    def test_accounting(self):
        self.rows[0].update(state="edit", text="답변")
        self.rows[1]["state"] = "reject"
        r = op.review(self.plan, self.rows)
        self.assertEqual(r["operator"]["adoption"], 0.5)
        self.assertEqual(r["approved_fx"], [])
        self.assertEqual(r["script"], [[1, 2, "reply", "답변", ""]])
        self.assertEqual(self.plan["notes"][0]["cue"][3], "대답")

    def test_reject_stale(self):
        for key, value in [
            ("id", 22),
            ("source", "변경"),
            ("state", "bad"),
            ("at", 9),
            ("original", "위조"),
        ]:
            rows = op.rows_for(self.plan)
            rows[0][key] = value
            with self.assertRaises(ValueError):
                op.review(self.plan, rows)
        with self.assertRaises(ValueError):
            op.review(self.plan, self.rows[:-1])

    def test_changed_copy_requires_edit(self):
        self.rows[0].update(state="accept", text="수정")
        with self.assertRaises(ValueError):
            op.review(self.plan, self.rows)

    def test_pause(self):
        for reason, guard in [
            ("speech", "plain-ending"),
            ("question", "preserve-pause"),
            ("cut", "unmarked-cut"),
        ]:
            with patch(
                "edit_pass.propose", return_value=[{"at": 1.1, "reason": reason}]
            ):
                r = sp.audition([[0, 1, "대사", 0.9]], [], np.full(250, -8.0), 5)[0]
                self.assertFalse(r["play"])
                self.assertIn(guard, r["hold"])

    def test_dialogue(self):
        words = [[1, 2, "여기?", 1], [2.1, 2.4, "네", 0.91]]
        self.assertEqual(len(op.turns(words, [], 6, [])), 1)
        self.assertFalse(op.turns(words, [2.6], 6, []))
        self.assertFalse(op.turns(words, [], 6, op.turns(words, [], 6, []))[1:])

    def test_question(self):
        m = [{"t": t, "people": [], "hands": [[0, 0, 0.1]]} for t in [1, 1.25]]
        w = [
            [0.9, 1.1, "가장", 1],
            [1.1, 1.45, "좋은", 1],
            [1.45, 1.6, "선물이", 1],
            [1.6, 1.8, "뭐예요?", 1],
        ]
        self.assertEqual(sp.reactions(w, m, [], 6)[0]["cue"][3], "가장 좋은 선물은?")
        self.assertFalse(sp.reactions([[0, 1, "안녕하세요", 1]] + w, m, [], 6))

    def test_contradiction(self):
        m = [
            {"t": t, "people": [[0.4, 0.3, 0.2, 0.4, 0.32, 0.1, 0.02, 0]], "hands": []}
            for t in (1, 1.25)
        ]
        self.assertIn(
            "어쩌지", sp.reactions([[1, 2, "어떡해", 0.95]], m, [], 6)[0]["cue"][3]
        )
        self.assertFalse(sp.reactions([[1, 2, "큰일 났어 사고", 0.95]], m, [], 6))
