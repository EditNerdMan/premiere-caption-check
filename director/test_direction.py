import json
import tempfile
import unittest
from pathlib import Path

import direction as d
import studio as s


class Tests(unittest.TestCase):
    def test_learning(self):
        p = {}
        d.choose([], p, [{"kind": "talk", "design": "5"}] * 2)
        self.assertEqual(p["preferred"]["talk"], 5)
        d.choose([], p, [{"kind": "talk", "design": "4"}])
        self.assertEqual(p["preferred"]["talk"], 1)

    def test_context(self):
        rows = [
            {"text": "어디로 가나요?", "kind": "question", "start": 0, "end": 20},
            {"text": "저는 서울로 가요", "kind": "talk", "start": 25, "end": 44},
        ]
        ideas = d.choose(rows, {}, [])
        self.assertEqual(ideas[0]["reason"], "answer")
        self.assertEqual(ideas[0]["before"], rows[0]["text"])
        self.assertEqual(rows[1]["text"], "저는 서울로 가요")

    def test_library(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            for i in range(2):
                p = folder / str(i)
                p.mkdir()
                s.dump(
                    p / "profile.json",
                    s.profile({"cues": [], "hits": [], "start": 0, "end": 10}),
                )
            self.assertEqual(d.library(folder)["sources"], 2)

    def test_full(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            s.join_scan(
                folder,
                {
                    "samples": 1,
                    "cues": [
                        {"start": 0, "end": 1, "x": 0.1, "y": 0.2, "w": 0.2, "h": 0.05}
                    ],
                },
                [{"t": 0, "faces": []}],
            )
            self.assertEqual(
                json.loads((folder / "vision.json").read_text())[0]["text"][0][1], 0.2
            )

    def test_index(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            for k in ["high", "low", "mid"]:
                with s.wave.open(str(folder / (k + ".wav")), "wb") as f:
                    f.setparams((1, 2, 48000, 0, "NONE", ""))
                    f.writeframes((s.effect(k, None) * 1200).astype("<i2").tobytes())
            self.assertEqual(d.index(folder, folder / "out"), 3)
            self.assertTrue((folder / "out/high.wav").is_file())

    def test_audio_tail(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            for n in [47990, 48010, 43000]:
                with s.wave.open(str(folder / "program.wav"), "wb") as w:
                    w.setparams((2, 2, 48000, 0, "NONE", ""))
                    w.writeframes(bytes(n * 4))
                if n == 43000:
                    with self.assertRaises(ValueError):
                        s.align_tail(folder, 25, 25)
                else:
                    s.align_tail(folder, 25, 25)
                    with s.wave.open(str(folder / "program.wav")) as w:
                        self.assertEqual(w.getnframes(), 48000)
