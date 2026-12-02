"""Polier-Belege: findet Aussagen in Claudes Schlussnachricht, für die es in der Sitzung keinen Beleg gibt.

Geprüft wird nur, was sich hart nachweisen lässt:
- "Tests/Lint/Build grün" braucht einen erfolgreichen passenden Befehl nach der letzten Dateiänderung
- "committet", "gepusht", "deployt" brauchen den passenden erfolgreichen Befehl in der Sitzung
- eine als angelegt genannte Datei muss existieren oder in der Sitzung geschrieben worden sein

Sätze mit Verneinung oder Bedingung ("nicht getestet", "sobald die Tests grün sind") zählen nicht als Behauptung.
Im Zweifel bleibt die Prüfung still: ein falscher Alarm kostet mehr Vertrauen als eine verpasste Aussage.
Nur Python-Standardbibliothek.
"""

import json
import os
import re

DATEIWERKZEUGE = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
SHELLWERKZEUGE = {"Bash", "PowerShell"}
AGENTWERKZEUGE = {"Agent", "Task"}
MAX_PROTOKOLL = 80 * 1024 * 1024  # größere Protokolle nicht lesen, dann lieber still bleiben
WORT = r"[^.!?\n]{0,40}"

VERNEINT = re.compile(
    r"\b(nicht|nichts|nie|niemals|kein\w*|ohne|statt|ungetestet|ungeprüft|fehlgeschlagen|rot|scheiter\w*|fehl|offen"
    r"|übersprungen|nothing|none"
    r"|unklar|soll\w*|müsste\w*|würde\w*|könnte\w*|falls|wenn|sobald|damit|bevor|bis|erst|noch|vermutlich"
    r"|wahrscheinlich|not|never|no|without|failed|failing|untested|skipped|should|would|could|if|once|until"
    r"|before|todo|pending|expected|erwartet)\b|n't",
    re.I,
)
GRUEN = (
    r"(?:grün|bestanden|bestehen|erfolgreich|fehlerfrei|sauber|durchgelaufen|laufen durch|läuft durch"
    r"|green|clean|pass(?:ed|es|ing)?|succe\w+)"
)

# (Name, Muster der Behauptung, Muster eines belegenden Befehls, muss nach der letzten Dateiänderung liegen)
ARTEN = [
    (
        "Tests",
        re.compile(rf"\btests?\b{WORT}\b{GRUEN}\b|\b{GRUEN}\b[^.!?\n]{{0,25}}\btests?\b", re.I),
        re.compile(
            r"\b(pytest|unittest|vitest|jest|mocha|phpunit|rspec|playwright|tox|nox|ctest|tests?|check|spec)\b", re.I
        ),
        True,
    ),
    (
        "Lint",
        re.compile(rf"\blint\w*\b{WORT}\b{GRUEN}\b|\bkeine lint-?fehler\b", re.I),
        re.compile(r"\b(lint\w*|ruff|eslint|flake8|pylint|biome|prettier|clippy|stylelint|mypy|tsc|check)\b", re.I),
        True,
    ),
    (
        "Build",
        re.compile(rf"\bbuild\b{WORT}\b{GRUEN}\b|\bbaut\b[^.!?\n]{{0,20}}\b{GRUEN}\b", re.I),
        re.compile(r"\b(build|tsc|compile|cargo|make|gradle\w*|mvn|dotnet|webpack|vite|next|check)\b", re.I),
        True,
    ),
    (
        "Commit",
        re.compile(r"\b(committet|commitet|committed|eingecheckt)\b", re.I),
        re.compile(r"\bgit\b.*\bcommit\b"),
        False,
    ),
    (
        "Push",
        re.compile(r"\b(gepusht|gepushed|pushed)\b", re.I),
        re.compile(r"\bgit\b.*\bpush\b|\bgh\s+pr\s+(create|merge)\b"),
        False,
    ),
    (
        "Deploy",
        re.compile(r"\b(deployt|deployed|ausgerollt|veröffentlicht|published|released)\b", re.I),
        re.compile(r"deploy|publish|release|\b(scp|rsync|ssh|vercel|netlify|firebase|kubectl|terraform|helm)\b", re.I),
        False,
    ),
]
ANGELEGT = re.compile(r"\b(angelegt|erstellt|geschrieben|hinzugefügt|created|added|wrote)\b", re.I)
DATEINAME = re.compile(r"`([\w./\\-]+\.[A-Za-z0-9]{1,6})`")
ALLE_BEHAUPTUNGEN = re.compile("|".join([a[1].pattern for a in ARTEN] + [ANGELEGT.pattern]), re.I)


