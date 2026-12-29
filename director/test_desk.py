import unittest
import xml.etree.ElementTree as ET

import desk
import level
import treatment
import writer


class TestDesk(unittest.TestCase):
    def setUp(self):
        self.row = {"text": "최초 10명", "start": 10, "end": 60}
        self.ref = {
            "frame": 10,
            "digest": desk.digest(self.row["text"]),
            "excerpt": self.row["text"],
            "source": "notes",
        }

    def test_exact(self):
        self.assertFalse(desk.assess(self.row, self.ref)[0])
        self.assertTrue(desk.assess(self.row)[0])

    def test_change(self):
        for k, v in [("excerpt", "최초 11명"), ("source", ""), ("digest", "bad")]:
            self.assertTrue(desk.assess(self.row, {**self.ref, k: v})[0])

    def test_hold(self):
        r = dict(self.row, check="speed")
        self.assertTrue(desk.assess(r, self.ref)[0])

    def test_script(self):
        r = dict(self.row, text="어디인가요?")
        labels = [{"frame": 10, "confirmed": False, "speaker": "공개금지"}]

        def run(total, refs=()):
            return desk.rundown([r], writer.script([r], 30, total), labels, 30, refs)

        self.assertFalse(run(65)[1])
        self.assertTrue(run(600)[1])
        self.assertNotIn("공개금지", run(600)[2])
        with self.assertRaises(ValueError):
            run(600, [self.ref, self.ref])

    def test_levels(self):
        self.assertLessEqual(
            level.gain({"integratedLUFS": -30, "truePeakDBTP": -3}), 0.8
        )
        with self.assertRaises(ValueError):
            level.gain({"integratedLUFS": None, "truePeakDBTP": -3})

    def test_svg(self):
        p = {
            "geometry": treatment.learn(
                [[{"track": 2, "y": 0.8, "h": 0.11, "design": 1}] * 5]
            )
        }
        style = treatment.recipe(p, 1, "A")
        self.assertEqual(style["track"], 2)
        svg = treatment.proof({"text": "<script>&"}, style, "A&B")
        self.assertNotIn("<script>", svg)
        ET.fromstring(svg)

    def test_sparse(self):
        r = treatment.rank(
            [{"frame": 0, "beat": "pause"}],
            [{"frame": 0, "at": 1}],
            {"intent": {"pause": {"n": 3, "rate": 1}}},
        )
        self.assertEqual(r[0]["rate"], 0)
        self.assertTrue(r[0]["reviewOnly"])
