import unittest

import editor_memory as em
import local_writer as lw


class TestEvidence(unittest.TestCase):
    def test_visible(self):
        self.assertFalse(em.person_visible([], 1, 2))
        self.assertFalse(em.person_visible([{"t": 2, "people": [1]}], 1, 2))
        self.assertTrue(em.person_visible([{"t": 1, "people": [1]}], 1, 2))

    def test_reject(self):
        self.assertTrue(em.reject("간식 시간", "간식도 없네", ["간식 시간"]))
        self.assertTrue(em.reject("없는 행동", "오늘은", []))
        self.assertTrue(em.reject("대답이 없다", "대답이 없다", []))

    def test_matching(self):
        r = {"at": 1, "end": 3, "text": "오늘은 간식"}
        box = {"rect": [0, 0, 1, 1], "confidence": 0.9, "text": "오늘은 간식"}
        self.assertIsNone(em.match_card(r, {"time": 3, "boxes": [box]}))
        self.assertIsNone(em.match_card(r, {"time": 2, "boxes": [box, box]}))
        self.assertEqual(em.match_card(r, {"time": 2, "boxes": [box]}), box["rect"])

    def test_choices(self):
        self.assertFalse(lw.choices("일반 설명"))
        self.assertEqual(len(lw.choices("깜빡... 깜빡 했다")), 2)

    def test_audio(self):
        row = {"text": "어머!", "at": 2}
        sound = {
            "at": 2.1,
            "asset": "딱.wav",
            "levels": [
                {
                    "component": "Internal Volume",
                    "variable": False,
                    "keys": [],
                    "current": 0.08,
                }
            ],
        }
        profile = em.learn({str(i): ([row], [sound]) for i in range(3)})
        scene = {"at": 2, "speech": False, "sensitive": False, "uncertain": False}
        q = em.advise(profile, row["text"], scene, False)
        self.assertFalse(q["play"])
        self.assertFalse(q["hold"])
        self.assertEqual(q["evidence"]["family"], "tap")
        self.assertAlmostEqual(q["evidence"]["offset"], 0.1)
        self.assertEqual(q["evidence"]["raw_volume"], 0.08)
        self.assertIn("mixed", em.advise(profile, row["text"], scene, True)["hold"])
        self.assertIn("weak evidence", em.advise({}, row["text"], scene, False)["hold"])

    def test_cut_negatives(self):
        times = [2, 12, 22, 32]
        pairs = [{"at": t, "master": t + 1} for t in times]
        events = [{"at": t + 1.1, "band": "low", "peak": -14} for t in times[:3]]
        profile = em.learn_cuts(pairs, events, times, [], [])
        rows = em.cut_review(profile, [5, 6], [], [])
        self.assertEqual(len(rows), 1)
        self.assertAlmostEqual(rows[0]["at"], 5.1)
        self.assertEqual(rows[0]["rate"], 0.75)
        self.assertFalse(rows[0]["play"])
