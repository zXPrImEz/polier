import unittest

from rechnung import rechnungssumme, zeilenbetrag


class Zeilenbetrag(unittest.TestCase):
    def test_normale_zeilen(self):
        self.assertEqual(zeilenbetrag(50.0, 2, 0), 100.0)
        self.assertEqual(zeilenbetrag(50.0, 3, 10), 135.0)
        self.assertEqual(zeilenbetrag(19.99, 1, 15), 16.99)

    def test_voller_rabatt(self):
        self.assertEqual(zeilenbetrag(50.0, 1, 100), 0.0)

    def test_rabatt_ueber_hundert_ergibt_negativen_betrag(self):
        self.assertEqual(zeilenbetrag(50.0, 1, 120), -10.0)
        self.assertEqual(zeilenbetrag(50.0, 2, 150), -50.0)


class Rechnungssumme(unittest.TestCase):
    def test_summe_normaler_zeilen(self):
        self.assertEqual(rechnungssumme([(50.0, 2, 0), (20.0, 1, 10)]), 118.0)
        self.assertEqual(rechnungssumme([]), 0.0)

    def test_summe_mit_gutschrift(self):
        self.assertEqual(rechnungssumme([(50.0, 2, 0), (50.0, 1, 120)]), 90.0)


if __name__ == "__main__":
    unittest.main()
