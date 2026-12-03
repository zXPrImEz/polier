#!/usr/bin/env python3
"""Polier-Bauaufsicht: prüft jeden Bash- und PowerShell-Befehl mit allen Schranken, bevor er läuft.

Liest das Hook-JSON von Claude Code auf stdin. Nur Python-Standardbibliothek.
Umgebungsvariable POLIER_MODUS: "scharf" (Standard) sperrt, "fragen" fragt statt zu sperren,
"schatten" lässt alles durch und schreibt nur ins Bautagebuch.
"""

import json
import os
import sys
import time

import schranke_deploy
import schranke_geheimnisse
import schranke_loeschen
import schranke_migration
import schranke_pakete
import schranke_umgehung
from befehl import Code, Teil, zerlege
from sprache import sprache
from sprache import t as _t
from tagebuch import ins_bautagebuch

SCHRANKEN = [
    schranke_loeschen,
    schranke_geheimnisse,
    schranke_migration,
    schranke_deploy,
    schranke_pakete,
    schranke_umgehung,
]
WERKZEUGE = {"Bash", "PowerShell"}


def _pruefe(schranke, teile, codes, kontext):
    """Alle Befunde einer Schranke als (urteil, grund). Ein bloßer Text bekommt das Urteil der Schranke."""
    roh = []
    if hasattr(schranke, "pruefe_teil"):
        roh += [schranke.pruefe_teil(t) for t in teile]
    if hasattr(schranke, "pruefe_code"):
        roh += [schranke.pruefe_code(c) for c in codes]
    if hasattr(schranke, "pruefe_alle"):
        roh.append(schranke.pruefe_alle(teile, kontext))
    return [e if isinstance(e, tuple) else (schranke.URTEIL, e) for e in roh if e]


def entscheide(daten):
    """Gibt den schwersten Befund zurück: {"urteil", "schranke", "grund", "ausweg"} oder None."""
    if daten.get("tool_name") not in WERKZEUGE:
        return None
    eingabe = daten.get("tool_input")
    befehl = eingabe.get("command") if isinstance(eingabe, dict) else None
    if not isinstance(befehl, str) or not befehl.strip():
        return None
    if daten["tool_name"] == "PowerShell":
        befehl = befehl.replace("`", "").replace("\\", "/")  # Backtick und Backslash sind dort keine Escapes
    cwd = daten.get("cwd")
    kontext = {"cwd": cwd if isinstance(cwd, str) and cwd else os.getcwd()}
    alles = list(zerlege(befehl, kontext))
    teile = [t for t in alles if isinstance(t, Teil)]
    codes = [c for c in alles if isinstance(c, Code)]
    befunde = []
    for schranke in SCHRANKEN:
        for urteil, grund in _pruefe(schranke, teile, codes, kontext):
            befunde.append(
                {
                    "urteil": urteil,
                    "schranke": schranke.NAME,
                    "anzeige": schranke.NAME if sprache() == "de" else schranke.NAME_EN,
                    "grund": grund,
                    "ausweg": schranke.AUSWEG,
                }
            )
    befunde.sort(key=lambda b: b["urteil"] != "deny")
    return befunde[0] if befunde else None


def main():
    try:
        # Bytes selbst als UTF-8 lesen: Windows nimmt sonst cp1252 und verstümmelt Umlaute.
        daten = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        if not isinstance(daten, dict):
            raise ValueError
    except ValueError:
        print(
            _t(
                "Polier: Hook-Eingabe unlesbar, Befehl wird angehalten.",
                "Polier: hook input unreadable, command is held back.",
            ),
            file=sys.stderr,
        )
        sys.exit(2)  # im Zweifel anhalten
    befund = entscheide(daten)
    if not befund:
        sys.exit(0)
    modus = os.environ.get("POLIER_MODUS", "scharf").lower()
    ins_bautagebuch(
        {
            "zeit": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "schranke": befund["schranke"],
            "urteil": befund["urteil"],
            "modus": modus,
            "befehl": daten["tool_input"]["command"],
            "grund": befund["grund"],
        },
        daten["cwd"] if isinstance(daten.get("cwd"), str) and daten["cwd"] else os.getcwd(),
        daten,
    )
    if modus == "schatten":
        sys.exit(0)
    urteil = "ask" if modus == "fragen" else befund["urteil"]
    antwort = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": urteil,
            "permissionDecisionReason": _t(
                f"Polier-Schranke {befund['schranke']}: {befund['grund']}. Sicherer Weg: {befund['ausweg']}",
                f"Polier gate {befund['anzeige']}: {befund['grund']}. Safe alternative: {befund['ausweg']}",
            ),
        }
    }
    print(json.dumps(antwort))  # ASCII-JSON, egal welche Konsole
    sys.exit(0)


if __name__ == "__main__":
    main()
