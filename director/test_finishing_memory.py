import unittest

import numpy as np

import finishing_memory as fm


class Memory(unittest.TestCase):
    def test_colors(self):
        clean = np.full((7, 100, 200, 3), 130, dtype=np.uint8)
        master = clean.copy()
        master[:, 76:84, 40:160] = 10
        master[:, 77:83, 41:159] = 240
        result = fm.measure(clean, master)
        self.assertEqual(result["edge"], "#0A0A0A")
        self.assertEqual(result["fill"], "#F0F0F0")
        self.assertAlmostEqual(result["center"], 0.8)
        self.assertAlmostEqual(result["height"], 0.06)

    def test_uncertain(self):
        frames = np.zeros((8, 64, 80, 3), dtype=np.uint8)
        with self.assertRaises(ValueError):
            fm.measure(frames, frames)
        with self.assertRaises(ValueError):
            fm.measure(frames, frames[:3])
        with self.assertRaises(ValueError):
            fm.measure(frames, frames + 255)

    def test_archive_beat(self):
        style = {"count": 30, "target": 11, "brackets": 0, "questions": 4}
        words = [
            [i, i + 0.4, w, 0.95]
            for i, w in enumerate(
                ["어제", "보았던", "우산", "근데", "어디에", "우산", "두었지"]
            )
        ]
        self.assertIn("우산", fm.beats(words, [], 10, style)[0]["cue"][3])
        self.assertFalse(fm.beats(words, [6], 10, style))
        words[0][2] = "사고"
        self.assertFalse(fm.beats(words, [], 10, style))

    def test_contrast(self):
        words = [
            [i, i + 0.4, w, 0.98]
            for i, w in enumerate(["학교는", "교육에", "회사는", "장비에", "투자했다"])
        ]
        self.assertEqual(len(fm.contrasts(words, [], 9, {"count": 60})), 1)
        self.assertFalse(fm.contrasts(words, [5], 9, {"count": 60}))
        words[1][3] = 0.3
        self.assertFalse(fm.contrasts(words, [], 9, {"count": 60}))

    def test_veto(self):
        for word, t, cuts, hold in [
            ("부상", 0, [1], "context"),
            ("출발", 0.95, [1], "speech"),
            ("출발", 0, [], "weak-beat"),
            ("출발", 0, [1], None),
        ]:
            refs = [{"text": "도착", "sound": {"at": 1, "support": 5}}]
            fm.filter_sound(refs, [[t, t + 0.25, word, 1]], cuts, {"linked": 4})
            self.assertEqual(refs[0].get("hold"), hold)
            self.assertEqual(bool(refs[0]["sound"]), hold is None)

    def test_reordered(self):
        rng = np.random.default_rng(4)
        frames = rng.integers(0, 255, (50, 46, 80), dtype=np.uint8)
        master = np.roll(frames, 11, axis=0)
        self.assertEqual(fm.match_scene(frames, master, 6)["at"], 11.5)
        self.assertIsNone(fm.match_scene(frames, np.tile(master, (2, 1, 1)), 6))
        self.assertIsNone(fm.match_scene(frames, master, 0))

    def test_specificity(self):
        notes = [
            {"cue": [i, i + 1, "question", text, ""], "source": "과일은 사과"}
            for i, text in enumerate(
                ["왜 사과일까?", "어느 나라의 과일일까요?", "어느 나라의 과일일까요?"]
            )
        ]
        kept, held = fm.guard_copy(notes)
        self.assertEqual(len(kept), 1)
        self.assertEqual(len(held), 2)
