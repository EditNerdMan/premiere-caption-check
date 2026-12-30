import unittest

from PIL import Image, ImageDraw

import scene_memory as sm


def faces(t):
    return {
        "t": t,
        "hands": [[0.3, 0.3, 0.08]],
        "people": [[0.3, 0.2, 0.18, 0.2, 0.4, 0.02, 0.01, 0]],
    }


class Scenes(unittest.TestCase):
    def test_consecutive(self):
        self.assertEqual(sm.signals([faces(0), faces(0.25)], 0), "both")
        self.assertEqual(sm.signals([faces(0), faces(0.5)], 0), "neutral")

    def test_hold(self):
        data = sm.scene([[0.2, 1, "아니", 0.95]], [faces(0), faces(0.25)], 0.25)
        stats = {"both": {"n": 30, "hits": 8, "band": "mid", "labels": 5, "short": 4}}
        self.assertIn("입꼬리", sm.write(data, stats))
        self.assertIn("speech", sm.sound_review(data, stats, False)["hold"])
        data["sensitive"] = True
        self.assertIsNone(sm.write(data, stats))
        self.assertIn("existing-mix", sm.sound_review(data, stats, True)["hold"])

    def test_background(self):
        rows = [
            {"at": 2, "master": 6, "margin": 12, "error": 5},
            {"at": 3, "master": 9, "margin": 1, "error": 4},
        ]
        boxes = [
            {"text": "오래된 간판", "rect": [0.2, 0.4, 0.4, 0.2], "confidence": 0.9}
        ]
        out = sm.connect(
            rows,
            [],
            [],
            [{"at": 6.6}],
            [{"time": 6, "boxes": boxes}],
            [{"time": 2, "boxes": boxes}],
        )
        self.assertEqual(len(out), 1)
        self.assertFalse(out[0]["labels"])
        self.assertIsNone(out[0]["effect"])

    def test_alias(self):
        self.assertEqual(
            sm.resolve_font("SampleMedium", ["Sample OTFMedium"]), "Sample OTFMedium"
        )
        self.assertIsNone(
            sm.resolve_font("SampleMedium", ["Sample OTFMedium", "Sample-TTFMedium"])
        )

    def test_timing(self):
        title = {"text": "실제 화면 대조", "fonts": ["Sample"], "at": 1, "end": 3}
        obs = {
            "time": 2,
            "boxes": [
                {
                    "text": title["text"],
                    "confidence": 0.95,
                    "rect": [0.4, 0.8, 0.25, 0.05],
                }
            ],
        }
        img = Image.new("RGB", (400, 200), "white")
        draw = ImageDraw.Draw(img)
        for y in [156, 174]:
            draw.line((50, y, 350, y), fill="#0055aa")
        draw.rectangle((170, 161, 183, 166), fill="black")
        result = sm.measure_card(title, obs, img)
        self.assertIsNotNone(result)
        with self.assertRaises(ValueError):
            sm.card_profile([result])
        self.assertEqual(sm.card_profile([result] * 6)["font"], "Sample")
        obs["time"] = 5
        self.assertIsNone(sm.measure_card(title, obs, img))

    def test_copy(self):
        def note(text, source):
            return {
                "cue": [0, 3, "turn", text, ""],
                "source": source,
                "signal": "story",
            }

        notes = [
            note("성공", "실패는 성공의 어머니다"),
            note("또 나온 말, 어차피", "어차피"),
            note("왜?", "노 코멘트 왜요?"),
            note("설명", "설명"),
        ]
        keep, held = sm.trim(notes)
        self.assertEqual(len(held), 3)
        self.assertEqual(keep[0]["cue"][3], "묵비권은 잠시만")
        self.assertEqual(notes[2]["cue"][3], "왜?")

    def test_support(self):
        model = {
            "smile": {"n": 40, "hits": 10, "band": "mid"},
            "neutral": {"n": 90, "hits": 7},
        }
        row = {
            "at": 2,
            "signal": "smile",
            "uncertain": False,
            "speech": False,
            "sensitive": False,
        }
        self.assertEqual(sm.sound_review(row, model, False)["band"], "mid")
        self.assertFalse(sm.sound_review(row, model, False)["play"])
        self.assertIsNone(sm.sound_review(row, model, True)["band"])
