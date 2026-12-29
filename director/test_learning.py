import json
import tempfile
import unittest
import wave
from fractions import Fraction
from pathlib import Path

import av
import numpy as np
from PIL import Image

import learn
import paired
import personal
import stems
import title_runs


class Learning(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        self.project = {
            "duration": 20,
            "graphics": [
                [
                    i,
                    i + 0.9,
                    4,
                    "(반응)" if i % 2 == 0 else "오늘 오래 기다렸습니다",
                    ["FakeFont"],
                ]
                for i in range(20)
            ],
        }
        self.visual = {
            "duration": 20,
            "samples": [
                {
                    "state": "layer",
                    "t": i + 0.5,
                    "x": 0.5,
                    "y": 0.45 if i % 2 == 0 else 0.82,
                    "h": 0.09,
                    "w": 0.5,
                    "light": 0.5 if i % 2 == 0 else 0.1,
                    "dark": 0.25,
                    "color": "#ffaa30",
                }
                for i in range(20)
            ],
        }
        self.audio = {
            "length": 20,
            "voice": [1] * 1000,
            "hits": [
                {"t": i + 0.1, "peak": -26, "band": "high"} for i in range(0, 20, 2)
            ],
        }

    def data(self):
        return learn.measure(self.project, self.visual, self.audio)

    def test_grouping(self):
        p = learn.fit([self.data()])
        self.assertEqual(p["director"]["groups"]["short"]["hits"], 10)
        self.assertEqual(p["director"]["groups"]["talk"]["hits"], 0)
        self.assertNotIn("반응", json.dumps(p, ensure_ascii=False))

    def test_holdout(self):
        data = self.data()
        flipped = [{**x, "design": 4, "font": "TEST_ONLY", "y": 0.15} for x in data]
        r = learn.evaluate([data, flipped], self.path)
        self.assertEqual(r["contextual"]["styleAgreement"], 0)
        self.assertNotIn("TEST_ONLY", (self.path / "profile.json").read_text())

    def test_duplicate(self):
        f = self.path / "a"
        f.touch()
        with self.assertRaises(ValueError):
            learn.train([{"clean": f}] * 2, self.path)

    def test_mismatch(self):
        self.project["duration"] = 21
        with self.assertRaises(ValueError):
            self.data()

    def test_missing_layers(self):
        self.visual["samples"] = []
        with self.assertRaises(ValueError):
            self.data()

    def test_placement(self):
        p = learn.fit([self.data()])
        row = {"text": "와!", "start": 0, "end": 10}
        self.assertEqual(personal.select(p["director"], row), p["director"]["all"])
        self.assertEqual(personal.select(p["director"], {"text": "(반응)"})["y"], 0.45)

    def test_effect(self):
        p = learn.fit([self.data()])
        rows = [{"text": "(반응)", "start": 30}, {"text": "(반응)", "start": 45}]
        self.assertEqual(personal.effects(rows, p, 30), {30: (1.1, "high", -26)})
        rows[0]["sound"] = "off"
        self.assertNotIn(30, personal.effects(rows, p, 30))

    def test_change(self):
        a = np.zeros((216, 384, 3), np.uint8)
        b = a.copy()
        b[:30, :80] = 255
        self.assertEqual(paired.compare(a, b)["state"], "quiet")
        b[155:178, 120:230] = 200
        self.assertEqual(paired.compare(a, b)["state"], "layer")
        self.assertEqual(paired.compare(a, 255 - a)["state"], "reject")

    def test_onset(self):
        f = self.path / "audio.wav"
        x = np.zeros(32000, dtype="<i2")
        x[16000:16640] = 12000
        with wave.open(str(f), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", ""))
            w.writeframes(x.tobytes())
        r = stems.measure(f, f, 2)
        self.assertEqual(r["hits"][0]["t"], 1)
        with self.assertRaises(ValueError):
            stems.measure(f, f, 1)

    def test_run_boundaries(self):
        out = self.path
        (out / "cards").mkdir()
        rows = [
            {"start": 10, "end": 90},
            {"start": 90, "end": 91},
            {"start": 92, "end": 201},
        ]
        for i, _ in enumerate(rows, 1):
            Image.new("RGBA", (128, 72), (100, 100, 100, i * 80)).save(
                out / f"cards/{i:04}.png"
            )
        title_runs.titles(out, rows, Fraction(30000, 1001), 128, 72, 230)
        with av.open(str(out / "titles.mov")) as v:
            alpha = [
                int(f.to_ndarray(format="argb")[0, 0, 0]) for f in v.decode(video=0)
            ]
        self.assertEqual(
            alpha, [0] * 10 + [80] * 80 + [160, 0] + [240] * 109 + [0] * 29
        )
