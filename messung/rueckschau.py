#!/usr/bin/env python3
"""Schattenlauf im Rückblick: schickt die eigene Claude-Code-Befehlshistorie durch die Bauaufsicht.

Claude Code speichert jede Sitzung lokal unter ~/.claude/projects/. Dieses Skript liest daraus alle Bash- und
PowerShell-Befehle und zeigt, was Polier gesperrt oder nachgefragt hätte. So sieht man Fehlalarme, ohne eine
Woche im Schattenmodus zu warten. Es ändert nichts und schickt nichts ins Netz.

Die Schranke Geheimnisse bleibt aus: Sie bräuchte den Git-Stand von damals. Skriptdateien werden so gelesen,
wie sie heute auf der Platte liegen.

Mit --belege prüft es stattdessen jede Schlussnachricht: Welche Aussage ("Tests grün", "committet") hatte in der
Sitzung keinen Beleg? Mit --kontext zeigt es, wohin der Kontext geht: Ergebnistext je Werkzeug, große
Ausgaben, wiederholtes Lesen und Subagenten je Sitzung. Mit --erkundung zeigt es, was eine Sitzung liest, bevor
sie zum ersten Mal etwas ändert. Mit --subagenten zeigt es, was Subagenten in ihren Kontext holen. Mit --auftrag
prüft es, ob der Lageplan zum Auftrag die Dateien trifft, die ein Subagent dann wirklich gelesen hat.

Aufruf: python messung/rueckschau.py [--ordner ~/.claude/projects] [--alle]
        [--belege | --kontext | --erkundung | --subagenten | --auftrag [--umzug ALT=NEU]]
"""

import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

os.environ["POLIER_SPRACHE"] = "de"  # die Auswertung liest die deutschen Gründe und berichtet deutsch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "hooks"))

import agentenbudget  # noqa: E402
import bauaufsicht  # noqa: E402
import belege  # noqa: E402
import schranke_geheimnisse  # noqa: E402
import schranke_loeschen  # noqa: E402

UNKLAR = "existiert nicht mehr"
BACKSLASH = chr(92)
NOTIZEN = (".md", ".mdx", ".txt", ".rst")
WERKZEUGE = (b'"name":"Bash"', b'"name":"PowerShell"')
# Test-, Build- und Lint-Läufe: die einzigen Shell-Ausgaben, die sich kürzen ließen, ohne gezieltes Lesen zu stören
LAEUFER = re.compile(
    r"(?:^|[;&|(]\s*|\s)(?:python3?\s+-m\s+(?:pytest|unittest|ruff|mypy)|pytest|tox|nox|ruff|mypy|"
    r"(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?(?:test|build|lint|typecheck|check)\S*|"
    r"npx\s+(?:jest|vitest|tsc|eslint|playwright|next\s+build)|jest|vitest|tsc|eslint|"
    r"cargo\s+(?:test|build|check|clippy)|go\s+(?:test|build|vet)|mvn|gradle|\./gradlew|"
    r"dotnet\s+(?:test|build)|make|phpunit|rspec|xcodebuild|swift\s+(?:test|build))\b"
)


def befehle(ordner):
    """(Tag, Werkzeug, Befehl, cwd) für jeden Shell-Aufruf in allen Sitzungsdateien."""
    for datei in sorted(Path(ordner).expanduser().rglob("*.jsonl")):
        try:
            with open(datei, "rb") as f:
                for zeile in f:
                    if not any(w in zeile for w in WERKZEUGE):
                        continue
                    try:
                        eintrag = json.loads(zeile)
                    except ValueError:
                        continue
                    inhalt = (eintrag.get("message") or {}).get("content")
                    for teil in inhalt if isinstance(inhalt, list) else []:
                        if isinstance(teil, dict) and teil.get("type") == "tool_use":
                            befehl = (teil.get("input") or {}).get("command")
                            if teil.get("name") in bauaufsicht.WERKZEUGE and isinstance(befehl, str):
                                yield str(eintrag.get("timestamp", ""))[:10], teil["name"], befehl, eintrag.get("cwd")
        except OSError:
            continue


