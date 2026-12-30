import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

import conform
import roughcut
import soundstage


class Cut(unittest.TestCase):
    def setUp(self):
        self.span = {"start": 2, "end": 8, "offset_s": 1.5}
        self.row = {
            "start": 125,
            "end": 150,
            "fxSeconds": 6.1,
            "text": "어디로 가나요?",
            "kind": "question",
        }

    def move(self, r, spans=None):
        return conform.relocate([r], {"spans": spans or [self.span]}, 25, 250)

    def test_move(self):
        ok, bad = self.move(self.row)
        self.assertEqual((ok[0]["start"], ok[0]["fxSeconds"], bad), (88, 4.6, []))
        self.assertEqual(self.row["start"], 125)

    def test_cut(self):
        self.assertEqual(self.move({**self.row, "fxSeconds": 10})[0], [])

    def test_repeat(self):
        self.assertEqual(self.move(self.row, [self.span, self.span])[0], [])

    def test_overlap(self):
        self.assertEqual(
            len(conform.relocate([self.row] * 2, {"spans": [self.span]}, 25, 250)[1]), 1
        )

    def test_context(self):
        title = roughcut.suggest([self.row], [{"role": "question"}], 25)[0]
        self.assertTrue(title["reviewOnly"])
        self.assertEqual(title["text"], self.row["text"])

    def test_flagged(self):
        self.assertFalse(
            roughcut.suggest([{**self.row, "check": "ASR"}], [{"role": "question"}], 25)
        )

    def test_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, o, m = [Path(tmp) / n for n in ("a", "b", "o", "m")]
            for p, n in [(a, 1000), (b, 2200)]:
                with wave.open(str(p), "wb") as f:
                    f.setparams((1, 2, 48000, 0, "NONE", ""))
                    f.writeframes(np.full(48000, n, dtype="<i2").tobytes())
            stats = conform.splice(
                a, b, o, [{"start": 0.2, "end": 0.7, "offset_s": 0.1}], 0
            )
            self.assertEqual(stats["sourceFrames"], 24000)
            with wave.open(str(o)) as f:
                self.assertEqual(
                    np.frombuffer(f.readframes(48000), "<i2")[[0, 24000, -1]].tolist(),
                    [1000, 2200, 1000],
                )
            self.assertGreater(soundstage.mix(a, b, o, m)["fxDuckedBlocks"], 0)

    def test_split(self):
        row = {
            **self.row,
            "start": 0,
            "end": 100,
            "text": "가나다라마바사아자차카 타파하가나다라마바사아자",
        }
        result = roughcut.split_long([row], [[2, 2.3, "타파", 0.9]], 25)
        self.assertEqual([r["start"] for r in result], [0, 50])
        self.assertEqual(" ".join(r["text"] for r in result), row["text"])
        self.assertEqual(roughcut.split_long([row], [], 25), [row])
