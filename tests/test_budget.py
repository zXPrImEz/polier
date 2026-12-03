"""Prüft das Agentenbudget, die Anweisung vor der Komprimierung und den Umfangs-Hinweis beim Sitzungsstart."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from test_schreibschutz import HOOKS, Projekt, hook


def protokoll(projekt, starts, nebenkette=0):
    """Ein Sitzungsprotokoll mit so vielen Subagenten-Starts; nebenkette = Starts aus einem Subagenten heraus."""
    zeilen = []
    for nummer in range(starts + nebenkette):
        nutzung = {"type": "tool_use", "id": f"t{nummer}", "name": "Agent", "input": {"prompt": "x"}}
        zeilen.append({"type": "assistant", "isSidechain": nummer >= starts, "message": {"content": [nutzung]}})
    zeilen.append({"type": "user", "message": {"content": 'Hier steht nur der Text "name":"Agent" in einer Frage.'}})
    pfad = Path(projekt) / "sitzung.jsonl"
    pfad.write_text("\n".join(json.dumps(z, separators=(",", ":")) for z in zeilen) + "\n", encoding="utf-8")
    return str(pfad)


class Agentenbudget(Projekt):
    def urteil(self, starts, umgebung=None, dieser="neu", nebenkette=0):
        eingabe = {
            "tool_name": "Agent",
            "tool_use_id": dieser,
            "tool_input": {"prompt": "x"},
            "cwd": str(self.projekt),
            "transcript_path": protokoll(self.projekt, starts, nebenkette),
        }
        ergebnis = subprocess.run(
            [sys.executable, str(HOOKS / "agentenbudget.py")],
            input=json.dumps(eingabe).encode("utf-8"),
            capture_output=True,
            env={**os.environ, "CLAUDE_PROJECT_DIR": str(self.projekt), "POLIER_MODUS": "", **(umgebung or {})},
            timeout=20,
        )
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        return (
            json.loads(ergebnis.stdout)["hookSpecificOutput"]["permissionDecision"]
            if ergebnis.stdout.strip()
            else "allow"
        )

    def test_fragt_nur_an_den_schwellen(self):
        self.assertEqual(
            [self.urteil(n) for n in (0, 9, 10, 11, 19, 20, 21, 30)],
            ["allow"] * 2 + ["ask"] + ["allow"] * 2 + ["ask", "allow", "ask"],
        )

    def test_eigene_grenze_und_abschalten(self):
        self.assertEqual(self.urteil(3, {"POLIER_AGENTEN_MAX": "3"}), "ask")
        self.assertEqual(self.urteil(2, {"POLIER_AGENTEN_MAX": "3"}), "allow")
        self.assertEqual(self.urteil(50, {"POLIER_AGENTEN_MAX": "0"}), "allow")
        self.assertEqual(self.urteil(10, {"POLIER_AGENTEN_MAX": "kaputt"}), "ask")

    def test_zaehlt_weder_den_laufenden_aufruf_noch_subagenten_von_subagenten(self):
        self.assertEqual(self.urteil(10, dieser="t9"), "allow")  # t9 steht schon im Protokoll: es ist Nummer 10
        self.assertEqual(self.urteil(5, nebenkette=20), "allow")

    def test_kolonne_und_schattenlauf_fragen_nicht(self):
        self.schreibe(".polier/kolonne.laeuft", "")
        self.assertEqual(self.urteil(10), "allow")
        (self.projekt / ".polier" / "kolonne.laeuft").unlink()
        self.assertEqual(self.urteil(10, {"POLIER_MODUS": "schatten"}), "allow")
        eintrag = json.loads((self.projekt / ".polier" / "bautagebuch.jsonl").read_text(encoding="utf-8"))
        self.assertEqual((eintrag["schranke"], eintrag["modus"]), ("Agentenbudget", "schatten"))

    def test_ohne_protokoll_bleibt_der_hook_still(self):
        eingabe = {"tool_name": "Agent", "tool_input": {}, "transcript_path": str(self.projekt / "fehlt.jsonl")}
        self.assertIsNone(hook("agentenbudget.py", eingabe, self.projekt))


class Komprimierung(Projekt):
    def anweisung(self):
        ergebnis = subprocess.run(
            [sys.executable, str(HOOKS / "komprimierung.py")],
            input=json.dumps({"hook_event_name": "PreCompact", "trigger": "auto", "cwd": str(self.projekt)}).encode(),
            capture_output=True,
            env={**os.environ, "CLAUDE_PROJECT_DIR": str(self.projekt)},
            timeout=20,
        )
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        return ergebnis.stdout.decode("utf-8")

    def test_ohne_bauplan_keine_anweisung(self):
        self.assertEqual(self.anweisung(), "")

    def test_nennt_bauplan_und_zuletzt_rote_kriterien(self):
        self.schreibe(".polier/grundriss.md", "# Grundriss\n")
        text = self.anweisung()
        self.assertIn(".polier/grundriss.md", text)
        self.assertIn("Entscheidungen", text)
        self.assertNotIn("rot", text)
        zeilen = [
            {"zeit": "2026-12-01T10:00:00", "abnahme": "rot", "rot": ["Tests"], "kriterien": 2},
            {"zeit": "2026-12-01T10:05:00", "schranke": "Löschen", "urteil": "deny"},
            {"zeit": "2026-12-01T10:09:00", "abnahme": "rot", "rot": ["Lint", "Übersetzung"], "kriterien": 2},
        ]
        self.schreibe(".polier/bautagebuch.jsonl", "\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n")
        self.assertIn("waren rot: Lint, Übersetzung.", self.anweisung())
        self.schreibe(".polier/bautagebuch.jsonl", json.dumps({"abnahme": "gruen", "rot": []}) + "\n")
        self.assertNotIn("waren rot", self.anweisung())


class UmfangsHinweis(Projekt):
    def test_sitzungsstart_nennt_den_umfang_auch_ohne_abnahme(self):
        self.schreibe(".polier/grundriss.md", "# Grundriss\n")
        eingabe = {"hook_event_name": "SessionStart", "source": "startup"}
        self.assertNotIn("umfang.txt", hook("sitzungsstart.py", eingabe, self.projekt)["additionalContext"])
        self.schreibe(".polier/umfang.txt", "src/**\n")
        text = hook("sitzungsstart.py", eingabe, self.projekt)["additionalContext"]
        self.assertIn(".polier/umfang.txt", text)
        self.assertLess(len(text), 300)


if __name__ == "__main__":
    unittest.main()
