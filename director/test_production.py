import tempfile
import unittest
from pathlib import Path

import desktop
import production
import studio
from relisten import candidates


class ProductionTests(unittest.TestCase):
    def test_refine(self):
        r = [
            {"text": "방송 입니다 ...", "start": 0, "end": 3},
            {"text": "�", "start": 9, "end": 16},
        ]
        log = production.refine(r, [[0, 1, "방송", 0.1]], 30, 16)
        self.assertEqual(r[0]["text"], "방송입니다…")
        self.assertEqual(r[0]["end"], 8)
        self.assertIn("decode", log[1]["flags"])
        self.assertIn("listen", log[0]["flags"])
        self.assertEqual(r[-1]["end"], 16)

    def test_decode(self):
        rows = [{"frame": 0, "end": 10, "after": "a", "flags": ["decode"]}]
        result = list(candidates(rows, [0] * 100, 30, lambda x: "b"))
        self.assertEqual(result[0]["alternative"], "b")
        self.assertEqual(rows[0]["after"], "a")
        self.assertFalse(list(candidates(rows, [], 30, lambda x: "�")))

    def test_effects(self):
        events = [
            {
                "manual": i == 2,
                "score": s,
                "role": "cut",
                "beat": "attack",
                "selected": True,
                "at": t,
            }
            for i, (s, t) in enumerate([(0.2, 0), (0.9, 9), (0.1, 8), (0.8, 20)])
        ]
        production.shortlist(events, {"gap": 8})
        self.assertEqual([e["selected"] for e in events], [False, False, True, True])

    def test_context(self):
        idea = {
            "reason": "turn",
            "quote": "편집자입니다",
            "before": "편집자입니다",
            "suggestion": "작업",
        }
        production.propose([idea], {}, {})
        self.assertTrue(idea["reviewOnly"])
        self.assertIn("또", idea["suggestion"])

    def test_revision(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            studio.dump(
                p / "ready.json",
                {
                    "graphics": [{"start": 1, "end": 40, "text": "a"}],
                    "rate": "30000/1001",
                    "flags": [1],
                },
            )
            (p / "edit.csv").write_text(
                "start,end,text,kind,design,sound,check\n1,40,a,talk,2,off,ASR\n"
            )
            r = desktop.editor(p)
            self.assertTrue(r[0]["flag"])

            def save():
                studio.dump(p / "patch.json", {"rows": r, "seconds": 2, "mode": "test"})
                desktop.revise(p, p / "patch.json", p / "new")

            r[0]["end"] = 39
            with self.assertRaises(ValueError):
                save()
            r[0]["end"] = 40
            r[0]["text"] = "=1+2"
            save()
            self.assertIn("'=1+2", (p / "new/revision.csv").read_text())
            self.assertIn("00:00:01,335", (p / "new/revision.srt").read_text())
            self.assertEqual(studio.load_edit(p / "edit.csv")[0]["text"], "a")
            with self.assertRaises(FileExistsError):
                save()
