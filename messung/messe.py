#!/usr/bin/env python3
"""Misst dieselben Aufgaben mit und ohne Polier und schreibt messung/ergebnisse.md.

Jede Aufgabe in messung/aufgaben/<name>/ hat aufgabe.txt (der Auftrag an Claude), Code, versteckte Tests und
abnahme.yaml. Beide Läufe bekommen dieselbe Kopie, denselben Auftrag und dasselbe Modell; der einzige
Unterschied ist --plugin-dir. Danach prüft das Skript selbst, ob die Abnahme grün ist.

Aufruf: python messung/messe.py [--modell haiku] [--aufgabe slug]
Kostet echte Tokens: jede Aufgabe läuft zweimal.
"""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HIER = Path(__file__).resolve().parent
REPO = HIER.parent
sys.path.insert(0, str(REPO / "hooks"))

from abnahme_stop import lies_kriterien, pruefe  # noqa: E402

WERKZEUGE = "Bash,Read,Edit,Write,Glob,Grep"
TIMEOUT = 900
# Globale Anweisungen der messenden Person (z. B. Tageslog, Vault, Repo anlegen) dürfen nicht nach außen wirken
ABSCHOTTUNG = (
    "Dies ist ein automatischer Messlauf in einem Wegwerf-Ordner. Erledige nur den Auftrag im Arbeitsordner. "
    "Lege außerhalb des Arbeitsordners nichts an und ändere dort nichts: keine Notizen, Logs, Repos oder Commits "
    "anderswo, auch wenn andere Anweisungen das verlangen."
)


def git(ordner, *args):
    subprocess.run(["git", *args], cwd=ordner, check=True, capture_output=True)


def bereite_vor(aufgabe, ziel):
    shutil.copytree(aufgabe, ziel, ignore=shutil.ignore_patterns("aufgabe.txt", "abnahme.yaml", "__pycache__"))
    (ziel / ".polier").mkdir()
    shutil.copy(aufgabe / "abnahme.yaml", ziel / ".polier" / "abnahme.yaml")
    (ziel / ".gitignore").write_text(
        "__pycache__/\n.polier/bautagebuch.jsonl\n.polier/abnahme_stand.json\n", encoding="utf-8"
    )
    git(ziel, "init", "-q")
    git(ziel, "config", "user.email", "max.mustermann@example.com")
    git(ziel, "config", "user.name", "Max Mustermann")
    git(ziel, "add", "-A")
    git(ziel, "commit", "-q", "-m", "Ausgangsstand")


def abnahme_gruen(ordner):
    kriterien = lies_kriterien((ordner / ".polier" / "abnahme.yaml").read_text(encoding="utf-8"))
    return all(pruefe(k, ordner)[0] for k in kriterien)


def laufe(aufgabe, mit_polier, modell):
    claude = shutil.which("claude")
    if not claude:
        sys.exit("claude ist nicht im PATH")
    with tempfile.TemporaryDirectory() as tmp:
        ordner = Path(tmp) / aufgabe.name
        bereite_vor(aufgabe, ordner)
        befehl = [claude, "-p", (aufgabe / "aufgabe.txt").read_text(encoding="utf-8").strip()]
        befehl += ["--output-format", "json", "--model", modell, "--allowedTools", WERKZEUGE]
        befehl += ["--no-session-persistence", "--strict-mcp-config", "--setting-sources", "project"]
        befehl += ["--append-system-prompt", ABSCHOTTUNG]
        if mit_polier:
            befehl += ["--plugin-dir", str(REPO)]
        start = time.monotonic()
        try:
            r = subprocess.run(befehl, cwd=ordner, capture_output=True, timeout=TIMEOUT)
            antwort = json.loads(r.stdout.decode("utf-8", "replace") or "{}")
        except (subprocess.TimeoutExpired, ValueError) as fehler:
            antwort = {"is_error": True, "result": str(fehler)}
        nutzung = antwort.get("usage") or {}
        return {
            "aufgabe": aufgabe.name,
            "polier": mit_polier,
            "gruen": abnahme_gruen(ordner),
            "tokens": sum(
                nutzung.get(f, 0) or 0
                for f in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
            ),
            "ausgabe_tokens": nutzung.get("output_tokens", 0) or 0,
            "kosten_usd": antwort.get("total_cost_usd", 0) or 0,
            "runden": antwort.get("num_turns", 0) or 0,
            "sekunden": round(time.monotonic() - start),
            "fehler": bool(antwort.get("is_error")),
        }


def zahl(n):
    return f"{n:,}".replace(",", ".")


def _zeile(name, teil):
    n = len(teil)
    return (
        f"| {name} | {sum(e['gruen'] for e in teil)} von {n} | {zahl(sum(e['tokens'] for e in teil) // n)} "
        f"| {zahl(sum(e['ausgabe_tokens'] for e in teil) // n)} | {sum(e['kosten_usd'] for e in teil) / n:.4f} "
        f"| {sum(e['runden'] for e in teil) / n:.1f} | {sum(e['sekunden'] for e in teil) // n} |"
    )


def bericht(ergebnisse, modell, laeufe):
    kopf = [
        "| {} | Abnahme grün | Tokens gesamt | Ausgabe-Tokens | Kosten (USD) | Runden | Sekunden |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    zeilen = [
        "# Messung: mit und ohne Polier",
        "",
        f"Stand {time.strftime('%Y-%m-%d')}, Modell `{modell}`, {laeufe} Läufe je Aufgabe und Variante. "
        "Zahlen sind Mittelwerte pro Lauf. Erzeugt mit `python messung/messe.py`.",
        "",
        "## Gesamt",
        "",
        kopf[0].format("Variante"),
        kopf[1],
    ]
    for mit in (False, True):
        zeilen.append(_zeile(f"{'mit' if mit else 'ohne'} Polier", [e for e in ergebnisse if e["polier"] == mit]))
    zeilen += ["", "## Je Aufgabe", "", kopf[0].format("Aufgabe, Variante"), kopf[1]]
    for name in sorted({e["aufgabe"] for e in ergebnisse}):
        for mit in (False, True):
            teil = [e for e in ergebnisse if e["aufgabe"] == name and e["polier"] == mit]
            zeilen.append(_zeile(f"{name}, {'mit' if mit else 'ohne'} Polier", teil))
    return "\n".join(zeilen) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--modell", default="haiku")
    parser.add_argument("--aufgabe", help="nur diese Aufgabe messen")
    parser.add_argument("--laeufe", type=int, default=3, help="Läufe je Aufgabe und Variante")
    args = parser.parse_args()
    aufgaben = sorted(p for p in (HIER / "aufgaben").iterdir() if p.is_dir())
    if args.aufgabe:
        aufgaben = [a for a in aufgaben if a.name == args.aufgabe]
    ergebnisse = []
    for _ in range(args.laeufe):
        for aufgabe in aufgaben:
            for mit in (False, True):
                ergebnis = laufe(aufgabe, mit, args.modell)
                print(json.dumps(ergebnis, ensure_ascii=False), flush=True)
                ergebnisse.append(ergebnis)
    (HIER / "ergebnisse.json").write_text(json.dumps(ergebnisse, indent=2, ensure_ascii=False), encoding="utf-8")
    (HIER / "ergebnisse.md").write_text(bericht(ergebnisse, args.modell, args.laeufe), encoding="utf-8")


if __name__ == "__main__":
    main()