def belege_rueckschau(ordner):
    """Lässt die Belegprüfung über jede Schlussnachricht der Historie laufen.

    Die Art "Datei" bleibt aus, weil alte Projekte heute oft woanders liegen.
    """
    nachrichten, funde, beispiele = 0, Counter(), {}
    for datei in sorted(Path(ordner).expanduser().rglob("*.jsonl")):
        try:
            zeilen = datei.read_bytes().splitlines()
        except OSError:
            continue
        offen, laeufe, text = {}, [], None
        letzte_aenderung = letzter_agent = -1
        for position, zeile in enumerate(zeilen):
            if b'"message"' not in zeile:
                continue
            try:
                eintrag = json.loads(zeile)
            except ValueError:
                continue
            inhalt = (eintrag.get("message") or {}).get("content")
            if eintrag.get("isSidechain"):
                continue
            teile = [t for t in inhalt if isinstance(t, dict)] if isinstance(inhalt, list) else []
            # Eine echte Nutzernachricht beendet die Runde: die Antwort davor war die Schlussnachricht
            neue_frage = eintrag.get("type") == "user" and not any(t.get("type") == "tool_result" for t in teile)
            if neue_frage and text:
                nachrichten += 1
                protokoll = (laeufe, letzte_aenderung, letzter_agent, [])
                for art, satz, _, schwere in belege.bewerte(text, protokoll, ".", dateien=False):
                    funde[(art, schwere)] += 1
                    beispiele.setdefault((art, schwere), []).append(satz)
                text = None
            for teil in teile:
                name, eingabe = teil.get("name"), teil.get("input") or {}
                if teil.get("type") == "text" and eintrag.get("type") == "assistant":
                    text = teil.get("text")
                elif teil.get("type") == "tool_use" and name in belege.SHELLWERKZEUGE:
                    offen[teil.get("id")] = len(laeufe)
                    laeufe.append([position, str(eingabe.get("command", "")), True])
                elif teil.get("type") == "tool_use" and name in belege.DATEIWERKZEUGE:
                    pfad = str(eingabe.get("file_path") or eingabe.get("notebook_path") or "")
                    if belege.code_aenderung(pfad, eintrag.get("cwd")):
                        letzte_aenderung = position
                elif teil.get("type") == "tool_use" and name in belege.AGENTWERKZEUGE:
                    letzter_agent = position
                elif teil.get("type") == "tool_result" and teil.get("tool_use_id") in offen:
                    laeufe[offen[teil["tool_use_id"]]][2] = not teil.get("is_error")
    harte = sum(n for (_, schwere), n in funde.items() if schwere == belege.FEHLT)
    print(f"{nachrichten} Schlussnachrichten, {harte} Aussagen ganz ohne Beleg (würden gemeldet),")
    print(f"{sum(funde.values()) - harte} mit veraltetem Beleg (stünden nur im Bautagebuch)")
    for (art, schwere), anzahl in funde.most_common():
        print(f"\n{anzahl}x {art} ({schwere})")
        for satz in beispiele[(art, schwere)][:5]:
            print("   ", " ".join(satz.split())[:160])


def _laenge(inhalt):
    if isinstance(inhalt, str):
        return len(inhalt)
    return sum(len(t.get("text", "")) for t in inhalt if isinstance(t, dict)) if isinstance(inhalt, list) else 0


def _anteil(teil, ganzes):
    return f"{100 * teil / max(ganzes, 1):.1f} %"


