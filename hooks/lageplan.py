#!/usr/bin/env python3
"""Polier-Lageplan: eine kurze Karte des Codes, damit Claude nicht erst suchen muss, was es schon gibt.

Liest die Quelldateien des Projekts und sammelt je Datei die Namen, die auf oberster Ebene definiert sind
(Funktionen, Klassen, Typen). Feste Regeln, kein Modell, kein Netz. Der Sitzungsstart gibt das Ergebnis an Claude
und an Subagenten weiter. Die Dateinamen kommen zuerst, der restliche Platz bis GRENZE Zeichen wird reihum mit
Namen gefüllt.

Tests und Erzeugtes fehlen. Projekte mit weniger als AB Quelldateien bekommen keinen Lageplan, dort reicht ein
Blick ins Verzeichnis. Projekte, deren Dateinamen allein nicht in GRENZE passen, bekommen auch keinen: Ein
Überblick nur über Ordner hat in der Messung nichts gespart (README, Abschnitt Belege).

Aufruf zum Ansehen: python hooks/lageplan.py [Projektordner]
"""

import os
import re
import sys

GRENZE = 1500  # Zeichen für die ganze Karte, rund 400 Tokens
AB = 8  # Quelldateien, ab denen sich eine Karte lohnt
HOECHSTENS = 5000  # Dateien, die ohne Git aufgelistet werden
JE_DATEI = 8  # Namen, die eine Datei höchstens bekommt
ENDUNGEN = (
    ".py",
    ".js",
    ".jsx",
    ".mjs",
    ".ts",
    ".tsx",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".cs",
    ".php",
    ".rb",
    ".swift",
)
# Nur Zeilen ohne Einrückung: Was auf oberster Ebene steht, ist das, was andere Dateien benutzen
DEFINITION = re.compile(
    r"^(?:export\s+)?(?:default\s+)?"
    r"(?:(?:public|private|protected|internal|abstract|final|static|sealed|open|data|async|declare|pub(?:\(\w+\))?)\s+)*"
    r"(?:(?:def|class|function\*?|func|fn|interface|struct|enum|trait|module|type)\s+(?:\([^)]*\)\s*)?|"
    r"(?<=export\s)(?:const|let|var)\s+)"
    r"([A-Za-z]\w*)"
)
TEST = re.compile(r"(?:^|/)(?:tests?|__tests__|spec|e2e|fixtures|migrations?)/|(?:^|/)(?:test_|conftest)[^/]*$", re.I)
ERZEUGT = re.compile(
    r"(?:^|/)(?:node_modules|vendor|venv|__pycache__|coverage|target|(?:dist|build|out)(?:[-_.][^/]*)?)/"
    r"|\.(?:test|spec|min|d|generated|gen)\.\w+$|_test\.go$|_pb2\.py$",
    re.I,
)


def dateien(projekt):
    """Quelldateien relativ zum Projekt: was Git kennt oder nicht ignoriert, ohne Git der Verzeichnisbaum."""
    import subprocess

    try:
        ausgabe = subprocess.run(
            ["git", "-c", "core.quotepath=off", "ls-files", "-co", "--exclude-standard"],  # Umlaute unverändert
            cwd=projekt,
            capture_output=True,
            timeout=5,
            check=True,
        ).stdout.decode("utf-8", "replace")
        pfade = ausgabe.splitlines()
    except (OSError, subprocess.SubprocessError):
        pfade = []
        for ordner, unter, namen in os.walk(projekt):
            unter[:] = sorted(u for u in unter if not u.startswith(".") and not ERZEUGT.search(u + "/"))
            pfade += [os.path.relpath(os.path.join(ordner, n), projekt).replace("\\", "/") for n in sorted(namen)]
            if len(pfade) > HOECHSTENS:
                break
    return sorted(p for p in pfade if p.endswith(ENDUNGEN) and not TEST.search(p) and not ERZEUGT.search(p))


def namen(text):
    """Die auf oberster Ebene definierten Namen, in der Reihenfolge der Datei, ohne private und ohne main."""
    gefunden = []
    for zeile in text.splitlines():
        treffer = DEFINITION.match(zeile)
        if treffer and not treffer.group(1).startswith("_") and treffer.group(1) not in ("main", *gefunden):
            gefunden.append(treffer.group(1))
    return gefunden


def karte(pfade, definiert, gezeigt):
    """Eine Zeile je Ordner. gezeigt: wie viele Namen je Datei genannt werden."""
    je_ordner = {}
    for pfad in pfade:
        ordner, _, datei = pfad.rpartition("/")
        n = gezeigt.get(pfad, 0)
        eintrag = f"{datei} ({', '.join(definiert[pfad][:n])})" if n else datei
        je_ordner.setdefault(ordner + "/" if ordner else "./", []).append(eintrag)
    return [f"{o} {'; '.join(e)}" for o, e in sorted(je_ordner.items())]


def lageplan(projekt):
    pfade = dateien(projekt)
    kopf = (
        f"Lageplan von Polier, per Skript aus {len(pfade)} Quelldateien gelesen (ohne Tests). "
        "Er zeigt, was es schon gibt. Lies eine Datei erst, wenn du ihre Einzelheiten brauchst:"
    )
    platz = GRENZE - len(kopf) - sum(len(z) + 1 for z in karte(pfade, {}, {}))
    if len(pfade) < AB or platz < 0:
        return None
    definiert = {}
    for pfad in pfade:
        try:
            with open(os.path.join(projekt, pfad), encoding="utf-8", errors="replace") as f:
                definiert[pfad] = namen(f.read(300_000))
        except OSError:
            definiert[pfad] = []
    gezeigt = {}
    for runde in range(JE_DATEI):  # reihum je Datei einen Namen mehr, bis der Platz verbraucht ist
        for pfad in pfade:
            if len(definiert[pfad]) > runde and gezeigt.get(pfad, 0) == runde:
                kosten = len(definiert[pfad][runde]) + (2 if runde else 3)  # ", " oder " ()"
                if kosten <= platz:
                    gezeigt[pfad] = runde + 1
                    platz -= kosten
    return "\n".join([kopf, *karte(pfade, definiert, gezeigt)])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows-Konsolen nutzen sonst cp1252 und verstümmeln Umlaute
    print(
        lageplan(os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "."))
        or "Kein Lageplan: zu wenige Quelldateien oder zu viele für die Grenze."
    )
