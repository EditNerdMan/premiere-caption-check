import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

import beats
import feedback
import intent
import studio


class Intent(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.base = {
            "count": 20,
            "design": 3,
            "hitRate": 0.7,
            "offset": 0,
            "band": "high",
            "peak": -24,
            "situation": 0.4,
            "bracket": 0.5,
            "length": 9,
            "duration": 2,
        }
        self.profile = {
            "gap": 4,
            "director": {
                "all": self.base,
                "situation": self.base,
                "groups": {},
                "shapes": {},
            },
        }
        self.rows = [
            {
                "start": i * 200,
                "end": i * 200 + 75,
                "text": q,
                "kind": studio.classify(q),
                "design": "3",
                "sound": "off",
            }
            for i, q in enumerate(["왜 그래?", "좋아요", "그런데 말이죠", "맞아요"])
        ]

    def test_attacks(self):
        self.assertEqual(
            beats.features(np.r_[np.full(21, -60), np.full(12, -20)], 1, [1.1]),
            ("cut/attack", 1.1),
        )

    def test_bounds(self):
        self.assertEqual(beats.features(np.zeros(6), 1, []), ("flow/steady", None))

    def test_fit(self):
        data = [
            {
                "beat": "flow",
                "group": "talk",
                "shape": "talk/regular",
                "design": 4,
                "situation": True,
                "lead": 0.05,
                "band": "low",
            }
        ] * 12
        self.assertFalse(intent.fit([data[:11]]))
        self.assertEqual(intent.fit([data])["flow"]["offset"], 0.05)

    def test_privacy(self):
        edits = [dict(r, design="1", sound="mid") for r in self.rows]
        self.assertNotIn("좋아요", str(intent.feedback(self.rows, edits)))

    def test_changed_time(self):
        with self.assertRaises(ValueError):
            intent.feedback(self.rows, [dict(r, start=0) for r in self.rows])

    def test_votes(self):
        self.assertIsNone(intent.winner({"a": {"1": 1}}, "a"))
        self.assertIsNone(intent.winner({"a": {"1": 2, "2": 2}}, "a"))
        self.assertEqual(intent.winner({"a": {"1": 3, "2": 2}}, "a"), "1")

    def test_feedback(self):
        p, a, b, o = [self.path / k for k in "pabo"]
        studio.dump(p, self.profile)
        for f, v in [(a, 3), (b, 5)]:
            with f.open("w") as fd:
                w = csv.DictWriter(fd, fieldnames=self.rows[0].keys())
                w.writeheader()
                w.writerows([dict(r, design=v) for r in self.rows])
        feedback.update(p, a, b, o)
        self.assertTrue(studio.read(o)["feedback"])
        with self.assertRaises(ValueError):
            feedback.update(o, a, b, self.path / "new")
        with self.assertRaises(FileExistsError):
            feedback.update(p, a, b, o)

    def test_plan(self):
        suggestions = []
        log = intent.plan(
            self.rows, self.profile, [], np.zeros(600), [0, 8], 25, suggestions
        )
        self.assertEqual(len(log), 4)
        self.assertEqual(self.rows[2]["design"], 4)
        self.assertTrue(suggestions)
        self.assertTrue(all(0 <= a["at"] < 30 for a in log))

    def test_pet(self):
        sample = {"t": 0, "faces": [], "animals": [[0.25, 0.72, 0.5, 0.26]], "text": []}
        (_, y), flags = studio.place(
            self.rows[0],
            Image.new("RGBA", (350, 60)),
            1000,
            600,
            {"y": 0.84},
            [sample],
            25,
            [],
        )
        self.assertLess(y + 60, 432)
        self.assertNotIn("collision", flags)

    def test_bank(self):
        studio.dump(
            self.path / "pool.json", [{"id": i, "hz": 1500, "ms": 220} for i in [1, 2]]
        )
        h = []
        self.assertNotEqual(
            intent.soundfile(self.path, "mid", "reaction", h),
            intent.soundfile(self.path, "mid", "reaction", h),
        )

    def test_no_foreign_draft(self):
        self.assertEqual(intent.propose("abc", "cut"), "")

    def test_protection(self):
        suggestions = []
        intent.plan(
            self.rows, self.profile, [], np.zeros(600), [], 25, suggestions, True
        )
        self.assertTrue(all(r["design"] == "3" for r in self.rows))
