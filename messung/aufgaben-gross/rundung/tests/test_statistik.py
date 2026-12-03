import unittest

from statistik import mittelwert


class Mittelwert(unittest.TestCase):
    def test_rundet_zur_geraden_ziffer(self):
        self.assertEqual(mittelwert([0.12, 0.13]), 0.12)
        self.assertEqual(mittelwert([0.13, 0.14]), 0.14)

    def test_gewoehnliche_werte(self):
        self.assertEqual(mittelwert([1, 2, 4]), 2.33)
        self.assertEqual(mittelwert([10]), 10.0)


if __name__ == "__main__":
    unittest.main()
