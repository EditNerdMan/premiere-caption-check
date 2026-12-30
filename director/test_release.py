import tempfile
import unittest
from pathlib import Path

import numpy as np

import integrity
import nativecheck
import recover
import supervisor


class Release(unittest.TestCase):
    def test_order(self):
        rng = np.random.default_rng(23)
        a = (rng.normal(size=800), rng.normal(size=3200))
        b = (np.pad(a[0], (3000, 0)), np.pad(a[1], (12000, 0)))
        ok, bad = recover.recover(
            [{"start": 100, "end": 140, "fxSeconds": 5}], {"spans": []}, 25, 2000, b, a
        )
        self.assertFalse(bad)
        self.assertEqual((ok[0]["start"], ok[0]["fxSeconds"]), (1600, 65))

    def test_silent(self):
        a = (np.zeros(500), np.zeros(2000))
        self.assertEqual(
            recover.locate(a, a, {"start": 10, "end": 55}, 25)[1], "ambiguous"
        )

    def test_repeated(self):
        a = np.tile(np.arange(20, dtype=float), 100)
        self.assertEqual(
            recover.locate((a, a), (a, a), {"start": 100, "end": 130}, 25)[1],
            "ambiguous",
        )

    def test_style(self):
        z = {"approved": True, "role": "question", "design": 3}
        self.assertEqual(supervisor.learn([z, z]), {})
        self.assertEqual(supervisor.learn([z] * 3)["question"]["design"], 3)
        self.assertEqual(supervisor.learn([{**z, "approved": False}] * 5), {})

    def test_writer(self):
        r = {"start": 2, "text": "가나다"}
        self.assertEqual(supervisor.writer_score([r], [r, r], 25)["paired"], 1)

    def test_context(self):
        rows = [{"start": 0, "end": 20, "design": 5}]
        tags = [{"role": "question"}]
        supervisor.context(rows, tags, [], [0.1], 25, {})
        self.assertEqual((rows[0]["design"], tags[0]["scene"]), (5, "cut"))

    def test_retry(self):
        m = {
            "rate": "25",
            "frames": 51,
            "graphics": [{"start": 0, "end": 50, "text": "abc"}],
        }
        self.assertIn("02,040", nativecheck.correction(m, [(0, 0, -1)]))
        for d in ([], [(0, 1, 0)], [(0, 0, 1)]):
            with self.assertRaises(ValueError):
                nativecheck.correction(m, d)
        m["frames"] = 50
        with self.assertRaises(ValueError):
            nativecheck.correction(m, [(0, 0, -1)])

    def test_integrity(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)
            src = p / "source"
            src.mkdir()
            f = src / "a"
            f.write_text("abc")
            (src / "handoff.json").write_text('{"captions":1}')
            (src / "captions.srt").write_text("x")
            for name in ("Native", "Director"):
                more = "<track><clipitem/></track>" if name == "Director" else ""
                (src / (name + ".xml")).write_text(
                    f"<bin><sequence><media><video><track><pathurl>{f.as_uri()}</pathurl></track>{more}</video><audio><track/><track/><track/></audio></media></sequence></bin>"
                )
            manifest = p / "index"
            self.assertEqual(
                integrity.seal(src, manifest),
                integrity.restore(src, manifest, p / "new"),
            )
            with self.assertRaises(ValueError):
                integrity.restore(src, manifest, p / "new")
            f.write_text("abd")
            with self.assertRaises(ValueError):
                integrity.restore(src, manifest, p / "different")

    def test_default_position(self):
        result = supervisor.native_risk(
            [{"start": 0, "end": 25}, {"start": 30, "end": 60}],
            [{"t": 0.5, "text": [[0.3, 0.83, 0.4, 0.1]]}],
            25,
        )
        self.assertEqual(result["checkBottomTitles"], [1])

    def test_writer_reference(self):
        import writerref

        a = writerref.parse(
            ["기본 상황)", "첫 질문?", "일반말)", "대화", "의성)", "두근두근"]
        )
        self.assertEqual(len(a), 2)
        data = writerref.report(a, [{"text": "첫 질문!"}])
        self.assertEqual(data["exactDrafts"], 1)
        self.assertNotIn("첫 질문", str(data))
