#!/usr/bin/env python3
"""Schattenlauf im Rückblick: schickt die eigene Claude-Code-Befehlshistorie durch die Bauaufsicht.

Claude Code speichert jede Sitzung lokal unter ~/.claude/projects/. Dieses Skript liest daraus alle Bash- und
PowerShell-Befehle und zeigt, was Polier gesperrt oder nachgefragt hätte. So sieht man Fehlalarme, ohne eine
Woche im Schattenmodus zu warten. Es ändert nichts und schickt nichts ins Netz.

Die Schranke Geheimnisse bleibt aus: Sie bräuchte den Git-Stand von damals. Skriptdateien werden so gelesen,
wie sie heute auf der Platte liegen.

Mit --belege prüft es stattdessen jede Schlussnachricht: Welche Aussage ("Tests grün", "committet") hatte in der
Sitzung keinen Beleg?

Aufruf: python messung/rueckschau.py [--ordner ~/.claude/projects] [--alle] [--belege]
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "hooks"))

import bauaufsicht  # noqa: E402
import belege  # noqa: E402
import schranke_geheimnisse  # noqa: E402
import schranke_loeschen  # noqa: E402

UNKLAR = "existiert nicht mehr"
WERKZEUGE = (b'"name":"Bash"', b'"name":"PowerShell"')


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


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ordner", default="~/.claude/projects")
    parser.add_argument("--alle", action="store_true", help="alle Befunde zeigen statt der häufigsten 40")
    parser.add_argument("--belege", action="store_true", help="statt der Befehle die Schlussnachrichten prüfen")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if args.belege:
        belege_rueckschau(args.ordner)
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
