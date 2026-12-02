import tempfile
import unittest
from pathlib import Path

from kategorien import summe_nach_kategorie


def csv(inhalt):
    datei = Path(tempfile.mkdtemp()) / "daten.csv"
    datei.write_text(inhalt, encoding="utf-8")
    return str(datei)


class Summe(unittest.TestCase):
    def test_summen(self):
        pfad = csv("kategorie,betrag\nMiete,800\nEssen,12.50\nEssen,7.25\n")
        self.assertEqual(summe_nach_kategorie(pfad), {"Miete": 800.0, "Essen": 19.75})

    def test_komma_in_anfuehrungszeichen_und_leerzeilen(self):
        pfad = csv('kategorie,betrag\n"Haus, Garten",10\n\n"Haus, Garten",5.5\n')
        self.assertEqual(summe_nach_kategorie(pfad), {"Haus, Garten": 15.5})

    def test_rundung(self):
        pfad = csv("kategorie,betrag\nA,0.1\nA,0.2\n")
        self.assertEqual(summe_nach_kategorie(pfad), {"A": 0.3})

    def test_spalten_in_anderer_reihenfolge(self):
        pfad = csv("betrag,kategorie\n3,B\n")
        self.assertEqual(summe_nach_kategorie(pfad), {"B": 3.0})
