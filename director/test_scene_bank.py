import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import scene_bank as bank
import sound_choice as sound


class TestBank(unittest.TestCase):
    def test_restore(self):
        with TemporaryDirectory() as root:
            src = Path(root) / "original"
            src.write_bytes(b"design")
            dest = Path(root) / "copy"
            with self.assertRaises(ValueError):
                bank.restore(src, dest, "wrong")
            self.assertFalse(dest.exists())
            bank.restore(src, dest, bank.sha(src))
            self.assertEqual(src.read_bytes(), dest.read_bytes())
            with self.assertRaises(FileExistsError):
                bank.restore(src, dest, bank.sha(src))

    def test_show(self):
        x = {"project": "a", "graphic": "1"}
        self.assertIs(bank.locate({"show": [x]}, "show", "a", 1), x)
        with self.assertRaises(ValueError):
            bank.locate({"show": [x, x]}, "show", "a", 1)

    def test_collision(self):
        r = {"at": 1, "end": 2, "text": "다시 처음부터"}
        box = {"text": r["text"], "confidence": 0.83}
        self.assertIsNone(bank.box_match(r, {"time": 2, "boxes": [box]}))
        self.assertIsNone(bank.box_match(r, {"time": 1, "boxes": [box, box]}))
        self.assertEqual(bank.box_match(r, {"time": 1, "boxes": [box]})[0], 1)

    def test_split(self):
        rows = [
            {"episode": i, "target": "글자", "role": "speech", "line": "대사"}
            for i in (1, 2)
        ]
        train, valid = bank.split(rows, {2})
        self.assertFalse(train)
        self.assertEqual(valid, [rows[1]])

    def test_negatives(self):
        r = [
            {"at": 1, "text": "그래요?", "end": 3, "fonts": ["A"]},
            {"at": 1.1, "text": "맞아", "end": 3, "fonts": ["B"]},
        ]
        fx = [{"at": 1.1}]
        self.assertEqual(len(list(sound.examples("a", r, fx))), 1)

    def test_hold(self):
        row = {
            "text": "두 번째 시도",
            "program": "x",
            "role": "aside",
            "at": 2,
            "effect": {"at": 2.1, "asset": "tap", "levels": []},
        }
        m = sound.fit({"a": [row] * 5, "b": [row] * 5})
        q = sound.decide(m, "x", row["text"], "aside", 2, False)
        self.assertTrue(q["listen"])
        self.assertFalse(q["play"])
        self.assertAlmostEqual(q["at"], 2.1)
        self.assertFalse(sound.decide(m, "x", row["text"], "aside", 2, True)["listen"])
        self.assertFalse(
            sound.decide(m, "x", row["text"], "aside", 2, False, True)["listen"]
        )
        self.assertFalse(sound.decide(m, "x", "사고 현장", "aside", 2, False)["listen"])

    def test_timing(self):
        a = {
            "active_seconds": 100,
            "qc": "approved",
            "scope": "full",
            "source_digest": "one",
        }
        self.assertIsNone(bank.paired_time(None, a))
        self.assertIsNone(bank.paired_time(a, dict(a, source_digest="two")))
        self.assertIsNone(bank.paired_time(a, dict(a, qc="draft")))
        self.assertEqual(bank.paired_time(a, dict(a, active_seconds=70)), 30)

    def test_style(self):
        r = {"line": "왜 그럴까요?", "target": "[질문 시작]", "role": "aside"}
        m = bank.train_style([r, r, dict(r, target="안녕하세요", role="speech")])
        self.assertEqual(sum(m["all"][0].values()), 1)
        self.assertEqual(
            bank.rank(m, r["line"], ["한번 더", "[질문 시작]"])[0], "[질문 시작]"
        )

    def test_srt(self):
        sheet = bank.dialogue_sheet(
            [[0, 1, "첫 줄.", 0.2], [2, 3, "둘째 줄", 0.9]], 2.9
        )
        self.assertIn("confidence", sheet[0]["hold"])
        self.assertIn("00:00:02,900", bank.srt(sheet))

    def test_missing_and_uncertain(self):
        r = {"id": "a", "text": "어디로 갈까?", "at": 1, "end": 3, "fonts": ["Mock"]}
        box = {"confidence": 0.9, "text": r["text"], "rect": [0, 0.7, 0.3, 0.08]}
        obs = {"time": 2, "boxes": [box]}
        rows = list(bank.linked("A", [r], [obs], []))
        self.assertEqual(rows[0]["line"], "")
        self.assertEqual(bank.split(rows, set()), ([], []))
        with self.assertRaises(ValueError):
            list(bank.linked("A", [r], [], []))

    def test_context_precedes(self):
        rows = [
            {"text": "오늘은 여기서", "at": 0, "end": 1, "id": "a", "fonts": ["Mock"]},
            {"text": "잠깐만요", "at": 2, "end": 4, "id": "b", "fonts": ["Mock"]},
        ]
        self.assertEqual(next(iter(bank.native_context(rows)))["line"], "오늘은 여기서")

    def test_template_drift(self):
        m = {"speech/short": {"episode": "A", "font": "F", "center": 0.75}}
        r = {
            "role": "speech",
            "episode": "B",
            "target": "테스트",
            "font": "F",
            "rect": [0, 0.7, 0.5, 0.1],
        }
        self.assertTrue(bank.validate_template(m, [r] * 10)[0])
        for alt in [
            dict(r, font="G"),
            dict(r, episode="A"),
            dict(r, rect=[0, 0.5, 0.5, 0.1]),
        ]:
            self.assertFalse(bank.validate_template(m, [alt] * 10)[0])
        self.assertFalse(bank.validate_template(m, [r] * 9)[0])
