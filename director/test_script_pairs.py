import unittest
import restraint
import script_pairs
import sound_choice


class TestScriptPairs(unittest.TestCase):
    doc = ["# 말자막 A", "진행자/ 기다리셨나요?", "# 기본 상황1", "기다림의 끝"]

    def test_never_approve(self):
        result = list(script_pairs.pairs({"a": self.doc, "b": self.doc}))
        self.assertEqual(len(result), 1)
        self.assertFalse(result[0]["approved"])
        self.assertEqual(result[0]["line"], "기다리셨나요?")

    def test_protect(self):
        self.assertFalse(list(script_pairs.pairs({"a": self.doc}, ["기다림의 끝!"])))
        self.assertFalse(list(script_pairs.pairs({"a": self.doc}, excluded={"a"})))
        bad = self.doc[:2] + ["# 네임", "홍길동"] + self.doc[2:]
        self.assertFalse(list(script_pairs.pairs({"a": bad})))

    def test_reveal(self):
        n = dict(signal="callback", cue=[2, 4, "reply", "기다림의 끝"], reveal=3, reviewOnly=True)
        keep, held, quiet = restraint.evaluate([n], [])
        self.assertFalse(keep)
        self.assertIn("before reveal", held[0]["reasons"])
        self.assertTrue(quiet)
        self.assertTrue(restraint.evaluate([dict(n, reveal=2)], [])[0])

    def test_reword(self):
        one = dict(signal="questions", cue=[2, 4, "reply", "아직도 기다리는 중"], reviewOnly=True)
        two = dict(one, cue=[14, 16, "reply", "아직도 기다리는 중임"])
        self.assertEqual(restraint.evaluate([one, two], [])[0], [one])
        self.assertFalse(restraint.evaluate([one], [[1, 2, "중환자", .9]])[0])

    def test_borderline(self):
        m = {"demo/aside":dict(n=20, support=3, positive_groups=2, rate=.19, offset=0)}
        d = sound_choice.decide(m, "demo", "test", "aside", 10, False)
        self.assertEqual(d["hold"], ["borderline evidence"])
        self.assertFalse(d["listen"])


class TestAlignment(unittest.TestCase):
    def test_intro(self):
        import numpy as np
        import shot_alignment
        a = np.random.default_rng(7).integers(0, 256, (9, 12, 24))
        b = np.concatenate((np.zeros_like(a[:2]), a))
        r = shot_alignment.anchors(a, b, fps=1, stride=1)
        self.assertEqual([x["reference"] for x in r], list(range(2,11)))

    def test_ambiguous(self):
        import numpy as np
        import shot_alignment
        a = np.random.default_rng(8).integers(0, 256, (8, 12, 24))
        self.assertEqual(shot_alignment.anchors(a, np.concatenate((a, a))), [])
        self.assertEqual(shot_alignment.anchors(a, []), [])


class TestPreviewMeter(unittest.TestCase):
    def test_meter(self):
        from timeline_preview import passes_meter
        self.assertTrue(passes_meter(dict(integratedLUFS=-24, truePeakDBTP=-2.5)))
        self.assertFalse(passes_meter(dict(integratedLUFS=-25, truePeakDBTP=-2.2)))
        self.assertFalse(passes_meter(dict(integratedLUFS=-24, truePeakDBTP=-1.99)))
        self.assertFalse(passes_meter(dict(integratedLUFS=-24, truePeakDBTP=float("-inf"))))
        self.assertFalse(passes_meter({}))
