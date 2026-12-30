import unittest

import numpy as np

from align import HZ, analyze


class Alignment(unittest.TestCase):
    def setUp(self):
        self.x = np.random.default_rng(47).normal(size=96 * HZ)

    def test_insert(self):
        r = analyze(self.x, np.insert(self.x, 48 * HZ, np.zeros(22 * HZ)))
        self.assertEqual(r["changes"], [{"after": 48, "before": 48, "delta_s": 22}])

    def test_negative(self):
        self.assertEqual(analyze(self.x, self.x[HZ:])["spans"][0]["offset_s"], -1)

    def test_silence(self):
        self.assertFalse(analyze(self.x, self.x * 0)["spans"])

    def test_repeating(self):
        x = np.tile(self.x[:HZ], 96)
        self.assertFalse(analyze(x, x)["spans"])

    def test_gap(self):
        y = self.x.copy()
        y[24 * HZ : 48 * HZ] = 0
        r = analyze(self.x, y)
        self.assertEqual((len(r["spans"]), r["review"], r["changes"]), (2, 2, []))

    def test_short(self):
        self.assertEqual(analyze(self.x[:100], self.x)["review"], 1)

    def test_unrelated(self):
        self.assertFalse(analyze(self.x, self.x[::-1])["spans"])

    def test_gain(self):
        self.assertEqual(analyze(self.x, self.x + 5)["review"], 0)
