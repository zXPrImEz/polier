"""Prüft die Wahl der Sprache und dass die Hooks auf Englisch auch englisch sprechen."""

import locale
import os
import sys
import unittest
from unittest import mock

from test_schreibschutz import HOOKS, Projekt, hook

sys.path.insert(0, str(HOOKS))

import sprache  # noqa: E402

DEUTSCH = ("ä", "ö", "ü", "ß", " nicht ", " und ", " wird ", " der ", " die ", " das ", "Hinweis", "Sicherer Weg")


def wahl(**umgebung):
    with mock.patch.dict(os.environ, umgebung, clear=True):
        return sprache._ermittle()


class Wahl(unittest.TestCase):
    def test_einstellung_geht_vor(self):
        self.assertEqual(wahl(POLIER_SPRACHE="en", LANG="de_DE.UTF-8"), "en")
        self.assertEqual(wahl(POLIER_SPRACHE="DE", LANG="en_US.UTF-8"), "de")
        self.assertEqual(wahl(POLIER_SPRACHE="deutsch", LANG="en_US.UTF-8"), "de")

    def test_sonst_die_sprache_des_systems(self):
        self.assertEqual(wahl(LANG="de_AT.UTF-8"), "de")
        self.assertEqual(wahl(LANG="fr_FR.UTF-8"), "en")
        self.assertEqual(wahl(LC_ALL="en_US.UTF-8", LANG="de_DE.UTF-8"), "en")
        self.assertEqual(wahl(POLIER_SPRACHE="xx", LANG="de_DE.UTF-8"), "de")  # Unsinn zählt nicht als Einstellung

    def test_ohne_umgebung_fragt_es_das_system(self):
        for antwort, erwartet in (
            (("de_DE", "cp1252"), "de"),
            (("German_Germany", "1252"), "de"),
            ((None, None), "en"),
        ):
            with self.subTest(antwort=antwort), mock.patch.object(locale, "getlocale", return_value=antwort):
                self.assertEqual(wahl(LANG="C.UTF-8"), erwartet)


class Englisch(Projekt):
    """Die Sprache steht je Prozess fest, deshalb laufen die Hooks hier als Unterprozess."""

    def englisch(self, name, eingabe):
        with mock.patch.dict(os.environ, {"POLIER_SPRACHE": "en"}):
            return hook(name, eingabe, self.projekt)

    def pruefe(self, text):
        for wort in DEUTSCH:
            self.assertNotIn(wort, text)

    def test_schranke_nennt_grund_und_ausweg_englisch(self):
        self.schreibe("arbeit.txt", "ungesichert\n")
        ausgabe = self.englisch("bauaufsicht.py", {"tool_name": "Bash", "tool_input": {"command": "git push --force"}})
        self.assertTrue(ausgabe["permissionDecisionReason"].startswith("Polier gate "))
        self.assertIn("Safe alternative:", ausgabe["permissionDecisionReason"])
        self.pruefe(ausgabe["permissionDecisionReason"])

    def test_schreibschutz_und_sitzungsstart_englisch(self):
        ausgabe = self.englisch("schreibschutz.py", {"tool_name": "Write", "tool_input": {"file_path": ".env"}})
        self.pruefe(ausgabe["permissionDecisionReason"])
        self.schreibe(".polier/grundriss.md", "# Plan\n")
        self.schreibe(".polier/umfang.txt", "kasse/**\n")
        for n in range(8):
            self.schreibe(f"kasse/part{n}.py", f"def do_{n}():\n    pass\n")
        for ereignis in ("SessionStart", "SubagentStart"):
            with self.subTest(ereignis=ereignis):
                eingabe = {"hook_event_name": ereignis, "agent_type": "general-purpose"}
                self.pruefe(self.englisch("sitzungsstart.py", eingabe)["additionalContext"])

    def test_umgehung_und_pruefungen_englisch(self):
        befehl = {"tool_name": "Bash", "tool_input": {"command": "git commit --no-verify -m x"}}
        grund = self.englisch("bauaufsicht.py", befehl)["permissionDecisionReason"]
        self.assertTrue(grund.startswith("Polier gate Bypass"))
        self.pruefe(grund)
        eingabe = {
            "file_path": "tests/test_a.py",
            "old_string": "def test_a():",
            "new_string": "@pytest.mark.skip\ndef test_a():",
        }
        grund = self.englisch("schreibschutz.py", {"tool_name": "Edit", "tool_input": eingabe})[
            "permissionDecisionReason"
        ]
        self.assertIn("checks", grund)
        self.pruefe(grund)

    def test_tagebuch_behaelt_die_kennung_der_schranke(self):
        self.englisch("bauaufsicht.py", {"tool_name": "Bash", "tool_input": {"command": "terraform apply"}})
        eintrag = (self.projekt / ".polier" / "bautagebuch.jsonl").read_text(encoding="utf-8")
        self.assertIn('"schranke": "Deploy"', eintrag)


if __name__ == "__main__":
    unittest.main()
