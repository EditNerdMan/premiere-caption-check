import csv
import json
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

import spotting as sp


class SpotTests(unittest.TestCase):
    def test_unique(self):
        result = sp.score([{"at": 0.95}, {"at": 1.1}], [{"t": 1}])
        self.assertEqual(
            (result["matched"], result["precision"], result["recall"]), (1, 0.5, 1)
        )

    def test_edges(self):
        self.assertIsNone(sp.score([], [])["precision"])
        self.assertEqual(sp.score([{"at": 0.25}], [{"t": 0}])["matched"], 1)
        with self.assertRaises(ValueError):
            sp.score([{"at": float("nan")}], [])

    def test_skip(self):
        self.assertFalse(sp.onsets(np.zeros(16000), np.full(50, -100)))

    def test_snap(self):
        cues = [{"at": 1.2}]
        self.assertEqual(sp.snap(cues, [[0, 0.98, "", 0.8]])[0]["at"], 1.02)
        self.assertEqual(cues[0]["at"], 1.2)

    def test_reject(self):
        for db, t in [(0, 1), (-22, 2), (-22, "nan")]:
            with self.assertRaises(ValueError):
                sp.decisions(
                    [{"id": 0, "approved": "1", "seconds": t, "gain_db": db}],
                    [{"at": 1}],
                    3,
                )

    def test_changed(self):
        with self.assertRaises(ValueError):
            sp.decisions([], [{"at": 0}], 1)

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "ready.json").write_text(json.dumps({"rate": "25", "frames": 50}))
            for k in ["program", "guide"]:
                with wave.open(str(d / (k + ".wav")), "wb") as f:
                    f.setparams((1, 2, 48000, 0, "NONE", ""))
                    x = np.zeros(96000, dtype="<i2")
                    x[24000:28800] = x[67200:72000] = (
                        np.sin(np.arange(4800) * 0.1) * 15000
                    )
                    f.writeframes(x.tobytes())
            path = d / "guide.wav"
            result = sp.guide(d, path)
            self.assertEqual(len(result["events"]), 2)
            with self.assertRaises(ValueError):
                sp.render(d, path, d / "out")
            with (d / "guide.csv").open(encoding="utf-8-sig") as f:
                data = list(csv.reader(f))
            data[1][4] = "1"
            with (d / "guide.csv").open("w", newline="") as f:
                csv.writer(f).writerows(data)
            sp.render(d, path, d / "out")
            with wave.open(str(d / "out/guide-approved.wav")) as f:
                x = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2")
            self.assertEqual(len(x), 96000)
            self.assertTrue(x[:48000].any())
            self.assertFalse(x[60000:].any())
            data[1][-1] = "unrelated"
            with (d / "guide.csv").open("w", newline="") as f:
                csv.writer(f).writerows(data)
            with self.assertRaisesRegex(ValueError, "Wrong guide sheet"):
                sp.render(d, path, d / "other")
            (d / "ready.json").write_text("{}")
            with self.assertRaises(ValueError):
                sp.render(d, path, d / "out2")
