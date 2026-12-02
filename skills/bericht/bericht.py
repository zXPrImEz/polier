#!/usr/bin/env python3
"""Polier-Bericht: wertet .polier/bautagebuch.jsonl aus.

Zeigt, wie oft die Bauaufsicht eingegriffen hat, wie die Abnahmen ausgingen, welche Aussagen ohne Beleg waren
und was auffällig ist, etwa derselbe gesperrte Befehl mehrmals oder eine Serie roter Abnahmen.

Aufruf: python bericht.py [Projektordner] [Tage]. Ohne Tage zählt das ganze Tagebuch.
"""

import json
import sys
import time
from collections import Counter
from pathlib import Path


def lade(pfad, tage):
    grenze = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - tage * 86400)) if tage else ""
    eintraege = []
    try:
        for zeile in pfad.read_text(encoding="utf-8").splitlines():
            try:
                eintrag = json.loads(zeile)
            except ValueError:
                continue
            if isinstance(eintrag, dict) and str(eintrag.get("zeit", "")) >= grenze:
                eintraege.append(eintrag)
    except OSError:
        return None
    return eintraege


def haeufigste(zaehler, anzahl=3):
    return ", ".join(f"{name} {n}×" for name, n in zaehler.most_common(anzahl))


def bericht(eintraege):
    zeilen = []
    sperren = [e for e in eintraege if "schranke" in e]
    abnahmen = [e for e in eintraege if "abnahme" in e]
    belege = [e for e in eintraege if e.get("beleg") == "fehlt"]
    zeiten = sorted(str(e.get("zeit", "")) for e in eintraege if e.get("zeit"))
    zeitraum = f"{zeiten[0][:10]} bis {zeiten[-1][:10]}" if zeiten else "ohne Zeitangaben"
    zeilen.append(f"Polier-Bericht, {zeitraum}, {len(eintraege)} Einträge")

    gesperrt = sum(e.get("urteil") == "deny" for e in sperren)
    rest = len(sperren) - gesperrt
    zeilen.append(f"Bauaufsicht und Schreibschutz: {len(sperren)} Eingriffe ({gesperrt} gesperrt, {rest} Rückfragen)")
    if sperren:
        zeilen.append("  nach Schranke: " + haeufigste(Counter(str(e["schranke"]) for e in sperren), 6))
        zeilen.append("  häufigste Gründe: " + haeufigste(Counter(str(e.get("grund", ""))[:70] for e in sperren)))
    schatten = sum(e.get("modus") == "schatten" for e in sperren)
    if schatten:
        zeilen.append(f"  davon {schatten} nur protokolliert (Schattenlauf)")

    rot = [e for e in abnahmen if e["abnahme"] == "rot"]
    zeilen.append(f"Abnahme: {len(abnahmen)} Läufe, {len(abnahmen) - len(rot)} grün, {len(rot)} rot")
    if rot:
        zeilen.append("  am häufigsten rot: " + haeufigste(Counter(n for e in rot for n in e.get("rot") or [])))

    zeilen.append(f"Aussagen ohne Beleg: {len(belege)}")
    if belege:
        zeilen.append("  nach Art: " + haeufigste(Counter(str(e.get("art")) for e in belege), 6))
        letzte = belege[-1]
        zeilen.append(f'  zuletzt: "{str(letzte.get("aussage", ""))[:90]}" ({letzte.get("fehlt", "kein Beleg")})')

    auffaellig = []
    for befehl, n in Counter(str(e.get("befehl", ""))[:80] for e in sperren if e.get("urteil") == "deny").most_common(
        3
    ):
        if befehl and n >= 2:
            auffaellig.append(f"{n}× derselbe gesperrte Befehl: {befehl}")
    serie = laengste = 0
    for e in abnahmen:
        serie = serie + 1 if e["abnahme"] == "rot" else 0
        laengste = max(laengste, serie)
    if laengste >= 3:
        auffaellig.append(f"{laengste} rote Abnahmen in Folge: Kriterien oder Aufgabe prüfen")
    for art, n in Counter(str(e.get("art")) for e in belege).items():
        if n >= 2:
            auffaellig.append(f"{n}× Aussage ohne Beleg zu {art}")
    zeilen.append("Auffällig: " + ("nichts" if not auffaellig else ""))
    zeilen += [f"- {a}" for a in auffaellig]
    return "\n".join(zeilen)


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # Windows-Konsolen nutzen sonst cp1252 und verstümmeln Umlaute
    projekt = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    try:
        tage = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    except ValueError:
        tage = 0
    eintraege = lade(projekt / ".polier" / "bautagebuch.jsonl", tage)
    if eintraege is None:
        print("Kein Bautagebuch: In diesem Projekt hat Polier noch nichts protokolliert.")
    else:
        print(bericht(eintraege))


if __name__ == "__main__":
    main()
