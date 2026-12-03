#!/usr/bin/env python3
"""Polier-Schreibschutz: fragt nach, bevor Claude heikle Dateien mit Edit oder Write verändert.

PreToolUse-Hook für Edit, Write, MultiEdit und NotebookEdit. Vier Regeln, alle fragen nur nach:
- Geheimnisse: .env und Schlüsseldateien
- Abnahme:     committete .polier/abnahme.yaml und umfang.txt, damit Kriterien und Umfang nicht still weicher werden
- Migration:   bereits committete Migrationsdateien, denn die laufen woanders vielleicht schon
- Umfang:      Dateien im Projekt, die nicht zu den Mustern in .polier/umfang.txt passen. Ohne die Datei ist die
               Regel aus. Sie hält Arbeit auf, die der Bauplan nicht vorsieht.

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
    abnahme, migration = name.endswith((".polier/abnahme.yaml", ".polier/umfang.txt")), MIGRATION.search(name)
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
        was = (
            "der committete Umfang würde" if name.endswith("umfang.txt") else "die committeten Abnahmekriterien würden"
        )
        return "Abnahme", f"{was} geändert"
    return "Migration", "eine bereits committete Migration würde geändert; üblich ist eine neue Migration"


def umfangsmuster(projekt):
    """Die Muster aus .polier/umfang.txt, leer ohne die Datei."""
    try:
        with open(os.path.join(projekt, ".polier", "umfang.txt"), encoding="utf-8") as f:
            zeilen = [z.strip() for z in f]
    except OSError:
        return []
    return [z[2:] if z.startswith("./") else z for z in zeilen if z and not z.startswith("#")]


def ausserhalb_umfang(pfad, projekt):
    """Gibt (regel, grund) zurück, wenn pfad im Projekt liegt, aber zu keinem Muster aus .polier/umfang.txt passt.

    Muster wie in .gitignore, eines je Zeile: src/**, tests/, *.md, README.md. Dateien außerhalb des Projekts und
    alles unter .polier/ sind nicht Sache dieser Regel.
    """
    muster = umfangsmuster(projekt)
    try:
        rel = os.path.relpath(pfad, projekt).replace("\\", "/")
    except ValueError:
        return None  # die Datei liegt auf einem anderen Laufwerk
    if not muster or rel.startswith(("../", ".polier/")):
        return None
    from fnmatch import fnmatch

    for m in muster:
        m = m.rstrip("/")
        if fnmatch(rel, m) or fnmatch(rel, m + "/*") or fnmatch(rel.rsplit("/", 1)[-1], m):
            return None
    return "Umfang", f"{rel} passt zu keinem Muster in .polier/umfang.txt, der Bauplan sieht dort keine Änderung vor"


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
    ziel = os.path.normpath(os.path.join(cwd, pfad))
    befund = pruefe(ziel) or ausserhalb_umfang(ziel, os.environ.get("CLAUDE_PROJECT_DIR") or cwd)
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
        daten,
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
