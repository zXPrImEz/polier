#!/usr/bin/env python3
"""Polier-Schreibschutz: fragt nach, bevor Claude heikle Dateien mit Edit oder Write verändert.

PreToolUse-Hook für Edit, Write, MultiEdit und NotebookEdit. Drei Regeln, alle fragen nur nach:
- Geheimnisse: .env und Schlüsseldateien
- Abnahme:     committete .polier/abnahme.yaml, damit Kriterien nicht still schwächer werden
- Migration:   bereits committete Migrationsdateien, denn die laufen woanders vielleicht schon

Schreibt Claude dieselben Dateien per Shell (echo > .env), greift dieser Hook nicht.
Nur Python-Standardbibliothek.
"""

import json
import os
import re
import sys
import time

from tagebuch import ins_bautagebuch

SCHLUESSEL = re.compile(r"\.(key|p12|pfx|jks|keystore)$")
MIGRATION = re.compile(r"(^|/)(migrations?|migrate|db/migrate|alembic/versions)/[^/]+$", re.I)


def pruefe(pfad):
    """Gibt (regel, grund) zurück, wenn das Schreiben nach pfad eine Rückfrage braucht."""
    name = pfad.replace("\\", "/")
    kurz = name.rsplit("/", 1)[-1].lower()
    abnahme, migration = name.endswith(".polier/abnahme.yaml"), MIGRATION.search(name)
    if not (abnahme or migration or kurz.startswith((".env", "id_", ".netrc", ".pypirc")) or SCHLUESSEL.search(kurz)):
        return None  # der Normalfall: sofort fertig, ohne die Schranken oder git zu laden
    from schranke_geheimnisse import heikle_datei

    art = heikle_datei(name)
    if art:
        return "Geheimnisse", f"{os.path.basename(name)} ist eine {art} und enthält meist Zugangsdaten"
    if not (abnahme or migration) or not os.path.isfile(pfad):
        return None
    from befehl import versioniert_und_unveraendert

    if not versioniert_und_unveraendert(pfad):
        return None
    if abnahme:
        return "Abnahme", "die committeten Abnahmekriterien würden geändert"
    return "Migration", "eine bereits committete Migration würde geändert; üblich ist eine neue Migration"


def main():
    try:
        daten = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        eingabe = daten.get("tool_input") or {}
        pfad = eingabe.get("file_path") or eingabe.get("notebook_path")
    except (ValueError, AttributeError):
        print("Polier: Hook-Eingabe unlesbar, Schreiben wird angehalten.", file=sys.stderr)
        sys.exit(2)
    if not isinstance(pfad, str) or not pfad:
        sys.exit(0)
    cwd = daten.get("cwd") or os.getcwd()
    befund = pruefe(os.path.normpath(os.path.join(cwd, pfad)))
    if not befund:
        sys.exit(0)
    modus = os.environ.get("POLIER_MODUS", "scharf").lower()
    regel, grund = befund
    ins_bautagebuch(
        {
            "zeit": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "schranke": f"Schreibschutz {regel}",
            "urteil": "ask",
            "modus": modus,
            "datei": pfad,
            "grund": grund,
        },
        cwd,
    )
    if modus == "schatten":
        sys.exit(0)
    antwort = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": f"Polier-Schreibschutz {regel}: {grund}.",
        }
    }
    print(json.dumps(antwort))  # ASCII-JSON, egal welche Konsole
    sys.exit(0)


if __name__ == "__main__":
    main()
