"""Prüft die mechanische Statik-Prüfung von Grundriss und Abnahme."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

os.environ["POLIER_SPRACHE"] = "de"  # die Tests vergleichen deutsche Texte, auch auf einem englischen System

WURZEL = Path(__file__).resolve().parent.parent
STATIK = WURZEL / "skills" / "statik" / "statik.py"
VORLAGE = WURZEL / "skills" / "grundriss" / "vorlagen" / "grundriss.md"
sys.path.insert(0, str(STATIK.parent))

from statik import pruefe_abnahme, pruefe_grundriss  # noqa: E402

GUTER_GRUNDRISS = """# Grundriss: Leihliste

## Ziel

Familie Mustermann sieht, wer welches Werkzeug ausgeliehen hat.

## Rollen

| Rolle | Wer ist das? | Darf | Darf nicht |
| --- | --- | --- | --- |
| Verleiher | Max Mustermann | Einträge anlegen und schließen | fremde Listen sehen |

## Abläufe

### Werkzeug verleihen

1. Max wählt das Werkzeug.
2. Max trägt Monika Mustermann als Ausleiherin ein.
3. Die Liste zeigt den Eintrag mit Datum.

Fehlerfälle: Ist das Werkzeug schon verliehen, zeigt die Liste, bei wem.

## Regeln

- Ein Werkzeug ist nie an zwei Personen gleichzeitig verliehen.

## Abnahme

| Kriterium | Prüft | Befehl |
| --- | --- | --- |
| Tests | Regel Doppelverleih | python -m unittest |
"""

ENGLISCHER_GRUNDRISS = """# Plan: Lending list

## Goal

The Doe family sees who has borrowed which tool.

## Roles

| Role | Who is this? | May | May not |
| --- | --- | --- | --- |
| Lender | John Doe | create and close entries | see other lists |

## Flows

### Lend a tool

1. John picks the tool.
2. John enters Jane Doe as borrower.
3. The list shows the entry with a date.

Error cases: if the tool is already lent, the list shows to whom.

## Rules

- A tool is never lent to two people at once.

## Acceptance

| Criterion | Checks | Command |
| --- | --- | --- |
| Tests | Rule double lending | python -m unittest |
"""


class Grundriss(unittest.TestCase):
    def test_guter_grundriss_hat_keine_befunde(self):
        self.assertEqual(pruefe_grundriss(GUTER_GRUNDRISS), [])

    def test_englischer_grundriss_hat_keine_befunde(self):
        self.assertEqual(pruefe_grundriss(ENGLISCHER_GRUNDRISS), [])

    def test_englischer_grundriss_ohne_regeln_meldet_den_abschnitt(self):
        text = ENGLISCHER_GRUNDRISS.replace("## Rules", "## Constraints")
        self.assertTrue(any("'Regeln' fehlt" in b for b in pruefe_grundriss(text)))
        self.assertIn("'Rules' fehlt", "".join(pruefe_grundriss(text)).replace("'Regeln'", "'Rules'"))

    def test_englische_vorlage_wird_als_vorlage_erkannt(self):
        vorlage = VORLAGE.with_name("grundriss.en.md").read_text(encoding="utf-8")
        self.assertTrue(any("Platzhalter" in b for b in pruefe_grundriss(vorlage)))

    def test_leere_vorlage_hat_viele_befunde(self):
        befunde = pruefe_grundriss(VORLAGE.read_text(encoding="utf-8"))
        self.assertTrue(any("Platzhalter" in b for b in befunde))

    def test_luecken_werden_gefunden(self):
        text = GUTER_GRUNDRISS.replace("Einträge anlegen und schließen", "")
        text = text.replace("Fehlerfälle: Ist das Werkzeug schon verliehen, zeigt die Liste, bei wem.", "")
        text = text.replace("- Ein Werkzeug ist nie an zwei Personen gleichzeitig verliehen.", "")
        text = text.replace("## Ziel", "## Zweck")
        befunde = "\n".join(pruefe_grundriss(text))
        for erwartet in ("'Ziel' fehlt", "'Verleiher' hat keine Rechte", "keinen Fehlerfall", "keine Regel"):
            self.assertIn(erwartet, befunde)


class Abnahme(unittest.TestCase):
    def test_gute_abnahme(self):
        text = f"kriterien:\n  - name: Tests\n    befehl: {Path(sys.executable).name} -m unittest\n"
        self.assertEqual(pruefe_abnahme(text, WURZEL), [])

    def test_schwache_und_kaputte_kriterien(self):
        text = (
            "kriterien:\n  - name: Fake\n    befehl: exit 0\n  - name: Echo\n    befehl: echo ok\n"
            "  - name: Fehlt\n    befehl: gibtsnicht-xyz --test\n"
        )
        befunde = "\n".join(pruefe_abnahme(text, WURZEL))
        self.assertIn("'Fake' ist immer grün", befunde)
        self.assertIn("'Echo' ist immer grün", befunde)
        self.assertIn("'gibtsnicht-xyz'", befunde)
        self.assertIn("keine Kriterien", pruefe_abnahme("kriterien:\n", WURZEL)[0])
        self.assertIn("passt nicht", pruefe_abnahme("kriterien:\n  befehl: x\n", WURZEL)[0])

    def test_skript_meldet_fehlende_dateien_mit_exit_1(self):
        with tempfile.TemporaryDirectory() as ordner:
            ergebnis = subprocess.run(
                [sys.executable, str(STATIK), ordner], capture_output=True, text=True, encoding="utf-8"
            )
        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("grundriss.md fehlt", ergebnis.stdout)

    def test_englische_ausgabe_mit_polier_sprache(self):
        with tempfile.TemporaryDirectory() as ordner:
            umgebung = {**os.environ, "POLIER_SPRACHE": "en"}
            ergebnis = subprocess.run(
                [sys.executable, str(STATIK), ordner], capture_output=True, text=True, encoding="utf-8", env=umgebung
            )
        self.assertIn("grundriss.md is missing", ergebnis.stdout)
        self.assertIn("findings", ergebnis.stdout)


if __name__ == "__main__":
    unittest.main()