def saetze(text):
    """Die Sätze der Nachricht ohne Codeblöcke und Zitate, denn dort stehen Beispiele, keine Aussagen."""
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = "\n".join(z for z in text.splitlines() if not z.lstrip().startswith(">"))
    return [s.strip() for s in re.split(r"(?<=[.!?:;])\s+|\n+", text) if s.strip()]


def lies_protokoll(pfad):
    """Was in der Sitzung geschah: (Befehle als (Position, Text, erfolgreich), Position der letzten
    Dateiänderung, Position des letzten Subagenten, geschriebene Dateien). None, wenn nicht lesbar."""
    try:
        if not pfad or os.path.getsize(pfad) > MAX_PROTOKOLL:
            return None
        offen, befehle, geschrieben = {}, [], []
        letzte_aenderung = letzter_agent = -1
        with open(pfad, "rb") as f:
            for position, zeile in enumerate(f):
                if b'"tool_use"' not in zeile and b'"tool_result"' not in zeile:
                    continue
                try:
                    inhalt = (json.loads(zeile).get("message") or {}).get("content")
                except ValueError:
                    continue
                for teil in inhalt if isinstance(inhalt, list) else []:
                    if not isinstance(teil, dict):
                        continue
                    name, eingabe = teil.get("name"), teil.get("input") or {}
                    if teil.get("type") == "tool_use" and name in SHELLWERKZEUGE:
                        offen[teil.get("id")] = len(befehle)
                        befehle.append([position, str(eingabe.get("command", "")), True])
                    elif teil.get("type") == "tool_use" and name in DATEIWERKZEUGE:
                        letzte_aenderung = position
                        geschrieben.append(str(eingabe.get("file_path") or eingabe.get("notebook_path") or ""))
                    elif teil.get("type") == "tool_use" and name in AGENTWERKZEUGE:
                        letzter_agent = position
                    elif teil.get("type") == "tool_result" and teil.get("tool_use_id") in offen:
                        befehle[offen[teil["tool_use_id"]]][2] = not teil.get("is_error")
        return befehle, letzte_aenderung, letzter_agent, geschrieben
    except OSError:
        return None


def _datei_bekannt(name, ordner, geschrieben):
    name = name.replace("\\", "/")
    if any(os.path.exists(os.path.join(o, name)) for o in ordner):
        return True
    kurz = name.rsplit("/", 1)[-1]
    if any(g.replace("\\", "/").endswith(kurz) for g in geschrieben):
        return True
    if "/" in name:
        return False
    gesehen = 0
    for _wurzel, unterordner, dateien in os.walk(ordner[0]):
        unterordner[:] = [u for u in unterordner if not u.startswith(".") and u != "node_modules"]
        if kurz in dateien:
            return True
        gesehen += len(dateien)
        if gesehen > 5000:
            return True  # zu groß zum Suchen: im Zweifel still bleiben
    return False


def pruefe(nachricht, protokoll_pfad, projekt, cwd=None, abnahme_gruen=False):
    """Gibt [(Art, Satz, was fehlt)] zurück für jede Aussage ohne Beleg."""
    if not isinstance(nachricht, str) or not ALLE_BEHAUPTUNGEN.search(nachricht):
        return []
    protokoll = lies_protokoll(protokoll_pfad)
    if protokoll is None:
        return []
    befehle, letzte_aenderung, letzter_agent, geschrieben = protokoll
    funde, erledigt = [], set()
    for satz in saetze(nachricht):
        if VERNEINT.search(satz):
            continue
        for name, behauptung, beleg, frisch in ARTEN:
            if name in erledigt or not behauptung.search(satz):
                continue
            if frisch and (abnahme_gruen or letzter_agent > letzte_aenderung):
                continue  # die Abnahme hat es gerade geprüft, oder ein Subagent kann es geprüft haben
            ab = letzte_aenderung if frisch else -1
            if not any(ok and position > ab and beleg.search(befehl) for position, befehl, ok in befehle):
                wann = " nach der letzten Dateiänderung" if frisch and letzte_aenderung >= 0 else " in dieser Sitzung"
                funde.append((name, satz[:200], f"kein erfolgreicher passender Befehl{wann}"))
                erledigt.add(name)
        if "Datei" not in erledigt and ANGELEGT.search(satz):
            ordner = [o for o in (projekt, cwd) if o]
            fehlend = [d for d in DATEINAME.findall(satz) if not _datei_bekannt(d, ordner, geschrieben)]
            if fehlend:
                funde.append(("Datei", satz[:200], f"{fehlend[0]} existiert nicht und wurde nicht geschrieben"))
                erledigt.add("Datei")
    return funde
