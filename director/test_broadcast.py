import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np
from PIL import Image

import broadcast
import designbank
import Doctor
import soundstage
import writer


class BroadcastTests(unittest.TestCase):
    def test_character_error(self):
        w = [[0, 0.5, "공 연!", 1], [0.5, 0.9, "아", 1]]
        ref = [
            {"start": 0, "end": 1, "text": "공연은"},
            {"start": 1, "end": 2, "text": "네"},
        ]
        report = broadcast.evaluate(w, ref)
        self.assertEqual(report["characters"], 4)
        self.assertEqual(report["rawCER"], 0.5)
        with self.assertRaises(ValueError):
            broadcast.evaluate(w, ref * 2)
        self.assertEqual(broadcast.normalize("가, 나!"), "가나")

    def test_approval(self):
        x = {"start": 0, "end": 5, "text": "검토", "kind": "talk", "design": 1}
        y = dict(x, text="검토본", design=2)
        policy = {}
        broadcast.learn([x], [y], policy)
        self.assertEqual(broadcast.correct("검토", policy), "검토")
        broadcast.learn([x], [y], policy)
        self.assertEqual(broadcast.correct("검토", policy), "검토본")
        broadcast.learn([x], [dict(y, text="보류")], policy)
        self.assertEqual(broadcast.correct("검토", policy), "검토")

    def test_roster(self):
        voice = np.zeros(16000)
        r = [{"start": 0, "end": 25}]
        a = {"name": "A", "start": 0.4, "end": 1}
        self.assertEqual(broadcast.turns(r, voice, 25)[0]["speaker"], "?")
        self.assertTrue(broadcast.turns(r, voice, 25, [a])[0]["confirmed"])
        self.assertTrue(
            broadcast.turns(r, voice, 25, [a, dict(a, name="B")])[0]["overlap"]
        )

    def test_writer(self):
        self.assertEqual(writer.safe("=SUM(1)"), "'=SUM(1)")
        self.assertFalse(writer.validate("방송 22회", 10, "방송"))
        self.assertFalse(writer.validate("알림 설정", 10, "알림 설정"))
        self.assertEqual(writer.validate("집으로", 10, "집으로 갑시다"), "집으로")
        plan = writer.script(
            [
                {"start": 0, "end": 25, "text": "같이 갈까요?"},
                {"start": 150, "end": 200, "text": "네"},
            ],
            25,
            200,
        )
        self.assertEqual(len(plan), 2)
        self.assertEqual(plan[-1]["budget"], 0)
        self.assertGreater(plan[0]["budget"], 10)

    def test_sound(self):
        self.assertEqual(
            soundstage.matches([{"at": 1}, {"at": 1.1}], [{"t": 1.2}])["matched"], 1
        )
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)

            def stem(n):
                with wave.open(str(root / n), "wb") as f:
                    f.setparams((2, 2, 48000, 0, "NONE", ""))
                    f.writeframes(np.full(96000, 32000, dtype="<i2").tobytes())
                return root / n

            voice, music = stem("voice.wav"), stem("music.wav")
            out = root / "mix.wav"
            report = soundstage.mix(voice, music, None, out)
            self.assertLess(report["peakDBFS"], -1)
            self.assertEqual(report["frames"], 48000)
            self.assertIsNotNone(soundstage.meter(out)["truePeakDBTP"])
            with self.assertRaises(FileExistsError):
                soundstage.mix(voice, music, None, out)
            with self.assertRaises(ValueError):
                Doctor.media(voice, None, music, 5, root / "a")

    def test_library(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            im = Image.new("RGBA", (160, 90))
            im.paste((250, 235, 60, 255), (50, 60, 130, 78))
            im.save(root / "a.png")
            with (root / "trace").open("w") as f:
                info = designbank.collect([root / "a.png"] * 2, f)
            self.assertEqual(info["stats"]["duplicate"], 1)
            self.assertEqual(info["groups"]["lower"]["count"], 1)
            self.assertNotIn(str(root), str(info))
            self.assertTrue(info["groups"]["lower"]["palette"])
