import io
import re
import tempfile
import unittest
import zipfile
from pathlib import Path

import effect_match as fx
import story_beats as sb
import template_source as ts


class Direction(unittest.TestCase):
    def test_return(self):
        w = [[1, 1.2, "퀴즈", 0.9], [1.2, 2, "쉽지", 0.9]]
        call = lambda words, t, line: sb.recall(words, t, line, re.compile("금지"))
        self.assertTrue(call(w, 36, "퀴즈 틀렸어"))
        self.assertFalse(call(w, 101, "퀴즈 틀렸어"))
        self.assertFalse(call(w, 36, "게임 틀렸어"))
        self.assertFalse(call(w, 36, "퀴즈 풀었어"))
        self.assertFalse(call(w, 36, "퀴즈 통과"))
        self.assertFalse(call(w + [[2, 3, "금지 자신있다", 0.95]], 4, "퀴즈 틀렸어"))
        self.assertFalse(call([[1, 1.2, "퀴즈", 0.3], w[1]], 36, "퀴즈 틀렸어"))

    def test_role_direction(self):
        junior = sb.turns({"line": "후배한테 지면 안 되지"})
        senior = sb.turns({"line": "선배한테 지면 안 되지"})
        self.assertTrue(junior and senior and set(junior).isdisjoint(senior))
        self.assertFalse(sb.turns({"line": "선배한테 배워요"}))
        self.assertFalse(sb.turns({"line": "복붙은 싫어"}))
        self.assertTrue(sb.turns({"line": "복붙 복붙이네"}))
        self.assertTrue(sb.turns({"line": "어머나 좋은데", "setup": "제발"}))
        self.assertFalse(sb.turns({"line": "어머나 안 좋은데", "setup": "제발"}))

    def test_reveal(self):
        words = [
            [1, 1.5, "후배한테", 1],
            [1.5, 2, "지면", 1],
            [2, 2.4, "안 되지?", 1],
            [2.5, 3.4, "다음", 1],
        ]
        row = {"at": 2.3, "reveal": 3.4, "line": "후배한테 지면 안 되지? 다음"}
        self.assertEqual(sb.payoff(words, row), 2.4)
        self.assertEqual(sb.payoff(words, dict(row, callback="승부")), 3.4)

    def test_roles(self):
        for setup, line in [
            ("내가 선배니까", "후배한테 배워야지"),
            ("배가 고파", "배가 출항합니다"),
            ("", "우리 동갑인데 말 놓을까요"),
            ("", "사과 깎아 줄게 미안"),
        ]:
            self.assertTrue(sb.turns({"setup": setup, "line": line}))
        for line in [
            "동갑 아니에요 말 놓지 마요",
            "미안해 사과할게",
            "배가 출항합니다",
            "후배한테 배워야지",
        ]:
            self.assertFalse(sb.turns({"line": line}))

    def test_spacing(self):
        titles = [{"at": i, "text": "우와!"} for i in [1, 2]]
        hits = [{"at": i + 0.25, "gain_db": -4, "asset": "A"} for i in [1, 2]]
        profile = fx.cue_profile({"a": (titles, hits), "b": (titles, hits)})
        notes = [{"cue": [i, i + 1, "type", "우와!"]} for i in [1, 2]]
        evidence = [{"at": i, "hold": []} for i in [1, 2]]
        x, y = fx.audition(notes, evidence, profile)
        self.assertEqual(x["choice"]["offset"], 0.25)
        self.assertFalse(x["play"])
        self.assertIn("spacing", y["hold"])
        evidence[0]["hold"] = ["speech"]
        self.assertIsNone(fx.audition(notes, evidence, profile)[0]["choice"])
        with self.assertRaises(ValueError):
            fx.audition(notes, [], profile)
        self.assertIsNone(
            fx.audition(notes, evidence, fx.cue_profile({"a": (titles, hits)}))[1][
                "choice"
            ]
        )

    def test_template(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            src = p / "template.mogrt"
            data = io.BytesIO()
            with zipfile.ZipFile(data, "w") as z:
                z.writestr("../escape.prproj", b"<?xml ?>")
            with zipfile.ZipFile(src, "w") as z:
                z.writestr("definition.json", "{}")
                z.writestr("project.prgraphic", data.getvalue())
            r = ts.preserve(src, p / "copy")
            self.assertEqual(src.read_bytes(), (p / "copy/Template.mogrt").read_bytes())
            self.assertFalse((p / "escape.prproj").exists())
            self.assertFalse(r["render_verified"])
            with self.assertRaises(FileExistsError):
                ts.preserve(src, p / "copy")
