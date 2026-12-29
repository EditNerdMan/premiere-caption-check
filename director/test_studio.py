import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import studio as s


class Director(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.ref = {"cues": [], "hits": [], "start": 0, "end": 10}
        self.p = s.profile(self.ref)

    def test_negative(self):
        self.assertEqual(
            len(list(s.lines([(0, 4, "그렇지", 1), (4, 5, " 않습니다", 1)]))), 1
        )

    def test_bounds(self):
        rows = s.timeline([(0, 1, "예.", 1), (1.8, 3, " 질문인가요?", 0.3)], 30, 80)
        self.assertLessEqual(rows[0]["end"], rows[1]["start"])
        self.assertEqual(rows[-1]["end"], 80)
        self.assertEqual(rows[-1]["kind"], "question")
        self.assertEqual(rows[-1]["check"], "ASR")

    def test_profile(self):
        self.ref["hits"] = [{"cue": 0, "band": "high"}]
        self.assertEqual(s.profile(self.ref)["band"], "high")

    def test_terms(self):
        rows = [{"text": "a b"}]
        s.correct(rows, {"a b": "b", "b": "c"})
        self.assertEqual(rows[0]["text"], "b")

    def test_pdf(self):
        pdf = self.root / "guide.pdf"
        s.Image.new("RGB", (80, 60), "#00aeff").save(pdf)
        p = s.profile(self.ref, pdf)
        self.assertGreater(s.accent(p, 1)[2], 220)
        with self.assertRaises(ValueError):
            s.accent(p, 2)

    def test_protection(self):
        row = {"start": 0, "end": 10}
        img = s.Image.new("RGBA", (200, 50))
        samples = [{"faces": [[0, 0.65, 1, 0.35]], "text": [], "t": 0}]
        pos, flags = s.place(row, img, 1000, 500, self.p, samples, 30, [])
        self.assertLess(pos[1] + 50, 325)
        self.assertFalse(flags)
        self.assertIn(
            "collision",
            s.place(row, img, 1000, 500, self.p, samples, 30, [[0, 0, 1, 1]])[1],
        )

    def test_review(self):
        row = {
            "start": 0,
            "end": 10,
            "kind": "talk",
            "design": 2,
            "check": "",
            "sound": "off",
            "text": "=<script>표시",
        }
        s.review(self.root, [row], 30)
        self.assertNotIn("=<script>표시", (self.root / "index.html").read_text())
        self.assertEqual(s.load_edit(self.root / "edit.csv")[0]["text"], row["text"])

    def test_wrap(self):
        plate = s.paint(
            {"kind": "talk", "text": "이 문장은 두 줄로 나누어 표시하는 예시입니다"},
            self.p,
            1,
            (0, 200, 180),
            1920,
            1080,
            0.81,
        )
        self.assertGreater(plate.height, 100)

    def test_delivery(self):
        out = self.root
        s.ff(
            "-f",
            "lavfi",
            "-i",
            "color=size=640x360:rate=25:duration=2",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=48000:cl=stereo:d=2",
            "-map",
            "0:v",
            out / "picture.mp4",
            "-map",
            "1:a",
            out / "program.wav",
        )
        s.dump(
            out / "vision.json",
            [{"faces": [], "text": [], "t": i * 0.4} for i in range(5)],
        )
        opts = SimpleNamespace(page=0, exclude=[], fx=None, mute=False, design=None)
        rows = s.timeline([(0.4, 1.2, "정말?", 1)], 25, 50)
        s.render(out, rows, self.p, s.Fraction(25), 640, 360, 50, opts)
        xml = s.ET.parse(out / "Director.xml")
        self.assertEqual(xml.findtext(".//video/track[2]/clipitem/start"), "10")
        self.assertEqual(s.read(out / "qc.json")["frames"], 50)
        self.assertLessEqual(s.db(s.pcm(out / "effects.wav")), -18)
        with s.av.open(str(out / "preview.mp4")) as f:
            peaks = [
                frame.to_ndarray(format="rgb24").max() for frame in f.decode(video=0)
            ]
        self.assertEqual(
            [i for i, v in enumerate(peaks) if v > 80], list(range(10, rows[0]["end"]))
        )


if __name__ == "__main__":
    unittest.main()
