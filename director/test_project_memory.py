import unittest
import xml.etree.ElementTree as ET

import project_memory as pm


def sample(base):
    rows = [
        {
            "at": i + base,
            "end": i + base + 0.7,
            "text": "why?",
            "fonts": ["ExampleBold"],
            "track": 2,
        }
        for i in range(6)
    ]
    sounds = [
        {
            "at": r["at"] + 0.1,
            "end": r["at"] + 0.3,
            "kind": "name",
            "asset": "SFX_ping.wav",
            "track": 4,
            "levels": [
                {
                    "component": "Internal Volume",
                    "current": 0.2,
                    "variable": False,
                    "keys": [],
                }
            ],
        }
        for r in rows
    ]
    return {"titles": rows, "sounds": sounds}


class Archive(unittest.TestCase):
    def test_false_tag(self):
        for name in ("A100C312.wav", "cam.mov", "BGM.wav", "DSC.mp4"):
            self.assertIsNone(pm.audio_kind(name, "sfx"))
        self.assertEqual(pm.audio_kind("EFX_1.wav", "sfx"), "stem")
        self.assertIsNone(pm.audio_kind("sfx.wav", "dialogue"))

    def test_raw(self):
        p = pm.param(
            ET.fromstring(
                "<P><StartKeyframe>123,0.25</StartKeyframe><Keyframes>4,0.5;5,NaN;</Keyframes></P>"
            )
        )
        self.assertEqual(p["keys"], [[4, 0.5]])
        self.assertEqual(p["start"], 0.25)
        self.assertIsNone(pm.level({"levels": [dict(p, component="Internal Volume")]}))

    def test_duplicate(self):
        d = sample(0)
        d["titles"].append(d["titles"][0])
        model = pm.train([d, d])
        self.assertEqual(model["groups"]["all"]["n"], 6)
        self.assertIsNone(pm.recommend(model, "why?", mixed=False)["sound"])

    def test_recommend(self):
        model = pm.train([sample(0), sample(8)])
        self.assertIsNone(pm.recommend(model, "why?")["sound"])
        q = pm.recommend(model, "why?", mixed=False)["sound"]
        self.assertEqual((q["delay"], q["static_raw"]), (0.1, 0.2))
        self.assertEqual(len(pm.predict(model, sample(2)["titles"])), 6)

    def test_protect(self):
        plan = {
            "design": {"archive": pm.train([sample(0), sample(8)])},
            "mixed": False,
            "silence": [[1, 2]],
            "notes": [{"cue": [i, i + 0.5, "reaction", "why?"]} for i in [1, 3, 3, 4]],
        }
        result = pm.advise(plan, 4)
        self.assertEqual(
            [bool(r["sound"]) for r in result], [False, True, False, False]
        )
        self.assertNotIn("archive", plan["design"])

    def test_pair(self):
        self.assertEqual(list(pm.pair([{"at": 1}, {"at": 1.1}], [{"at": 1.09}])), [1])
        self.assertEqual(pm.pair([{"at": 1}], [{"at": 1.6}]), {})
