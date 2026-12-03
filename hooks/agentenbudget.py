#!/usr/bin/env python3
"""Polier-Agentenbudget: fragt nach, wenn eine Sitzung sehr viele Subagenten startet.

PreToolUse-Hook für das Agent-Werkzeug. Ein frischer Subagent kennt das Gespräch nicht und liest sich neu ein;
viele davon sind einer der größten Kostentreiber. Der Hook zählt die Starts im Sitzungsprotokoll und fragt bei
Nummer GRENZE+1, 2*GRENZE+1 und so weiter nach. Dazwischen bleibt er still.

In 887 echten Sitzungen starteten nur 56 überhaupt Subagenten (Median 5, einzelne über 100). Mit der Grenze 10
ergab das rund eine Rückfrage pro Arbeitstag. POLIER_AGENTEN_MAX ändert die Grenze, 0 schaltet den Hook ab.
Eine laufende Kolonne zählt nicht: Dort sind parallele Subagenten der Auftrag.
Nur Python-Standardbibliothek.
"""

import json
import os
import sys
import time

GRENZE = 10
WERKZEUGE = ("Agent", "Task")


def grenze():
    try:
        return max(0, int(os.environ.get("POLIER_AGENTEN_MAX", GRENZE)))
    except ValueError:
        return GRENZE


def bisherige_starts(protokoll, dieser=None):
    """Zählt die Subagenten-Starts der Sitzung, ohne den Aufruf, der gerade geprüft wird."""
    starts = 0
    try:
        with open(protokoll, "rb") as f:
            for zeile in f:
                if b'"tool_use"' not in zeile or not any(b'"name":"' + w.encode() + b'"' in zeile for w in WERKZEUGE):
                    continue
                try:
                    eintrag = json.loads(zeile)
                    inhalt = (eintrag.get("message") or {}).get("content")
                except (ValueError, AttributeError):
                    continue
                if eintrag.get("isSidechain"):
                    continue
                for teil in inhalt if isinstance(inhalt, list) else []:
                    if isinstance(teil, dict) and teil.get("type") == "tool_use" and teil.get("name") in WERKZEUGE:
                        starts += teil.get("id") != dieser
    except (OSError, TypeError):
        return 0  # ohne lesbares Protokoll lieber still bleiben als falsch zählen
    return starts


def main():
    try:
        daten = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        protokoll, dieser = daten.get("transcript_path"), daten.get("tool_use_id")
    except (ValueError, AttributeError):
        sys.exit(0)  # ein Zähler ist kein Grund, einen Subagenten aufzuhalten
    maximum = grenze()
    if not maximum:
        sys.exit(0)
    nummer = bisherige_starts(protokoll, dieser) + 1
    if nummer <= maximum or (nummer - 1) % maximum:
        sys.exit(0)
    projekt = os.environ.get("CLAUDE_PROJECT_DIR") or daten.get("cwd") or os.getcwd()
    from abnahme_stop import pausiert

    if pausiert(os.path.join(projekt, ".polier")):
        sys.exit(0)  # eine Kolonne läuft
    from tagebuch import ins_bautagebuch

    modus = os.environ.get("POLIER_MODUS", "scharf").lower()
    grund = f"das wäre Subagent Nummer {nummer} in dieser Sitzung"
    ins_bautagebuch(
        {
            "zeit": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "schranke": "Agentenbudget",
            "urteil": "ask",
            "modus": modus,
            "grund": grund,
        },
        projekt,
        daten,
    )
    if modus == "schatten":
        sys.exit(0)
    antwort = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": f"Polier-Agentenbudget: {grund}. Jeder Subagent startet ohne Kontext und "
            "liest sich neu ein. Lohnt sich nur für Arbeit, die wirklich unabhängig ist.",
        }
    }
    print(json.dumps(antwort))  # ASCII-JSON, egal welche Konsole
    sys.exit(0)


if __name__ == "__main__":
    main()