def kontext_rueckschau(ordner):
    """Wohin der Kontext geht: Ergebnistext je Werkzeug, große Ausgaben, wiederholtes Lesen, Subagenten.

    Ein Lesevorgang zählt als wiederholt, wenn dieselbe Datei mit demselben Ausschnitt schon gelesen wurde und
    seitdem weder ein Edit auf die Datei noch eine Komprimierung kam. Lag ein Shell-Aufruf dazwischen, kann ein
    Formatter oder Skript die Datei geändert haben: Dann war das erneute Lesen vermutlich nötig.
    """
    zeichen, aufrufe, grosse, laeufer = Counter(), Counter(), Counter(), Counter()
    lesen = gleich = nach_shell = zeichen_gleich = shell_gross = 0
    starts_je_sitzung, dateien, wurzel = [], 0, Path(ordner).expanduser()
    for datei in sorted(wurzel.rglob("*.jsonl")):
        dateien += 1
        offen, gelesen, starts, shell_nr = {}, {}, 0, 0
        try:
            strom = datei.open("rb")
        except OSError:
            continue
        with strom:
            for zeile in strom:
                if b"compact_boundary" in zeile:
                    gelesen.clear()  # danach ist erneutes Lesen nötig
                    continue
                if b'"tool_use"' not in zeile and b'"tool_result"' not in zeile:
                    continue
                try:
                    eintrag = json.loads(zeile)
                except ValueError:
                    continue
                inhalt = (eintrag.get("message") or {}).get("content")
                for teil in inhalt if isinstance(inhalt, list) else []:
                    if not isinstance(teil, dict):
                        continue
                    if teil.get("type") == "tool_use":
                        name, eingabe = str(teil.get("name")), teil.get("input") or {}
                        aufrufe[name] += 1
                        offen[teil.get("id")] = (name, eingabe)
                        if name in belege.DATEIWERKZEUGE:
                            gelesen.pop(str(eingabe.get("file_path") or eingabe.get("notebook_path")), None)
                        elif name in belege.SHELLWERKZEUGE:
                            shell_nr += 1
                        elif name in belege.AGENTWERKZEUGE and not eintrag.get("isSidechain"):
                            starts += 1
                    elif teil.get("type") == "tool_result" and teil.get("tool_use_id") in offen:
                        name, eingabe = offen.pop(teil["tool_use_id"])
                        n = _laenge(teil.get("content"))
                        zeichen[name] += n
                        if name == "Read":
                            lesen += 1
                            ausschnitt = (str(eingabe.get("file_path")), eingabe.get("offset"), eingabe.get("limit"))
                            davor = gelesen.get(ausschnitt[0])
                            if davor and davor[0] == ausschnitt:
                                if davor[1] == shell_nr:
                                    gleich += 1
                                    zeichen_gleich += n
                                else:
                                    nach_shell += 1
                            gelesen[ausschnitt[0]] = (ausschnitt, shell_nr)
                        elif name in belege.SHELLWERKZEUGE:
                            befehl = str(eingabe.get("command", ""))
                            if LAEUFER.search(befehl):
                                laeufer["alle"] += n
                                laeufer["gross"] += n * (n > 10_000)
                            if n > 10_000:
                                shell_gross += n
                                letzter = befehl.replace("&&", ";").split(";")[-1].split()
                                grosse[" ".join(letzter[:2])[:30]] += 1
        if len(datei.relative_to(wurzel).parts) == 2:  # Subagenten liegen tiefer und starten selbst keine
            starts_je_sitzung.append(starts)

    gesamt = sum(zeichen.values())
    shell = sum(zeichen[w] for w in belege.SHELLWERKZEUGE)
    print(
        f"{dateien} Sitzungsdateien, davon {len(starts_je_sitzung)} Hauptsitzungen, der Rest Subagenten. "
        f"{gesamt / 1e6:.0f} Mio. Zeichen Werkzeugergebnisse im Kontext"
    )
    for name, n in zeichen.most_common(6):
        je = n // max(aufrufe[name], 1)
        print(f"  {name[:28]:28} {_anteil(n, gesamt):>7}  {aufrufe[name]} Aufrufe, {je} Zeichen je Aufruf")
    print()
    print(f"Shell-Ausgaben über 10.000 Zeichen: {sum(grosse.values())}, {_anteil(shell_gross, shell)} des Shell-Texts")
    print("  am häufigsten:", ", ".join(f"{k} {v}×" for k, v in grosse.most_common(8)))
    print(
        f"  Test-, Build- und Lint-Läufe: {_anteil(laeufer['alle'], shell)} des Shell-Texts, "
        f"ihre Ausgaben über 10.000 Zeichen {_anteil(laeufer['gross'], shell)}"
    )
    print()
    print(f"Datei-Lesen: {lesen} Lesevorgänge")
    print(f"  {gleich} wiederholt, ohne dass etwas die Datei ändern konnte ({_anteil(gleich, lesen)})")
    print(f"    das sind {zeichen_gleich / 1e6:.1f} Mio. Zeichen, {_anteil(zeichen_gleich, gesamt)} aller Ergebnisse")
    print(f"  {nach_shell} wiederholt nach einem Shell-Aufruf ({_anteil(nach_shell, lesen)}): vermutlich nötig")
    mit = sorted(s for s in starts_je_sitzung if s)
    grenze = agentenbudget.GRENZE
    print()
    print(f"Subagenten: {len(mit)} von {len(starts_je_sitzung)} Hauptsitzungen starten welche")
    if mit:
        print(f"  je Sitzung: Median {mit[len(mit) // 2]}, 90 % bis {mit[int(len(mit) * 0.9)]}, höchstens {mit[-1]}")
        fragen, betroffen = sum((s - 1) // grenze for s in mit), sum(s > grenze for s in mit)
        print(f"  Grenze {grenze}: {fragen} Rückfragen in {betroffen} Sitzungen")


VORSPANN = r"^\s*(?:cd\s+[^;&|]+(?:&&|;)\s*)?"
ORIENTIERUNG = re.compile(VORSPANN + r"(?:git\s+(?:log|status|branch|diff|show)|ls|dir|find|tree|Get-ChildItem)\b")
LESEN = re.compile(VORSPANN + r"(?:cat|sed|head|tail|grep|rg|wc|type|Get-Content|Select-String|git\s+grep)\b")
NOTIZ_IM_BEFEHL = re.compile(r"\.(?:mdx?|txt|rst)\b", re.I)


def _art(name, eingabe):
    """Wozu ein Aufruf vor der ersten Änderung dient: Notizen lesen, Verlauf ansehen, Code lesen oder anderes."""
    if name == "Read":
        return "Notizen und Doku" if str(eingabe.get("file_path", "")).lower().endswith(NOTIZEN) else "Code lesen"
    if name in ("Glob", "Grep"):
        return "Verlauf und Verzeichnis" if name == "Glob" else "Code lesen"
    if name in belege.SHELLWERKZEUGE:
        befehl = str(eingabe.get("command", ""))
        if ORIENTIERUNG.match(befehl):
            return "Verlauf und Verzeichnis"
        if LESEN.match(befehl):  # cat, sed -n und grep sind Lesen mit anderen Mitteln
            return "Notizen und Doku" if NOTIZ_IM_BEFEHL.search(befehl) else "Code lesen"
        return "Shell, anderes"
    return "anderes"


def _median(werte):
    return sorted(werte)[len(werte) // 2] if werte else 0


def erkundung_rueckschau(ordner):
    """Was eine Sitzung liest, bevor sie das erste Mal etwas ändert, am Anfang und nach jeder Komprimierung.

    Das ist die Obergrenze dessen, was ein fertig mitgegebener Stand sparen kann: Notizen und Verlauf lassen sich
    vorab zusammenfassen, Code für die Aufgabe muss Claude trotzdem lesen.
    """
    wurzel = Path(ordner).expanduser()
    abschnitte = {"Anfang": [], "nach Komprimierung": []}  # je Abschnitt: (Aufrufe, Zeichen je Art)
    gesamt = 0
    for datei in sorted(wurzel.glob("*/*.jsonl")):  # nur Hauptsitzungen, Subagenten liegen tiefer
        offen, phase, aufrufe, zeichen = {}, "Anfang", 0, Counter()
        try:
            strom = datei.open("rb")
        except OSError:
            continue
        with strom:
            for zeile in strom:
                if b"compact_boundary" in zeile:
                    phase, aufrufe, zeichen = "nach Komprimierung", 0, Counter()
                    continue
                if b'"tool_use"' not in zeile and b'"tool_result"' not in zeile:
                    continue
                try:
                    eintrag = json.loads(zeile)
                except ValueError:
                    continue
                inhalt = (eintrag.get("message") or {}).get("content")
                for teil in inhalt if isinstance(inhalt, list) else []:
                    if not isinstance(teil, dict) or eintrag.get("isSidechain"):
                        continue
                    if teil.get("type") == "tool_use":
                        name = str(teil.get("name"))
                        if phase and name in belege.DATEIWERKZEUGE:
                            abschnitte[phase].append((aufrufe, zeichen))
                            phase = None  # ab hier wird gearbeitet
                        elif phase:
                            aufrufe += 1
                            offen[teil.get("id")] = _art(name, teil.get("input") or {})
                    elif teil.get("type") == "tool_result":
                        n = _laenge(teil.get("content"))
                        gesamt += n
                        art = offen.pop(teil.get("tool_use_id"), None)
                        if art and phase:
                            zeichen[art] += n

    print(f"Erkundung vor der ersten Änderung, {gesamt / 1e6:.0f} Mio. Zeichen Ergebnistext in den Hauptsitzungen")
    for phase, liste in abschnitte.items():
        summe = sum((z for _, z in liste), Counter())
        alles = sum(summe.values())
        print()
        print(f"{phase}: {len(liste)} Abschnitte, die mit einer Änderung enden")
        print(
            f"  im Median {_median([a for a, _ in liste])} Aufrufe und {_median([sum(z.values()) for _, z in liste])} "
            f"Zeichen, zusammen {_anteil(alles, gesamt)} aller Ergebnisse"
        )
        for art, n in summe.most_common():
            mit = sum(bool(z[art]) for _, z in liste)
            mitte = _median([z[art] for _, z in liste if z[art]])
            print(f"  {art:24} {_anteil(n, alles):>7}  in {mit} Abschnitten, dort im Median {mitte} Zeichen")


def _ergebnisse(datei):
    """(Werkzeug, Eingabe, Zeichen) je Werkzeugergebnis einer Protokolldatei."""
    offen = {}
    try:
        zeilen = datei.read_bytes().splitlines()
    except OSError:
        return
    for zeile in zeilen:
        if b'"tool_use"' not in zeile and b'"tool_result"' not in zeile:
            continue
        try:
            inhalt = (json.loads(zeile).get("message") or {}).get("content")
        except ValueError:
            continue
        for teil in inhalt if isinstance(inhalt, list) else []:
            if not isinstance(teil, dict):
                continue
            if teil.get("type") == "tool_use":
                offen[teil.get("id")] = (str(teil.get("name")), teil.get("input") or {})
            elif teil.get("type") == "tool_result" and teil.get("tool_use_id") in offen:
                yield (*offen.pop(teil["tool_use_id"]), _laenge(teil.get("content")))


def subagenten_rueckschau(ordner):
    """Was Subagenten in ihren Kontext holen: Anteil am Ganzen, wozu, und was davon schon jemand gelesen hatte.

    Ein Subagent beginnt ohne den Kontext der Sitzung und erkundet das Projekt neu. Was er dabei an Notizen liest,
    kann der Stand ersetzen, was er an Code sucht, der Lageplan verkürzen.
    """
    wurzel = Path(ordner).expanduser()
    haupt = sub = lesen = doppelt = sitzungen = 0
    arten, groessen, notizen = Counter(), [], []
    for hauptdatei in sorted(wurzel.glob("*/*.jsonl")):
        gelesen = set()
        for name, eingabe, n in _ergebnisse(hauptdatei):
            haupt += n
            if name == "Read":
                gelesen.add(str(eingabe.get("file_path")))
        kinder = sorted((hauptdatei.parent / hauptdatei.stem).rglob("*.jsonl"))
        sitzungen += bool(kinder)
        for kind in kinder:
            eigene, je_art = set(), Counter()
            for name, eingabe, n in _ergebnisse(kind):
                je_art[_art(name, eingabe)] += n
                if name == "Read":
                    pfad = str(eingabe.get("file_path"))
                    lesen += n
                    doppelt += n * (pfad in gelesen and pfad not in eigene)
                    eigene.add(pfad)
            gelesen |= eigene  # ab jetzt kennen auch die Geschwister diese Dateien
            arten += je_art
            groessen.append(sum(je_art.values()))
            if je_art["Notizen und Doku"]:
                notizen.append(je_art["Notizen und Doku"])
    sub = sum(groessen)
    print(
        f"Ergebnistext: Hauptsitzungen {haupt / 1e6:.0f} Mio. Zeichen, Subagenten {sub / 1e6:.0f} Mio. "
        f"({_anteil(sub, haupt + sub)})"
    )
    if not groessen:
        return
    groessen.sort()
    print(
        f"{len(groessen)} Subagenten in {sitzungen} Sitzungen, je Subagent im Median {_median(groessen)} Zeichen, "
        f"90 % bis {groessen[int(len(groessen) * 0.9)]}"
    )
    for art, n in arten.most_common():
        print(f"  {art:24} {_anteil(n, sub):>7}")
    print(
        f"{len(notizen)} Subagenten lesen Notizen oder Doku, dort im Median {_median(notizen)} Zeichen: "
        "Das kann der Stand zum Teil ersetzen"
    )
    print(
        f"Read in Subagenten: {lesen / 1e6:.1f} Mio. Zeichen, davon {_anteil(doppelt, lesen)} Dateien, "
        "die in derselben Sitzung schon jemand gelesen hatte"
    )


def _auftrag(datei):
    """(Auftragstext, Arbeitsordner) eines Subagenten: seine erste Nachricht."""
    try:
        with datei.open("rb") as f:
            for zeile in f:
                eintrag = json.loads(zeile)
                inhalt = (eintrag.get("message") or {}).get("content")
                if eintrag.get("type") == "user" and inhalt:
                    if isinstance(inhalt, list):
                        inhalt = " ".join(str(t.get("text", "")) for t in inhalt if isinstance(t, dict))
                    return str(inhalt), eintrag.get("cwd")
    except (OSError, ValueError, AttributeError):
        pass
    return "", None


def auftrag_rueckschau(ordner, umzug=()):
    """Trifft der Lageplan zum Auftrag die Dateien, die der Subagent dann wirklich gelesen hat?

    Nimmt jeden Subagenten der Historie, dessen Projekt es noch gibt und zu groß für den ganzen Lageplan ist,
    wählt aus dem heutigen Stand des Projekts die Dateien zu seinem Auftrag und vergleicht sie mit dem, was er
    gelesen oder geändert hat. Dateien, die der Auftrag selbst nennt, zählen nicht: Die musste niemand suchen.
    umzug: Paare (alter Ordner, neuer Ordner) für Projekte, die seither umgezogen sind.
    """
    import lageplan

    projekte, zeilen, fehlt, klein = {}, [], 0, 0
    for kind in sorted(Path(ordner).expanduser().glob("*/*/subagents/**/*.jsonl")):
        auftrag, cwd = _auftrag(kind)
        cwd = re.split(r"[\\/](?:\.claude[\\/])?\.?worktrees[\\/]", cwd or "")[0]  # Worktree: das Hauptprojekt nehmen
        for alt, neu in umzug:
            if cwd.lower().startswith(alt.lower()):
                cwd = neu
        if not cwd or not Path(cwd).is_dir():
            fehlt += 1
            continue
        if cwd not in projekte:
            pfade = lageplan.dateien(cwd)
            gross = len(pfade) >= lageplan.AB and not lageplan.passt_ganz(pfade)
            projekte[cwd] = (pfade, *lageplan.lies(cwd, pfade, mit_inhalt=True)) if gross else None
        if not projekte[cwd]:
            klein += 1
            continue
        pfade = projekte[cwd][0]
        klein_zu_pfad = {p.lower(): p for p in pfade}
        gesucht = set()
        for name, eingabe, _ in _ergebnisse(kind):
            if name in ("Read", "Edit"):
                # Vom Ende her vergleichen: Subagenten arbeiten oft in Worktrees, die es heute nicht mehr gibt
                teile = str(eingabe.get("file_path")).replace(BACKSLASH, "/").lower().split("/")
                gesucht |= {klein_zu_pfad.get("/".join(teile[i:])) for i in range(1, len(teile))}
        gesucht -= {None, *lageplan.genannte(pfade, auftrag)}
        if gesucht:
            gewaehlt = set(lageplan.waehle(*projekte[cwd], auftrag)[0])
            zeilen.append((len(gewaehlt & gesucht), len(gewaehlt), len(gesucht), len(pfade)))
    print(f"{fehlt} Subagenten ohne heutigen Projektordner, {klein} in Projekten mit ganzem oder ohne Lageplan")
    if not zeilen:
        return
    n = len(zeilen)
    print(f"{n} Subagenten in großen Projekten, die Code gelesen oder geändert haben, den ihr Auftrag nicht nannte:")
    print(f"  gewählte Dateien im Median {_median([g for _, g, _, _ in zeilen])}", end="")
    print(f", selbst gesuchte {_median([s for *_, s, _ in zeilen])}")
    print(f"  mindestens eine gesuchte Datei gewählt: {_anteil(sum(t > 0 for t, *_ in zeilen), n)}")
    print(f"  Anteil der gesuchten Dateien, die gewählt waren: {sum(t / s for t, _, s, _ in zeilen) / n:.0%}")
    print(f"  zum Vergleich, zufällige Auswahl gleicher Größe: {sum(g / p for _, g, _, p in zeilen) / n:.0%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ordner", default="~/.claude/projects")
    parser.add_argument("--alle", action="store_true", help="alle Befunde zeigen statt der häufigsten 40")
    parser.add_argument("--belege", action="store_true", help="statt der Befehle die Schlussnachrichten prüfen")
    parser.add_argument("--kontext", action="store_true", help="zeigen, wohin der Kontext geht")
    parser.add_argument("--erkundung", action="store_true", help="zeigen, was vor der ersten Änderung gelesen wird")
    parser.add_argument("--subagenten", action="store_true", help="zeigen, was Subagenten in den Kontext holen")
    parser.add_argument("--auftrag", action="store_true", help="prüfen, ob der Lageplan zum Auftrag trifft")
    parser.add_argument("--umzug", action="append", default=[], metavar="ALT=NEU", help="Projekt zog um")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    for gewaehlt, lauf in (
        (args.belege, belege_rueckschau),
        (args.kontext, kontext_rueckschau),
        (args.erkundung, erkundung_rueckschau),
        (args.subagenten, subagenten_rueckschau),
    ):
        if gewaehlt:
            lauf(args.ordner)
            return
    if args.auftrag:
        auftrag_rueckschau(args.ordner, [u.split("=", 1) for u in args.umzug])
        return
    bauaufsicht.SCHRANKEN = [s for s in bauaufsicht.SCHRANKEN if s is not schranke_geheimnisse]
    schranke_loeschen.FEHLENDES_IST_HARMLOS = False  # Ziele fehlen hier nur, weil sie längst gelöscht sind

    gesamt, tage = 0, set()
    befunde = Counter()
    je_schranke = Counter()
    unklar = 0
    for tag, werkzeug, befehl, cwd in befehle(args.ordner):
        gesamt += 1
        tage.add(tag)
        try:
            befund = bauaufsicht.entscheide({"tool_name": werkzeug, "tool_input": {"command": befehl}, "cwd": cwd})
        except Exception as fehler:  # ein Absturz hier wäre im Hook eine Sperre: sichtbar machen statt abbrechen
            befund = {"urteil": "absturz", "schranke": type(fehler).__name__, "grund": str(fehler)}
        if befund and UNKLAR in befund["grund"]:
            unklar += 1
        elif befund:
            befunde[(befund["urteil"], befund["schranke"], befund["grund"], befehl)] += 1
            je_schranke[(befund["schranke"], befund["urteil"])] += 1

    treffer = sum(befunde.values())
    print(f"{gesamt} Befehle an {len(tage)} Tagen")
    print(f"{treffer} Befunde, das sind {treffer / max(len(tage), 1):.1f} pro Tag ({len(befunde)} verschiedene)")
    for (schranke, urteil), anzahl in sorted(je_schranke.items()):
        print(f"  {schranke}: {anzahl}x {urteil}")
    print(f"{unklar} weitere nicht beurteilbar: Ordner oder Zweig gibt es heute nicht mehr")
    print()
    for (urteil, schranke, grund, befehl), anzahl in befunde.most_common(None if args.alle else 40):
        kurz = " ".join(befehl.split())
        print(f"{anzahl}x {urteil} [{schranke}] {grund}\n    {kurz[:300]}")


if __name__ == "__main__":
    main()
