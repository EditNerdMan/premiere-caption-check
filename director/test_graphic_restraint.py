import base64
import gzip
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

import graphic_copy as gc
import local_writer
import restraint
import studio


class Review(unittest.TestCase):
    def test_fixed_payload(self):
        raw = (
            b"\x00" * 8
            + b'D3"\x11'
            + (6).to_bytes(4, "little")
            + "도전".encode()
            + b"\0"
        )

        def pack(n):
            return gzip.compress(
                b"<root>"
                + n
                * (
                    b'<StartKeyframeValue Encoding="base64">'
                    + base64.b64encode(raw)
                    + b"</StartKeyframeValue>"
                )
                + b"</root>"
            )

        x = gc.patch_project(pack(1), {"도전": "반전"})
        self.assertIn(
            base64.b64encode(raw.replace("도전".encode(), "반전".encode())),
            gzip.decompress(x),
        )
        for edits in [{"도전": "다시 한번"}, {"도전": "OK"}, {"다음": "지금"}]:
            with self.assertRaises(ValueError):
                gc.patch_project(pack(1), edits)
        with self.assertRaises(ValueError):
            gc.patch_project(pack(2), {"도전": "반전"})

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as p:
            dest = Path(p) / "out"
            self.assertEqual(gc.prepare([{}], dest)[0]["status"], "hold")
            with self.assertRaises(FileExistsError):
                gc.prepare([], dest)

    def test_pairing(self):
        import story_beats

        q = {
            "line": "아이디어가 없다는 소리야?",
            "setup": "잘 떠오르지 않는데",
            "signal": "smile",
        }
        self.assertIn("뜨끔", story_beats.turns(q))
        self.assertFalse(story_beats.turns(dict(q, signal="neutral")))
        self.assertFalse(story_beats.turns(dict(q, setup="")))
        with tempfile.TemporaryDirectory() as p:
            rows = [
                {"text": "x", "start": 12, "end": 24},
                {"text": "y", "start": 32, "end": 44},
            ]
            cues = gc.route(
                rows,
                {"y": {"path": str(Path(p) / "missing"), "run": "z"}},
                Path(p) / "out",
            )
            self.assertEqual(len(cues), 1)
            self.assertEqual(cues[0]["start"], 32)
            self.assertEqual(cues[0]["graphic"]["status"], "hold")

    def test_silence(self):
        with patch.object(studio, "pcm", return_value=np.zeros(48000)):
            self.assertEqual(studio.transcribe(None, None), [])

    def test_intent(self):
        scene = {"line": "반전이네", "signal": "neutral"}
        self.assertIn(
            "기대와 현실",
            local_writer.prompt(dict(scene, intent=restraint.intent(scene))),
        )
        self.assertEqual(
            local_writer.prompt(scene), local_writer.prompt(dict(scene, intent="other"))
        )

    def test_hold(self):
        auto = {
            "cue": [4, 6, "reply", "test"],
            "signal": "questions",
            "reviewOnly": True,
        }
        manual = dict(auto, reviewOnly=False)
        keep, held, quiet = restraint.evaluate([manual, auto], [[2, 3, "피드백", 0.91]])
        self.assertEqual(keep, [manual])
        self.assertEqual(len(held), 1)
        self.assertTrue(quiet)
        second = dict(auto, cue=[7, 9, "reply", "more"])
        self.assertEqual(restraint.evaluate([auto, second], [])[0], [auto])
        self.assertEqual(restraint.evaluate([auto], [[3, 4, "재밌어", 0.9]])[0], [auto])
