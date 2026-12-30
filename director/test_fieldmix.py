import unittest
import tempfile
import wave
from pathlib import Path

import numpy as np

import fieldmix as fm


class FieldTest(unittest.TestCase):
    def test_swap(self):
        rng = np.random.default_rng(17)
        left, right = rng.normal(size=(2, 1500))
        x = np.r_[left, right]
        y = np.r_[right, left]
        self.assertEqual(
            fm.regions(x, y, fm.anchors(x, y)), [[0, 30, 30], [30, 60, -30]]
        )

    def test_ambiguous(self):
        x = np.random.default_rng(42).normal(size=500)
        self.assertFalse(fm.anchors(x, np.tile(x, 2)))
        self.assertFalse(fm.anchors(x, x[:190]))

    def test_picture(self):
        x = np.random.default_rng(0).normal(100, 32, (20, 46, 80))
        y = x.copy()
        y[8:10] = 0
        self.assertEqual(fm.visual_spans([[0, 10, 0]], x, y), [[0, 4, 0], [5, 10, 0]])
        self.assertFalse(fm.covered(3.6, [[0, 4, 0]]))

    def test_guard(self):
        rows = [
            dict(text=t, start=i * 30, end=i * 30 + 29)
            for i, t in enumerate(["하나", "둘", "셋"])
        ]
        words = [[i, i + 0.9, "word", 0.01 if i == 2 else 0.98] for i in range(3)]
        keep, hidden, rejected = fm.screen(
            rows, words, [dict(t=1.5, text=[[0.4, 0.8, 0.2, 0.06]])], 30
        )
        self.assertEqual(
            [r["text"] for r in keep + hidden + rejected], ["하나", "둘", "셋"]
        )
        self.assertEqual([len(keep), len(hidden), len(rejected)], [1, 1, 1])

    def test_repeating_intro(self):
        rows = [
            dict(start=0, end=90, text="네 좋아 네 좋아 네 좋아 네 그럼"),
            dict(start=100, end=140, text="네 네 맞습니다"),
        ]
        words = [
            [i * 0.3, i * 0.3 + 0.2, word, 0.96]
            for i, word in enumerate(rows[0]["text"].split())
        ]
        words.extend(
            [[3.4, 3.6, "네", 0.95], [3.7, 3.9, "네", 0.96], [4, 4.5, "맞습니다", 0.97]]
        )
        keep, hidden, rejected = fm.screen(rows, words, [], 30)
        self.assertEqual(keep, [rows[1]])
        self.assertEqual(rejected[0]["reason"], "repeat")

    def test_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for i, name in enumerate(("guide.wav", "voice.wav", "bg.wav"), 1):
                with wave.open(str(folder / name), "wb") as f:
                    f.setparams((2, 2, 48000, 0, "NONE", ""))
                    f.writeframes(np.full(6 * 96000, i * 1000, "<i2").tobytes())
            fm.conform(folder, folder / "voice.wav", folder / "bg.wav", [[1, 5, 1]])
            for name, samples in [
                ("program.wav", [1000, 2000, 1000]),
                ("music.wav", [0, 3000, 0]),
            ]:
                with wave.open(str(folder / name), "rb") as f:
                    self.assertEqual(f.getnframes(), 6 * 48000)
                    self.assertEqual(
                        list(
                            np.frombuffer(f.readframes(f.getnframes()), "<i2")[
                                ::192000
                            ][:2]
                        ),
                        samples[:2],
                    )
                    f.setpos(5 * 48000)
                    self.assertEqual(
                        np.frombuffer(f.readframes(1), "<i2")[0], samples[2]
                    )
            with self.assertRaises(FileExistsError):
                fm.conform(folder, folder / "voice.wav", folder / "bg.wav", [])


class TimingTest(unittest.TestCase):
    def test_protect_speech(self):
        import retime_fx

        hits = [dict(at=t, band="mid") for t in (2, 3, 4, 7)]
        self.assertEqual(
            retime_fx.plan(hits, [[3.99, 4.12, "speech", 0.94]]), [hits[0], hits[3]]
        )


if __name__ == "__main__":
    unittest.main()
