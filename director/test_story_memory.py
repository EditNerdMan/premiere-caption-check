import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import operator_review as op
import story_memory as sm


def beat(at, signal="topic"):
    return {
        "cue": [at, at + 1, "turn", f"테스트 {at}", ""],
        "signal": signal,
        "source": "테스트",
    }


class MemoryTests(unittest.TestCase):
    def test_delay(self):
        w = [
            [1, 1.2, "기록은", 1],
            [1.2, 2, "어떻게?", 1],
            [4, 5, "이어서", 1],
            [7, 8, "기록의", 1],
            [9, 10, "결과는", 0.9],
        ]
        self.assertEqual(sm.remember(w, [], 16)[0]["signal"], "return")
        self.assertFalse(sm.remember(w, [9.5], 16))
        self.assertFalse(sm.remember(w[:2] + w[3:], [], 16))

    def test_denial(self):
        w = [[1, 1.3, "준비는", 1], [1.3, 2, "됐어요?", 1], [2, 2.5, "아니요", 1]]
        self.assertEqual(sm.remember(w, [], 8)[0]["signal"], "denial")
        self.assertFalse(sm.remember(w + [[2.6, 3, "피해", 1]], [], 8))

    def test_twist(self):
        w = [
            [1, 2, "이번에는", 1],
            [2, 3, "우승을", 1],
            [3, 3.5, "당연히", 1],
            [4, 5, "그런데", 1],
            [5, 6, "실패", 1],
        ]
        self.assertEqual(sm.remember(w, [], 12)[0]["signal"], "reversal")
        self.assertFalse(sm.remember(w[:-1], [], 12))

    def test_crosscut(self):
        w = [[1, 2, "아니라", 1], [2, 3, "달리기가", 1], [3, 4, "어려웠다", 1]]
        self.assertEqual(sm.remember(w, [2.1], 8)[0]["cue"][0], 2.1)
        self.assertFalse(sm.remember(w, [2.1, 2.8], 8))

    def test_repeat(self):
        w = [[i, i + 0.4, "그래요?", 1] for i in (1, 2, 3, 4)]
        self.assertEqual(len(sm.remember(w, [], 9)), 1)

    def test_private(self):
        notes = [beat(i * 5) for i in range(5)]
        rows = op.rows_for({"notes": notes})
        with self.assertRaises(ValueError):
            sm.update({}, "a", notes, rows)
        for row in rows[:4]:
            row["state"] = "reject"
        style = sm.update({}, "a", notes, rows)
        self.assertNotIn("테스트", json.dumps(style, ensure_ascii=False))
        self.assertEqual(sm.update(style, "a", notes, rows), style)
        self.assertFalse(sm.personalize(notes, [], [], 50, style, "b")[0])
        self.assertEqual(sm.personalize(notes, [], [], 50, style, "a")[0], notes)
        rows[0].update(state="edit", text="짧게")
        style = sm.update(style, "a", notes, rows)
        self.assertEqual(style["sessions"]["a"]["lengths"], [2])
        self.assertEqual(len(sm.personalize(notes, [], [], 50, style, "b")[0]), 5)

    def test_learn(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            plan = {"notes": [beat(1)], "digest": "a", "design": {"name": "neutral"}}
            rows = op.rows_for(plan)
            rows[0]["state"] = "accept"
            for f, obj in [("local", {"source": tmp}), ("plan", plan), ("votes", rows)]:
                (d / (f + ".json")).write_text(json.dumps(obj))
            with (
                patch("operator_review.fingerprint", return_value="wrong"),
                self.assertRaises(ValueError),
            ):
                sm.learn(d, d / "profile")
            with patch("operator_review.fingerprint", return_value="a"):
                sm.learn(d, d / "profile")
                with self.assertRaises(FileExistsError):
                    sm.learn(d, d / "profile")

    def test_echo(self):
        words = [[1, 2, "바닷가.", 1], [2, 3, "바닷가?", 1], [3, 4, "의외네요", 1]]
        self.assertEqual(sm.remember(words, [], 10)[0]["signal"], "echo")
        self.assertFalse(sm.remember(words[:2], [], 10))
        self.assertFalse(sm.remember(words[1:], [], 10))
