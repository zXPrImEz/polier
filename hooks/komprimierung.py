#!/usr/bin/env python3
"""Polier-Komprimierung: sagt Claude Code, was die Zusammenfassung eines langen Gesprächs behalten soll.

PreCompact-Hook. Was er auf stdout schreibt, wird zur Anweisung für die Zusammenfassung. Ohne das weiß Claude
nach der Komprimierung oft nicht mehr, wie weit der Bauplan umgesetzt ist, und erkundet das Projekt neu.
Schreibt nur in Projekten mit .polier/grundriss.md etwas.
Nur Python-Standardbibliothek.
"""

import json
import os
import sys

from sprache import t


def letzte_abnahme(ordner):
    """Die Namen der Kriterien, die bei der letzten Abnahme rot waren. Leer, wenn sie grün war oder nie lief."""
    try:
        with open(os.path.join(ordner, "bautagebuch.jsonl"), "rb") as f:
            f.seek(max(0, os.path.getsize(f.name) - 20_000))
            zeilen = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []
    for zeile in reversed(zeilen):
        try:
            eintrag = json.loads(zeile)
        except ValueError:
            continue
        if isinstance(eintrag, dict) and "abnahme" in eintrag:
            return [str(n) for n in eintrag.get("rot") or []]
    return []


def anweisung(projekt):
    ordner = os.path.join(projekt, ".polier")
    if not os.path.isfile(os.path.join(ordner, "grundriss.md")):
        return None
    text = t(
        "Dieses Projekt hat einen Bauplan in .polier/grundriss.md und Abnahmekriterien in .polier/abnahme.yaml. "
        "Halte in der Zusammenfassung fest: welche Abläufe und Regeln aus dem Bauplan schon umgesetzt sind und "
        "welche noch fehlen, welche Entscheidungen mit dem Nutzer getroffen wurden, was als Nächstes geplant war "
        "und welche Dateien dafür wichtig sind (nur Pfade, kein Inhalt).",
        "This project has a plan in .polier/grundriss.md and acceptance criteria in .polier/abnahme.yaml. "
        "In the summary, record which flows and rules from the plan are already implemented and which are still "
        "missing, which decisions were made with the user, what was planned next, and which files matter for it "
        "(paths only, no content).",
    )
    rot = letzte_abnahme(ordner)
    if rot:
        text += t(
            f" Bei der letzten Abnahme waren rot: {', '.join(rot[:8])}.",
            f" At the last acceptance check these were red: {', '.join(rot[:8])}.",
        )
    return text


def main():
    try:
        daten = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        projekt = os.environ.get("CLAUDE_PROJECT_DIR") or daten.get("cwd") or os.getcwd()
    except (ValueError, AttributeError):
        sys.exit(0)
    text = anweisung(projekt)
    if text:
        sys.stdout.buffer.write(text.encode("utf-8"))  # als Bytes: Windows-Konsolen nutzen sonst cp1252
    sys.exit(0)


if __name__ == "__main__":
    main()
