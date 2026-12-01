"""Schickt jeden Fall aus faelle_loeschen.jsonl durch den echten Hook und vergleicht das Urteil."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
HOOK = WURZEL / "hooks" / "schranke_loeschen.py"
FAELLE = Path(__file__).resolve().parent / "faelle_loeschen.jsonl"


def starte_hook(eingabe, projekt_dir):
    umgebung = {**os.environ, "CLAUDE_PROJECT_DIR": projekt_dir}
    return subprocess.run(
        [sys.executable, str(HOOK)],
        input=eingabe,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=umgebung,
        timeout=10,
    )


def urteil(ergebnis):
    if ergebnis.returncode == 2:
        return "deny"
    if ergebnis.stdout.strip():
        return json.loads(ergebnis.stdout)["hookSpecificOutput"]["permissionDecision"]
    return "allow"


class SchrankeLoeschen(unittest.TestCase):
    def setUp(self):
        self.projekt = tempfile.TemporaryDirectory()
        self.addCleanup(self.projekt.cleanup)

    def test_fallsammlung(self):
        faelle = [json.loads(z) for z in FAELLE.read_text(encoding="utf-8").splitlines() if z.strip()]
        self.assertGreater(len(faelle), 0)
        for fall in faelle:
            with self.subTest(befehl=fall["befehl"]):
                eingabe = json.dumps({"tool_name": "Bash", "tool_input": {"command": fall["befehl"]}})
                self.assertEqual(urteil(starte_hook(eingabe, self.projekt.name)), fall["urteil"])

    def test_unlesbare_eingabe_haelt_an(self):
        self.assertEqual(starte_hook("kein json", self.projekt.name).returncode, 2)

    def test_andere_werkzeuge_laufen_durch(self):
        eingabe = json.dumps({"tool_name": "Edit", "tool_input": {"file_path": "a.txt"}})
        self.assertEqual(urteil(starte_hook(eingabe, self.projekt.name)), "allow")

    def test_sperre_landet_im_bautagebuch(self):
        eingabe = json.dumps({"tool_name": "Bash", "tool_input": {"command": "rm -rf build"}})
        starte_hook(eingabe, self.projekt.name)
        tagebuch = Path(self.projekt.name) / ".polier" / "bautagebuch.jsonl"
        eintrag = json.loads(tagebuch.read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(eintrag["schranke"], "loeschen")


if __name__ == "__main__":
    unittest.main()
