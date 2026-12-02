#!/usr/bin/env python3
"""Polier-Statik: mechanische Prüfung von .polier/grundriss.md und .polier/abnahme.yaml.

Findet, was sich ohne Verständnis prüfen lässt: fehlende Abschnitte, stehengebliebene Platzhalter,
Rollen ohne Rechte, Abläufe ohne Schritte, unlesbare oder immer grüne Kriterien und Befehle, die es nicht gibt.
Was Verständnis braucht (Widersprüche, Regeln ohne passenden Test), prüft der Skill selbst.
Aufruf: python statik.py [Projektordner]. Exit-Code 1, wenn es Befunde gibt.
"""

import re
import shlex
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hooks"))

from abnahme_stop import Unlesbar, lies_kriterien  # noqa: E402

PFLICHT = ("Ziel", "Rollen", "Abläufe", "Regeln", "Abnahme")
IMMER_GRUEN = re.compile(r"^\s*(true|:|exit\s+0|echo\b.*|rem\b.*)\s*$", re.I)
SHELL_EINGEBAUT = {"cd", "set", "export", "call", "if", "for"}


def _abschnitte(text):
    """{Überschrift: Inhalt} aller ##-Abschnitte."""
    teile = re.split(r"^## +(.+?)\s*$", text, flags=re.M)
    return {teile[i].strip(): teile[i + 1] for i in range(1, len(teile) - 1, 2)}


def _tabellenzeilen(inhalt):
    zeilen = [z for z in inhalt.splitlines() if z.strip().startswith("|")]
    return [[zelle.strip() for zelle in z.strip().strip("|").split("|")] for z in zeilen[2:]]


def pruefe_grundriss(text):
    befunde = []
    abschnitte = _abschnitte(text)
    for name in PFLICHT:
        if name not in abschnitte:
            befunde.append(f"Grundriss: Abschnitt '{name}' fehlt")
    for platzhalter in sorted(set(re.findall(r"\{[^{}\n]{2,60}\}", text)))[:10]:
        befunde.append(f"Grundriss: Platzhalter {platzhalter} ist noch nicht ausgefüllt")
    for zeile in _tabellenzeilen(abschnitte.get("Rollen", "")):
        if len(zeile) >= 3 and zeile[0] and not zeile[2]:
            befunde.append(f"Grundriss: Rolle '{zeile[0]}' hat keine Rechte")
    for titel, inhalt in re.findall(r"^### +(.+?)\s*$(.*?)(?=^### |\Z)", abschnitte.get("Abläufe", ""), re.M | re.S):
        if not re.search(r"^\s*\d+\.", inhalt, re.M):
            befunde.append(f"Grundriss: Ablauf '{titel}' hat keine nummerierten Schritte")
        if "Fehler" not in inhalt:
            befunde.append(f"Grundriss: Ablauf '{titel}' nennt keinen Fehlerfall")
    regeln = [z for z in abschnitte.get("Regeln", "").splitlines() if z.strip().startswith(("- ", "* "))]
    if "Regeln" in abschnitte and not regeln:
        befunde.append("Grundriss: Unter 'Regeln' steht keine Regel")
    return befunde


def pruefe_abnahme(text, projekt):
    try:
        kriterien = lies_kriterien(text)
    except Unlesbar as fehler:
        return [f"Abnahme: {fehler}"]
    if not kriterien:
        return ["Abnahme: keine Kriterien, die Abnahme wäre immer grün"]
    befunde = []
    for k in kriterien:
        befehl = k["befehl"]
        if IMMER_GRUEN.match(befehl):
            befunde.append(f"Abnahme: '{k['name']}' ist immer grün ({befehl})")
            continue
        try:
            programm = shlex.split(befehl)[0]
        except (ValueError, IndexError):
            befunde.append(f"Abnahme: Befehl von '{k['name']}' ist nicht lesbar")
            continue
        if programm not in SHELL_EINGEBAUT and not shutil.which(programm) and not (projekt / programm).exists():
            befunde.append(f"Abnahme: Programm '{programm}' aus '{k['name']}' gibt es hier nicht")
    return befunde


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # Windows-Konsolen nutzen sonst cp1252 und verstümmeln Umlaute
    projekt = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    befunde = []
    for name, pruefung in (("grundriss.md", pruefe_grundriss), ("abnahme.yaml", pruefe_abnahme)):
        pfad = projekt / ".polier" / name
        if not pfad.exists():
            befunde.append(f".polier/{name} fehlt")
            continue
        text = pfad.read_text(encoding="utf-8")
        befunde += pruefung(text) if name == "grundriss.md" else pruefung(text, projekt)
    for befund in befunde:
        print(f"- {befund}")
    print(f"{len(befunde)} Befunde" if befunde else "Keine mechanischen Befunde")
    sys.exit(1 if befunde else 0)


if __name__ == "__main__":
    main()
