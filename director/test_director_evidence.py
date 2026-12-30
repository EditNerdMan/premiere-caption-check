import gzip
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

import effect_match as fx
import local_writer as lw
import motion_archive as ma
import writer_corpus as wc


class Evidence(unittest.TestCase):
    def test_label(self):
        r = {
            "episode": 1,
            "approved": True,
            "role": "situation",
            "target": "한 번 더!",
            "line": "아직 남았나요?",
        }
        rows = [
            r,
            dict(r, episode=2),
            dict(r, target="끝나지 않은 연장전"),
            dict(r, approved=False, target="보류 문구"),
            dict(r, role="speech", target="말자막은 제외"),
        ]
        split = wc.split(rows, {"2"})
        self.assertEqual(
            [x["completion"] for x in split["train"]], ["끝나지 않은 연장전"]
        )
        with self.assertRaises(ValueError):
            wc.split([r], {"1"})

    def test_wave(self):
        source = np.random.default_rng(9).normal(0, 0.12, 800)
        stem = np.r_[np.zeros(500), source * 0.5, np.zeros(500)]
        hits = fx.scan(source, stem, 4000)
        self.assertEqual(len(hits), 1)
        self.assertAlmostEqual(hits[0]["at"], 0.125)
        self.assertAlmostEqual(hits[0]["gain_db"], -6.02, places=2)
        self.assertFalse(fx.scan(source, stem * 0, 4000))
        self.assertFalse(fx.scan(source * 0, stem, 4000))
        self.assertFalse(fx.scan(source, np.full(1000, np.nan), 4000))

    def test_reuse(self):
        hit = {"at": 1.1, "asset": "x", "correlation": 0.85}
        pairs = fx.link([{"at": 1, "asset": "x"}, {"at": 1.2, "asset": "x"}], [hit])
        self.assertEqual(len(pairs), 1)
        self.assertFalse(fx.learn(pairs))

    def test_setup(self):
        q = {"setup": "진짜 쉽지", "line": "어렵네", "signal": "neutral"}
        self.assertTrue(lw.reaction_options(q))
        self.assertFalse(lw.reaction_options(dict(q, setup="")))
        self.assertTrue(
            lw.reaction_options({"setup": "", "line": "진지하게", "signal": "smile"})
        )
        self.assertFalse(
            lw.reaction_options({"setup": "", "line": "진지하게", "signal": "neutral"})
        )

    def test_reaction_evidence(self):
        q = {"line": "쟤 졸아", "signal": "smile"}
        self.assertTrue(lw.reaction_options(q))
        self.assertFalse(lw.reaction_options(dict(q, line="쟤 졸아들었네")))
        self.assertFalse(lw.reaction_options(dict(q, signal="neutral")))
        self.assertFalse(
            lw.reaction_options(dict(q, signal="hand", line="여기서 잠깐만"))
        )
        self.assertTrue(lw.reaction_options(dict(q, line="왜 왜?")))

    def test_native(self):
        with TemporaryDirectory() as folder:
            p = Path(folder) / "test.prproj"
            raw = b'<PremiereData><VideoClipTrackItem ObjectID="1"><ClipTrackItem><ComponentOwner><Components ObjectRef="2"/></ComponentOwner></ClipTrackItem></VideoClipTrackItem><VideoComponentChain ObjectID="2"><ComponentChain><Components><Component ObjectRef="3"/></Components></ComponentChain></VideoComponentChain><VideoFilterComponent ObjectID="3"><MatchName>motion</MatchName><Params><Param ObjectRef="4"/></Params></VideoFilterComponent><PointComponentParam ObjectID="4"><IsTimeVarying>true</IsTimeVarying><Keyframes>1,a;2,b;</Keyframes></PointComponentParam></PremiereData>'
            p.write_bytes(gzip.compress(raw))
            r = ma.inventory(p, [1])["1"]
            self.assertFalse(r["missing"])
            self.assertEqual(r["layers"][0]["params"][0]["keys"], 2)

    def test_frames(self):
        with TemporaryDirectory() as folder:
            p = Path(folder)
            for i in (2, 0):
                Image.new("RGBA", (2, 2), (0, 0, 0, i)).save(p / f"card#{i}.png")
            with self.assertRaises(ValueError):
                ma.snapshot(next(ma.sequences(p.glob("*.png"))), p / "missing")
            Image.new("RGBA", (2, 2), (0, 0, 0, 1)).save(p / "card#1.png")
            self.assertEqual(
                ma.snapshot(next(ma.sequences(p.glob("*.png"))), p / "out")["distinct"],
                3,
            )
