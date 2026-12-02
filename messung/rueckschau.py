#!/usr/bin/env python3
"""Schattenlauf im Rückblick: schickt die eigene Claude-Code-Befehlshistorie durch die Bauaufsicht.

Claude Code speichert jede Sitzung lokal unter ~/.claude/projects/. Dieses Skript liest daraus alle Bash- und
PowerShell-Befehle und zeigt, was Polier gesperrt oder nachgefragt hätte. So sieht man Fehlalarme, ohne eine
Woche im Schattenmodus zu warten. Es ändert nichts und schickt nichts ins Netz.

Die Schranke Geheimnisse bleibt aus: Sie bräuchte den Git-Stand von damals. Skriptdateien werden so gelesen,
wie sie heute auf der Platte liegen.

Aufruf: python messung/rueckschau.py [--ordner ~/.claude/projects] [--alle]
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "hooks"))

import bauaufsicht  # noqa: E402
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


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ordner", default="~/.claude/projects")
    parser.add_argument("--alle", action="store_true", help="alle Befunde zeigen statt der häufigsten 40")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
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
