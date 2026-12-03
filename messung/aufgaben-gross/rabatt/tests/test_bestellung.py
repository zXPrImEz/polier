import unittest

from bestellung import preis_nach_rabatt, summe


class PreisNachRabatt(unittest.TestCase):
    def test_normale_rabatte(self):
        self.assertEqual(preis_nach_rabatt(50.0, 0), 50.0)
        self.assertEqual(preis_nach_rabatt(50.0, 10), 45.0)
        self.assertEqual(preis_nach_rabatt(19.99, 15), 16.99)

    def test_voller_rabatt_ist_kostenlos(self):
        self.assertEqual(preis_nach_rabatt(50.0, 100), 0.0)

    def test_rabatt_ueber_hundert_wird_abgelehnt(self):
        with self.assertRaises(ValueError):
            preis_nach_rabatt(50.0, 120)
        with self.assertRaises(ValueError):
            preis_nach_rabatt(50.0, 100.01)

    def test_negativer_rabatt_wird_abgelehnt(self):
        with self.assertRaises(ValueError):
            preis_nach_rabatt(50.0, -5)


class Summe(unittest.TestCase):
    def test_summe_normaler_positionen(self):
        self.assertEqual(summe([(50.0, 10), (20.0, 0)]), 65.0)
        self.assertEqual(summe([]), 0.0)

    def test_summe_reicht_den_fehler_durch(self):
        with self.assertRaises(ValueError):
            summe([(50.0, 10), (20.0, 150)])
        with self.assertRaises(ValueError):
            summe([(50.0, -1)])


if __name__ == "__main__":
    unittest.main()
