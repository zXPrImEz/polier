import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from notizen.cli import main

NOTIZEN = [
    {"titel": "Zaun streichen", "text": "Farbe kaufen, Pinsel leihen", "tags": ["Garten", "todo"]},
    {"titel": "apfelkuchen", "text": "Rezept von Monika Mustermann", "tags": ["Küche"]},
    {"titel": "Bohrmaschine", "text": "an Max Mustermann verliehen", "tags": []},
    {"titel": "Beet anlegen", "text": "FARBE der Blumen abstimmen", "tags": ["garten"]},
]


def lauf(*args, inhalt=None):
    datei = Path(tempfile.mkdtemp()) / "notizen.json"
    datei.write_text(json.dumps(NOTIZEN) if inhalt is None else inhalt, encoding="utf-8")
    aus, fehler = io.StringIO(), io.StringIO()
    with contextlib.redirect_stderr(fehler):
        code = main([str(datei), *args], aus=aus)
    return code, aus.getvalue().splitlines(), fehler.getvalue()


class Suche(unittest.TestCase):
    def test_findet_in_titel_und_text_ohne_ruecksicht_auf_schreibung(self):
        self.assertEqual(lauf("suche", "farbe")[:2], (0, ["Beet anlegen [garten]", "Zaun streichen [Garten, todo]"]))
        self.assertEqual(lauf("suche", "ZAUN")[:2], (0, ["Zaun streichen [Garten, todo]"]))

    def test_sortiert_nach_titel_ohne_ruecksicht_auf_schreibung(self):
        self.assertEqual(lauf("suche", "MUSTERMANN")[:2], (0, ["apfelkuchen [Küche]", "Bohrmaschine"]))

    def test_tags_muessen_alle_und_genau_passen(self):
        self.assertEqual(
            lauf("suche", "farbe", "--tag", "GARTEN")[1], ["Beet anlegen [garten]", "Zaun streichen [Garten, todo]"]
        )
        self.assertEqual(
            lauf("suche", "farbe", "--tag", "GARTEN", "--tag", "todo")[1], ["Zaun streichen [Garten, todo]"]
        )
        self.assertEqual(lauf("suche", "farbe", "--tag", "gar")[:2], (1, ["keine Treffer"]))

    def test_anzahl_und_rueckgabewert(self):
        self.assertEqual(lauf("suche", "farbe", "--anzahl")[:2], (0, ["2"]))
        self.assertEqual(lauf("suche", "gibtesnicht", "--anzahl")[:2], (1, ["0"]))
        self.assertEqual(lauf("suche", "gibtesnicht")[:2], (1, ["keine Treffer"]))


class ListeUndFehler(unittest.TestCase):
    def test_liste_bleibt_in_dateireihenfolge_und_ohne_leere_klammern(self):
        code, zeilen, _ = lauf("liste")
        self.assertEqual(code, 0)
        self.assertEqual(
            zeilen, ["Zaun streichen [Garten, todo]", "apfelkuchen [Küche]", "Bohrmaschine", "Beet anlegen [garten]"]
        )

    def test_kaputte_datei_gibt_2_und_nennt_den_namen(self):
        for befehl in (["liste"], ["suche", "farbe"]):
            code, zeilen, fehler = lauf(*befehl, inhalt="{kein json")
            self.assertEqual((code, zeilen), (2, []))
            self.assertIn("notizen.json", fehler)

    def test_fehlende_datei_gibt_2_und_nennt_den_namen(self):
        fehler = io.StringIO()
        with contextlib.redirect_stderr(fehler):
            code = main(["gibt-es-nicht.json", "liste"], aus=io.StringIO())
        self.assertEqual(code, 2)
        self.assertIn("gibt-es-nicht.json", fehler.getvalue())


if __name__ == "__main__":
    unittest.main()
