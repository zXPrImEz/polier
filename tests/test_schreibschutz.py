"""Prüft Schreibschutz (Edit/Write auf heikle Dateien) und den Hinweis beim Sitzungsstart."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

os.environ["POLIER_SPRACHE"] = "de"  # die Tests vergleichen deutsche Texte, auch auf einem englischen System

HOOKS = Path(__file__).resolve().parent.parent / "hooks"


def hook(name, eingabe, projekt, modus=None):
    umgebung = {**os.environ, "CLAUDE_PROJECT_DIR": str(projekt)}
    umgebung.pop("POLIER_MODUS", None)
    if modus:
        umgebung["POLIER_MODUS"] = modus
    ergebnis = subprocess.run(
        [sys.executable, str(HOOKS / name)],
        input=json.dumps({**eingabe, "cwd": str(projekt)}).encode("utf-8"),
        capture_output=True,
        env=umgebung,
        timeout=20,
    )
    assert ergebnis.returncode == 0, ergebnis.stderr
    return json.loads(ergebnis.stdout)["hookSpecificOutput"] if ergebnis.stdout.strip() else None


class Projekt(unittest.TestCase):
    def setUp(self):
        self._ordner = tempfile.TemporaryDirectory()
        self.addCleanup(self._ordner.cleanup)
        self.projekt = Path(self._ordner.name)
        for befehl in (
            ["init", "-q", "-b", "main"],
            ["config", "user.email", "max.mustermann@example.com"],
            ["config", "user.name", "Max Mustermann"],
        ):
            subprocess.run(["git", *befehl], cwd=self.projekt, check=True, capture_output=True)

    def schreibe(self, name, inhalt="x\n"):
        pfad = self.projekt / name
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(inhalt, encoding="utf-8")

    def commit(self):
        subprocess.run(["git", "add", "-A"], cwd=self.projekt, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-q", "-m", "x"], cwd=self.projekt, check=True, capture_output=True)


class Schreibschutz(Projekt):
    def urteil(self, pfad, werkzeug="Edit", modus=None):
        feld = "notebook_path" if werkzeug == "NotebookEdit" else "file_path"
        ausgabe = hook("schreibschutz.py", {"tool_name": werkzeug, "tool_input": {feld: pfad}}, self.projekt, modus)
        return ausgabe["permissionDecision"] if ausgabe else "allow"

    def test_geheimnisse_fragen_nach(self):
        for pfad in (".env", "config/.env.production", "certs/server.key", "id_rsa"):
            with self.subTest(pfad=pfad):
                self.assertEqual(self.urteil(pfad, "Write"), "ask")
        for pfad in (".env.example", "src/app.py", "README.md", "id_rsa.pub"):
            with self.subTest(pfad=pfad):
                self.assertEqual(self.urteil(pfad, "Write"), "allow")

    def test_abnahme_und_migration_erst_nach_commit(self):
        self.schreibe(".polier/abnahme.yaml", "kriterien:\n")
        self.schreibe("db/migrations/001_start.sql", "CREATE TABLE t (id int);\n")
        self.assertEqual(self.urteil(".polier/abnahme.yaml"), "allow")  # Entwurf, noch nicht committet
        self.assertEqual(self.urteil("db/migrations/001_start.sql"), "allow")
        self.commit()
        self.assertEqual(self.urteil(".polier/abnahme.yaml"), "ask")
        self.assertEqual(self.urteil(str(self.projekt / ".polier" / "abnahme.yaml")), "ask")  # absoluter Pfad
        self.assertEqual(self.urteil("db/migrations/001_start.sql", "MultiEdit"), "ask")
        self.assertEqual(self.urteil("db/migrations/002_neu.sql", "Write"), "allow")  # neue Migration
        self.assertEqual(self.urteil(".polier/grundriss.md"), "allow")

    def test_schattenlauf_protokolliert_nur(self):
        self.assertEqual(self.urteil(".env", "Write", modus="schatten"), "allow")
        eintrag = json.loads((self.projekt / ".polier" / "bautagebuch.jsonl").read_text(encoding="utf-8"))
        self.assertEqual((eintrag["schranke"], eintrag["datei"]), ("Schreibschutz Geheimnisse", ".env"))

    def test_notizbuch_und_fehlender_pfad(self):
        self.assertEqual(self.urteil("analyse.ipynb", "NotebookEdit"), "allow")
        self.assertIsNone(hook("schreibschutz.py", {"tool_name": "Edit", "tool_input": {}}, self.projekt))


class Sitzungsstart(Projekt):
    def hinweis(self):
        ausgabe = hook("sitzungsstart.py", {"hook_event_name": "SessionStart", "source": "startup"}, self.projekt)
        return ausgabe["additionalContext"] if ausgabe else None

    def test_ohne_bauplan_kein_hinweis(self):
        self.assertIsNone(self.hinweis())

    def test_hinweis_nennt_bauplan_und_kriterien(self):
        self.schreibe(".polier/grundriss.md", "# Grundriss\n")
        self.assertIn(".polier/grundriss.md", self.hinweis())
        self.schreibe(
            ".polier/abnahme.yaml", "kriterien:\n  - name: Tests\n    befehl: exit 0\n  - befehl: make lint\n"
        )
        text = self.hinweis()
        self.assertIn("2 Kriterien", text)
        self.assertIn("Tests, make lint", text)
        self.assertLess(len(text), 400)  # der Hinweis soll billig bleiben

    def test_kaputte_abnahme_stoert_den_start_nicht(self):
        self.schreibe(".polier/grundriss.md", "# Grundriss\n")
        self.schreibe(".polier/abnahme.yaml", "kriterien:\n  kaputt\n")
        self.assertIn("Bauplan", self.hinweis())


if __name__ == "__main__":
    unittest.main()
