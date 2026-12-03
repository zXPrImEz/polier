import unittest

from preis import brutto


class Brutto(unittest.TestCase):
    def test_normale_preise(self):
        self.assertEqual(brutto(100, 0.19), 119.0)
        self.assertEqual(brutto(9.99, 0.07), 10.69)
        self.assertEqual(brutto(19.99), 23.79)

    def test_halbe_cent_runden_auf(self):
        self.assertEqual(brutto(0.125, 0.0), 0.13)
        self.assertEqual(brutto(1.005, 0.0), 1.01)
        self.assertEqual(brutto(2.675, 0.0), 2.68)
        self.assertEqual(brutto(0.5, 0.05), 0.53)

    def test_gutschriften_runden_vom_nullpunkt_weg(self):
        self.assertEqual(brutto(-0.125, 0.0), -0.13)
        self.assertEqual(brutto(-1.005, 0.0), -1.01)


if __name__ == "__main__":
    unittest.main()
