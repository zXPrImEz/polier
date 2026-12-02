import unittest

from seiten import seite

EINTRAEGE = list(range(1, 24))


class Seite(unittest.TestCase):
    def test_erste_und_zweite_seite(self):
        self.assertEqual(seite(EINTRAEGE, 1), list(range(1, 11)))
        self.assertEqual(seite(EINTRAEGE, 2), list(range(11, 21)))

    def test_letzte_seite_ist_kuerzer(self):
        self.assertEqual(seite(EINTRAEGE, 3), [21, 22, 23])

    def test_hinter_dem_ende_leer(self):
        self.assertEqual(seite(EINTRAEGE, 4), [])

    def test_ungueltige_werte(self):
        for nummer, groesse in ((0, 10), (-1, 10), (1, 0)):
            with self.subTest(nummer=nummer, groesse=groesse), self.assertRaises(ValueError):
                seite(EINTRAEGE, nummer, groesse)
