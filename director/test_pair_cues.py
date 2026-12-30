import unittest

import numpy as np

import pair_cues as pc
import scene_writer as sw


class PairTest(unittest.TestCase):
    def test_unmatched(self):
        a = np.zeros((12, 144, 256), np.uint8)
        with self.assertRaises(ValueError):
            pc.learn_style(a, 255 - a)
        with self.assertRaises(ValueError):
            pc.overlays(a, a[:-1])

    def test_style(self):
        a = np.zeros((12, 144, 256), np.uint8)
        b = a.copy()
        b[:, 115:123, 50:220] = 255
        self.assertEqual(pc.learn_style(a, b)["lower"], 1)
        b[2:9, 40:55, 30:130] = 255
        self.assertLess(pc.learn_style(a, b)["spacing"], 12)

    def test_hold(self):
        x = np.tile([-6.0, -7.0], 600)
        w = [[i, i + 0.4, "어떻게?", 0.9] for i in range(1, 10)]
        model = pc.fit([(w, x, [1.0, 2.0])])
        self.assertEqual(pc.recover(w, x, [], model), [])
        self.assertFalse(pc.recover(w, x, [], model, [(0, 12)], False))
        extra = pc.recover(w, x, [], model, mixed=False)
        self.assertTrue(extra)
        self.assertTrue(all(not r["play"] for r in extra))
        self.assertFalse(pc.recover(w, np.ones(1200), [], model, mixed=False))

    def test_model_cannot_inject_copy(self):
        group = [[1, 2, "방식에", 0.95], [2, 3, "따라", 0.8], [3, 4, "다릅니다", 1]]
        line = sw.grounded("방식에 따라 999배 성공", group)
        self.assertNotIn("999", line["text"])
        self.assertIn("방식", line["text"])
        self.assertIsNone(sw.grounded("주제", [[1, 2, "주제는", 0.3]]))

    def test_cut(self):
        idea = {"text": "전환의 이유는?", "at": 2, "source": "전환"}
        self.assertEqual(pc.merge_topics([], [idea], [2.25], 10, 6), [])
        self.assertEqual(len(pc.merge_topics([], [idea, idea], [], 10, 6)), 1)

    def test_story(self):
        words = [[1, 1.5, "처음", 1], [1.6, 2.1, "도전", 1]]
        self.assertTrue(pc.write_beats(words, [], 10, []))
        self.assertFalse(pc.write_beats(words + [[2, 3, "사고", 1]], [], 10, []))
        self.assertFalse(pc.write_beats(words, [1.4], 10, []))

    def test_existing_strip(self):
        note = {"cue": [1, 3]}
        box = [0.2, 0.8, 0.6, 0.07]
        rows = [{"t": t, "text": [box]} for t in [1, 1.4, 2]]
        self.assertEqual(pc.screen_guard([note], rows), ([], [note]))
        self.assertEqual(pc.screen_guard([note], rows[:1]), ([note], []))

    def test_repeat(self):
        items = [
            {"text": "왜 " + w + "일까?", "at": t, "source": w}
            for t, w in [(1, "소리"), (30, "시간")]
        ]
        self.assertEqual(len(pc.merge_topics([], items, [], 60, 6)), 1)

    def test_verb_stem(self):
        for word in ["생활하는", "꺼졌다가", "만들어지는"]:
            self.assertIsNone(
                sw.grounded(word, [[1, 2, word, 0.95], [2, 3, "때문입니다", 0.98]])
            )

    def test_callback(self):
        words = [
            [1, 1.4, "바람보다", 1],
            [1.5, 2, "빠르게", 0.9],
            [4, 5, "바람이", 0.9],
            [9, 10, "인정합니다", 0.9],
        ]
        self.assertEqual(pc.write_beats(words, [], 14, [])[0]["signal"], "callback")
        self.assertFalse(pc.write_beats(words, [9.3], 14, []))
        self.assertFalse(pc.write_beats(words[:2] + words[3:], [], 14, []))
        self.assertFalse(
            pc.write_beats(words[:3] + [[6, 7, "사고", 1]] + words[3:], [], 14, [])
        )
