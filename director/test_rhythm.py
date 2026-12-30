import json
import tempfile
import unittest
import wave
import zipfile
from fractions import Fraction
from pathlib import Path

import producer
import rhythm
import soundstage
import studio


class TestTiming(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"start": 200 * i, "end": 200 * i + 50, "text": "설마?"} for i in range(15)
        ]
        self.labels = [
            {"frame": r["start"], "role": "question", "speaker": "A", "confirmed": True}
            for r in self.rows
        ]
        hits = [{"t": r["start"] / 25 + 0.3, "band": "high"} for r in self.rows]
        self.ep = ("a", self.rows, self.labels, hits, 25)

    def test_holdout(self):
        model = rhythm.train([self.ep])
        self.assertNotIn("설마", json.dumps(model, ensure_ascii=False))
        cues = rhythm.select(self.rows, self.labels, 25, model, 4)
        self.assertEqual(len(cues), 4)
        self.assertTrue(
            all(
                c["reviewOnly"] and abs(c["at"] - c["frame"] / 25 - 0.3) < 0.001
                for c in cues
            )
        )

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            rhythm.train([self.ep, self.ep])

    def test_empty(self):
        with self.assertRaises(ValueError):
            rhythm.train([])

    def test_role(self):
        self.assertEqual(rhythm.moment("설마?", "talk"), "surprise")
        self.assertEqual(rhythm.moment("하지만", "talk"), "turn")

    def test_speaker(self):
        self.labels[1]["overlap"] = True
        self.labels[2]["confirmed"] = False
        producer.assign(self.rows, self.labels, {"A": 4})
        self.assertEqual(self.rows[0]["design"], 4)
        self.assertNotIn("design", self.rows[1])
        self.assertNotIn("design", self.rows[2])

    def test_hold(self):
        self.rows[0]["check"] = "ASR"
        self.assertEqual(next(producer.paper(self.rows, self.labels, 25))["frame"], 200)

    def test_missing(self):
        with self.assertRaises(ValueError):
            list(producer.paper(self.rows, self.labels[1:], 25))

    def test_template(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "a.mogrt"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("definition.json", '{"clientControls":[{"type":4}]}')
            self.assertEqual(producer.inventory(path)["controls"][0]["type"], 4)

    def test_stems_and_tail(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            for name in ["program", "room", "bed", "fx"]:
                with wave.open(str(d / (name + ".wav")), "wb") as f:
                    f.setparams((1, 2, 48000, 0, "NONE", ""))
                    f.writeframes(b"\x00\x10" * 719118)
            studio.align_tail(d, 449, Fraction(30000, 1001))
            x = soundstage.mix(
                d / "program.wav",
                d / "bed.wav",
                d / "fx.wav",
                d / "mix.wav",
                d / "room.wav",
            )
            self.assertEqual(x["frames"], 719119)
            with wave.open(str(d / "mix.wav")) as f:
                self.assertEqual(f.getnchannels(), 2)
