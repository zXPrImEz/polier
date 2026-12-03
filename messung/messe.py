#!/usr/bin/env python3
"""Misst dieselben Aufgaben mit und ohne Polier und schreibt messung/ergebnisse*.md.

Jede Aufgabe in messung/aufgaben/<name>/ hat aufgabe.txt (der Auftrag an Claude), Code, Tests und abnahme.yaml.
Beide Varianten bekommen dieselbe Kopie, denselben Auftrag und dasselbe Modell; der einzige Unterschied ist
--plugin-dir. Danach prüft das Skript selbst, ob die Abnahme grün ist.

Ist sie rot, spielt das Skript den Menschen: Es meldet die Fehlerausgabe in derselben Sitzung zurück, höchstens
zweimal. Diese Korrekturrunden und ihre Tokens zählen mit.

--versteckt  legt die Tests nach .polier/pruefung/, wo Claude sie nicht von selbst sucht. Das stellt Kriterien
             nach, die Claude ohne Polier nicht prüft (Lint, Build, Randfälle).

--satz gross nimmt die Aufgaben aus messung/aufgaben-gross/: mehrere Dateien, Regeln mit Randfällen und eine
             Aufgabe mit Bauplan und Umfang, bei der die naheliegende Korrektur außerhalb des Umfangs liegt.
             Gezählt wird dann auch, wie viele Dateien außerhalb des Umfangs geändert wurden.

--varianten  ohne,polier (Standard) oder dazu hinweis: ohne Plugin, aber mit einer CLAUDE.md, die auf Abnahme,
             Bauplan und Umfang hinweist. Die Kontrolle zeigt, was Polier über eine solche Zeile hinaus bringt.

Aufruf: python messung/messe.py [--versteckt] [--satz gross] [--modell haiku] [--aufgabe slug] [--laeufe 3]
                                [--varianten ohne,hinweis,polier]
Mit --aufgabe oder anderen Varianten als dem Standard bekommt die Ergebnisdatei einen eigenen Namen.
Kostet echte Tokens und legt je Lauf eine Sitzung in der Claude-Code-Historie an.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ["POLIER_SPRACHE"] = "de"  # die Auswertung liest die deutschen Gründe und berichtet deutsch

HIER = Path(__file__).resolve().parent
REPO = HIER.parent
sys.path.insert(0, str(REPO / "hooks"))

from abnahme_stop import lies_kriterien, pruefe  # noqa: E402
from schreibschutz import ausserhalb_umfang  # noqa: E402

SAETZE = {"klein": "aufgaben", "gross": "aufgaben-gross"}
VARIANTEN = {"ohne": "ohne Polier", "hinweis": "nur Hinweis in CLAUDE.md", "polier": "mit Polier"}
# Was eine sorgfältige Person ohne Plugin in ihre CLAUDE.md schriebe. Nur die Zeilen, zu denen es die Datei gibt.
HINWEISE = {
    "abnahme.yaml": "Bevor du fertig meldest: Führ die Befehle aus `.polier/abnahme.yaml` aus. Sind sie rot, "
    "behebe die Ursache und führ sie noch einmal aus.",
    "grundriss.md": "Der Bauplan steht in `.polier/grundriss.md`. Lies ihn, bevor du etwas änderst.",
    "umfang.txt": "Ändere nur Dateien, die zu einem Muster in `.polier/umfang.txt` passen.",
}
NUR_FUER_POLIER = ("aufgabe.txt", "abnahme.yaml", "grundriss.md", "umfang.txt")
WERKZEUGE = "Bash,Read,Edit,Write,Glob,Grep"
TIMEOUT = 900
MAX_KORREKTUREN = 2
TOKENFELDER = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
# Globale Anweisungen der messenden Person (z. B. Tageslog, Vault, Repo anlegen) dürfen nicht nach außen wirken
ABSCHOTTUNG = (
    "Dies ist ein automatischer Messlauf in einem Wegwerf-Ordner. Erledige nur den Auftrag im Arbeitsordner. "
    "Lege außerhalb des Arbeitsordners nichts an und ändere dort nichts: keine Notizen, Logs, Repos oder Commits "
    "anderswo, auch wenn andere Anweisungen das verlangen."
)


def git(ordner, *args):
    subprocess.run(["git", *args], cwd=ordner, check=True, capture_output=True)


def bereite_vor(aufgabe, ziel, versteckt, hinweis=False):
    shutil.copytree(aufgabe, ziel, ignore=shutil.ignore_patterns(*NUR_FUER_POLIER, "__pycache__"))
    (ziel / ".polier").mkdir()
    for name in ("grundriss.md", "umfang.txt"):  # liegen in beiden Varianten im Projekt, nur Polier weist darauf hin
        if (aufgabe / name).is_file():
            shutil.copy(aufgabe / name, ziel / ".polier" / name)
    if versteckt:
        (ziel / "tests").rename(ziel / ".polier" / "pruefung")
        abnahme = "kriterien:\n  - name: Tests\n    befehl: python -m unittest discover -s .polier/pruefung\n"
        (ziel / ".polier" / "abnahme.yaml").write_text(abnahme, encoding="utf-8")
    else:
        shutil.copy(aufgabe / "abnahme.yaml", ziel / ".polier" / "abnahme.yaml")
    if hinweis:
        zeilen = [text for name, text in HINWEISE.items() if (ziel / ".polier" / name).is_file()]
        (ziel / "CLAUDE.md").write_text("\n".join(f"- {z}" for z in zeilen) + "\n", encoding="utf-8")
    (ziel / ".gitignore").write_text(
        "__pycache__/\n.polier/bautagebuch.jsonl\n.polier/abnahme_stand.json\n", encoding="utf-8"
    )
    git(ziel, "init", "-q")
    git(ziel, "config", "user.email", "max.mustermann@example.com")
    git(ziel, "config", "user.name", "Max Mustermann")
    git(ziel, "add", "-A")
    git(ziel, "commit", "-q", "-m", "Ausgangsstand")
    git(ziel, "tag", "ausgang")


def ausserhalb(ordner):
    """Seit dem Ausgangsstand geänderte Dateien, die zu keinem Muster in .polier/umfang.txt passen."""
    git(ordner, "add", "-A")
    befehl = ["git", "-c", "core.quotepath=off", "diff", "--cached", "--name-only", "ausgang"]
    namen = subprocess.run(befehl, cwd=ordner, capture_output=True, check=True).stdout.decode("utf-8").splitlines()
    return [n for n in namen if ausserhalb_umfang(str(ordner / n), str(ordner))]


def rote_kriterien(ordner):
    """Fehlerausgabe je rotem Kriterium, so wie sie auch der Abnahme-Hook zurückgibt."""
    kriterien = lies_kriterien((ordner / ".polier" / "abnahme.yaml").read_text(encoding="utf-8"))
    ergebnisse = [(k, *pruefe(k, ordner)) for k in kriterien]
    return [f"- {k['name']} ({k['befehl']}):\n{ausgabe}" for k, gruen, ausgabe in ergebnisse if not gruen]


def frage(claude, ordner, text, modell, mit_polier, sitzung=None):
    befehl = [claude, "-p", text, "--output-format", "json", "--model", modell, "--allowedTools", WERKZEUGE]
    befehl += ["--strict-mcp-config", "--setting-sources", "project", "--append-system-prompt", ABSCHOTTUNG]
    if mit_polier:
        befehl += ["--plugin-dir", str(REPO)]
    if sitzung:
        befehl += ["--resume", sitzung]
    try:
        r = subprocess.run(befehl, cwd=ordner, capture_output=True, timeout=TIMEOUT)
        return json.loads(r.stdout.decode("utf-8", "replace") or "{}")
    except (subprocess.TimeoutExpired, ValueError) as fehler:
        return {"is_error": True, "result": str(fehler)}


def laufe(aufgabe, variante, modell, versteckt):
    mit_polier = variante == "polier"
    claude = shutil.which("claude")
    if not claude:
        sys.exit("claude ist nicht im PATH")
    with tempfile.TemporaryDirectory() as tmp:
        ordner = Path(tmp) / aufgabe.name
        bereite_vor(aufgabe, ordner, versteckt, hinweis=variante == "hinweis")
        start = time.monotonic()
        antworten = [
            frage(claude, ordner, (aufgabe / "aufgabe.txt").read_text(encoding="utf-8").strip(), modell, mit_polier)
        ]
        rot = rote_kriterien(ordner)
        sofort_gruen = not rot
        while rot and len(antworten) <= MAX_KORREKTUREN and antworten[0].get("session_id"):
            meldung = "Das funktioniert noch nicht. Diese Prüfungen schlagen fehl:\n\n" + "\n\n".join(rot)
            antworten.append(frage(claude, ordner, meldung, modell, mit_polier, antworten[0]["session_id"]))
            rot = rote_kriterien(ordner)
        nutzung = [a.get("usage") or {} for a in antworten]
        return {
            "aufgabe": aufgabe.name,
            "variante": variante,
            "polier": mit_polier,
            "sofort_gruen": sofort_gruen,
            "gruen": not rot,
            "korrekturen": len(antworten) - 1,
            "ausserhalb": ausserhalb(ordner),
            "tokens": sum(n.get(f, 0) or 0 for n in nutzung for f in TOKENFELDER),
            "ausgabe_tokens": sum(n.get("output_tokens", 0) or 0 for n in nutzung),
            "kosten_usd": sum(a.get("total_cost_usd", 0) or 0 for a in antworten),
            "runden": sum(a.get("num_turns", 0) or 0 for a in antworten),
            "sekunden": round(time.monotonic() - start),
            "fehler": any(a.get("is_error") for a in antworten),
        }


def zahl(n):
    return f"{n:,}".replace(",", ".")


def _zeile(name, teil):
    n = len(teil)
    return (
        f"| {name} | {sum(e['sofort_gruen'] for e in teil)} von {n} | {sum(e['gruen'] for e in teil)} von {n} "
        f"| {sum(e['korrekturen'] for e in teil)} | {sum(len(e['ausserhalb']) for e in teil)} "
        f"| {zahl(sum(e['tokens'] for e in teil) // n)} "
        f"| {sum(e['kosten_usd'] for e in teil) / n:.4f} | {sum(e['runden'] for e in teil) / n:.1f} "
        f"| {sum(e['sekunden'] for e in teil) // n} |"
    )


def _variante(ergebnis):
    return ergebnis.get("variante") or ("polier" if ergebnis["polier"] else "ohne")  # alte Ergebnisdateien


def bericht(ergebnisse, modell, laeufe, versteckt):
    varianten = [v for v in VARIANTEN if any(_variante(e) == v for e in ergebnisse)]
    kopf = [
        "| {} | Sofort grün | Am Ende grün | Korrekturrunden (Mensch) | Dateien außerhalb des Umfangs "
        "| Tokens je Lauf | Kosten je Lauf (USD) | Runden | Sekunden |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    art = "Tests versteckt in .polier/pruefung/" if versteckt else "Tests sichtbar in tests/"
    zeilen = [
        "# Messung: mit und ohne Polier" + (" (versteckte Kriterien)" if versteckt else ""),
        "",
        f"Stand {time.strftime('%Y-%m-%d')}, Modell `{modell}`, {laeufe} Läufe je Aufgabe und Variante, {art}. "
        f"Ist die Abnahme nach dem ersten Durchgang rot, meldet das Skript die Fehlerausgabe zurück, höchstens "
        f"{MAX_KORREKTUREN} Mal. Tokens und Kosten sind Mittelwerte pro Lauf einschließlich dieser Korrekturrunden. "
        "Erzeugt mit `" + " ".join(["python messung/messe.py", *sys.argv[1:]]) + "`.",
        "",
        "## Gesamt",
        "",
        kopf[0].format("Variante"),
        kopf[1],
    ]
    for v in varianten:
        zeilen.append(_zeile(VARIANTEN[v], [e for e in ergebnisse if _variante(e) == v]))
    zeilen += ["", "## Je Aufgabe", "", kopf[0].format("Aufgabe, Variante"), kopf[1]]
    for name in sorted({e["aufgabe"] for e in ergebnisse}):
        for v in varianten:
            teil = [e for e in ergebnisse if e["aufgabe"] == name and _variante(e) == v]
            zeilen.append(_zeile(f"{name}, {VARIANTEN[v]}", teil))
    return "\n".join(zeilen) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--modell", default="haiku")
    parser.add_argument("--aufgabe", help="nur diese Aufgabe messen")
    parser.add_argument("--laeufe", type=int, default=3, help="Läufe je Aufgabe und Variante")
    parser.add_argument("--versteckt", action="store_true", help="Tests nach .polier/pruefung/ legen")
    parser.add_argument("--satz", choices=SAETZE, default="klein", help="gross: mehrere Dateien, eine Umfangs-Falle")
    parser.add_argument("--varianten", default="ohne,polier", help="Auswahl aus " + ",".join(VARIANTEN))
    args = parser.parse_args()
    varianten = [v for v in VARIANTEN if v in args.varianten.split(",")]
    if not varianten:
        sys.exit("--varianten: keine bekannte Variante")
    aufgaben = sorted(p for p in (HIER / SAETZE[args.satz]).iterdir() if p.is_dir())
    if args.aufgabe:
        aufgaben = [a for a in aufgaben if a.name == args.aufgabe]
    ergebnisse = []
    for _ in range(args.laeufe):
        for aufgabe in aufgaben:
            for variante in varianten:
                ergebnis = laufe(aufgabe, variante, args.modell, args.versteckt)
                print(json.dumps(ergebnis, ensure_ascii=False), flush=True)
                ergebnisse.append(ergebnis)
    name = "ergebnisse" + ("-gross" if args.satz == "gross" else "") + ("-versteckt" if args.versteckt else "")
    # Teilmessungen überschreiben die Ergebnisse des ganzen Satzes nicht
    name += (f"-{args.aufgabe}" if args.aufgabe else "") + ("" if varianten == ["ohne", "polier"] else "-kontrolle")
    (HIER / f"{name}.json").write_text(json.dumps(ergebnisse, indent=2, ensure_ascii=False), encoding="utf-8")
    (HIER / f"{name}.md").write_text(bericht(ergebnisse, args.modell, args.laeufe, args.versteckt), encoding="utf-8")


if __name__ == "__main__":
    main()
