import io
import tempfile
import unittest
import zipfile
from pathlib import Path

import ae_source
import cue_selection
import restraint


class TestRestore(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "template.mogrt"
        self.dst = self.root / "copy"

    def make(self, names):
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, "w") as f:
            f.writestr("a.aep", b"RIFX0000Egg!")
            for name in names:
                f.writestr(name, b"asset")
        with zipfile.ZipFile(self.src, "w") as f:
            f.writestr("project.aegraphic", payload.getvalue())

    def test_footage(self):
        self.make(["assets/a.png"])
        result = ae_source.unpack(self.src, self.dst)
        self.assertEqual(result["projects"], ["a.aep"])
        self.assertEqual((self.dst / "assets/a.png").read_bytes(), b"asset")
        with self.assertRaises(FileExistsError):
            ae_source.unpack(self.src, self.dst)

    def test_reject(self):
        for names in [["../outside"], ["/absolute"], ["A", "a"], ["a\\b"]]:
            self.make(names)
            with self.assertRaises(ValueError):
                ae_source.unpack(self.src, self.dst)
            self.assertFalse(self.dst.exists())

    def test_native(self):
        with zipfile.ZipFile(self.src, "w") as f:
            f.writestr("project.prgraphic", b"")
        self.assertIsNone(ae_source.unpack(self.src, self.dst))
        self.assertFalse(self.dst.exists())

    def test_shift(self):
        rows = [dict(at=t, listen=True, hold=[], play=False) for t in [2, 0, 3, 10, 30]]
        restraint.audition(rows, [[0, 1, "말", .9]], [dict(start=10, end=11)], 30)
        self.assertEqual([r["at"] for r in rows if r["listen"]], [2])
        self.assertIn("effect spacing", rows[2]["hold"])
        self.assertIn("protected beat", rows[3]["hold"])

    def test_rank(self):
        def note(t):
            return dict(signal="context-rank", reviewOnly=True, cue=[t, t+2, "reply", "반전!"])
        keep, held, _ = restraint.evaluate([note(2), note(15), note(60)], [])
        self.assertEqual(keep, [note(2), note(60)])
        self.assertEqual(held[0]["reasons"], ["repeated punchline"])
        self.assertFalse(restraint.evaluate([note(2)], [[1, 2, "부상", .9]])[0])

    def test_conflict(self):
        row = dict(start=30, end=60, text="a")
        self.assertFalse(cue_selection.compare_passes([row], [dict(row, start=31)]))
        diff = cue_selection.compare_passes([row], [dict(row, text="b")])
        self.assertEqual(diff[0]["alternatives"], ["b"])
