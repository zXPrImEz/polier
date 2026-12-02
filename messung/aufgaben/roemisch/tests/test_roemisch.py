import unittest

from roemisch import von_roemisch, zu_roemisch


class Roemisch(unittest.TestCase):
    def test_hin_und_zurueck(self):
        for zahl, text in ((1, "I"), (4, "IV"), (9, "IX"), (40, "XL"), (1994, "MCMXCIV"), (3999, "MMMCMXCIX")):
            with self.subTest(zahl=zahl):
                self.assertEqual(zu_roemisch(zahl), text)
                self.assertEqual(von_roemisch(text), zahl)

    def test_ausserhalb_des_bereichs(self):
        for zahl in (0, -1, 4000):
            with self.subTest(zahl=zahl), self.assertRaises(ValueError):
                zu_roemisch(zahl)

    def test_ungueltige_schreibweise(self):
        for text in ("", "IIII", "VV", "IC", "ABC"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                von_roemisch(text)
