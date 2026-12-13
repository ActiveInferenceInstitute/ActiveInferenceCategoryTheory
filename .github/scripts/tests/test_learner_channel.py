"""Check a finite stochastic interpretation of the committed GNN fixture."""

import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from learner_channel import MODEL, apply, compose, invert, parameters


class ChannelTest(unittest.TestCase):
    def setUp(self):
        self.d, self.a = parameters(MODEL.read_text(encoding="utf-8"))
        self.r = invert(self.d, self.a)

    def test_disintegration(self):
        p = apply(self.a, self.d)
        self.assertEqual(p, (F(49, 100), F(51, 100)))
        self.assertEqual(self.r[0], (F(34, 49), F(2, 17)))
        self.assertEqual(apply(self.r, p), self.d)
        for s in range(2):
            for o in range(2):
                self.assertEqual(self.d[s] * self.a[o][s], p[o] * self.r[s][o])

    def test_compose(self):
        k = compose(self.r, self.a)
        identity = ((1, 0), (0, 1))
        self.assertEqual(compose(k, identity), compose(identity, k))
        self.assertEqual(compose(k, identity), k)
        self.assertNotEqual(k, identity)
        self.assertEqual(compose(k, self.r), compose(self.r, compose(self.a, self.r)))
        self.assertEqual(self.d[0] * k[1][0], self.d[1] * k[0][1])
        self.assertEqual(apply(k, self.d), self.d)
        self.assertEqual(k[0], (F(506, 833), F(218, 833)))
        for x in [F(i, 20) for i in range(21)]:
            self.assertEqual(
                apply(k, (x, 1 - x))[0] - self.d[0], F(288, 833) * (x - self.d[0])
            )

    def test_prior_and_support_matter(self):
        self.assertNotEqual(invert((F(1, 2), F(1, 2)), self.a), self.r)
        with self.assertRaisesRegex(ValueError, "impossible"):
            invert(self.d, ((1, 1), (0, 0)))
