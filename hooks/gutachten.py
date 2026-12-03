"""Polier-Gutachten: bereitet die aktuelle Änderung als eine Datei für den Gutachter auf.

Der Gutachter muss so nicht selbst mit git suchen. Das spart ihm mehrere Runden und macht seine Grundlage
für jeden Lauf gleich. Die Datei beginnt mit dem, was sich mechanisch feststellen lässt: neue Importe, die
im Projekt nirgends deklariert sind. Das sind die Kandidaten für erfundene Pakete.
Nur Python-Standardbibliothek.
"""

import json
import os
import re
import sys

from sprache import t

MAX_ZEICHEN = 80_000  # rund 20.000 Tokens; größere Änderungen liest der Gutachter gezielt nach
MAX_NEUE_DATEI = 400  # Zeilen je neuer Datei
DEKLARATIONEN = ("requirements.txt", "requirements-dev.txt", "pyproject.toml", "setup.py", "setup.cfg", "Pipfile")
NODE_EIGENE = {
    "assert", "buffer", "child_process", "cluster", "crypto", "dns", "events", "fs", "http", "http2", "https",
    "module", "net", "os", "path", "perf_hooks", "process", "querystring", "readline", "stream", "string_decoder",
    "test", "timers", "tls", "tty", "url", "util", "v8", "vm", "worker_threads", "zlib",
}  # fmt: skip
JS_ENDUNGEN = (".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".vue", ".svelte")
PY_IMPORT = re.compile(r"^\+\s*(?:import\s+([A-Za-z_]\w*)|from\s+([A-Za-z_]\w*)[\w.]*\s+import\b)", re.M)
JS_IMPORT = re.compile(
    r"""^\+.*?(?:\bfrom\s+|\brequire\(\s*|\bimport\(\s*|^\+\s*import\s+)['"]([^'"./][^'"]*)['"]""", re.M
)


def _git(projekt, *args):
    import subprocess

    try:
        r = subprocess.run(["git", *args], cwd=projekt, capture_output=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""


def _lies(pfad, grenze=200_000):
    try:
        with open(pfad, encoding="utf-8", errors="replace") as f:
            return f.read(grenze)
    except OSError:
        return ""


def undeklarierte_importe(diff, projekt):
    """Neue Importe, die weder zur Sprache gehören noch im Projekt liegen noch irgendwo deklariert sind."""
    funde = []
    # Je Sprache nur die Abschnitte ihrer Dateien: "import React from 'react'" ist kein Python-Import
    python, javascript = [], []
    for abschnitt in re.split(r"^(?=\+\+\+ )", diff, flags=re.M):
        endung = os.path.splitext(abschnitt.split("\n", 1)[0].strip())[1].lower()
        if endung == ".py":
            python.append(abschnitt)
        elif endung in JS_ENDUNGEN:
            javascript.append(abschnitt)
    diff_py, diff_js = "\n".join(python), "\n".join(javascript)
    deklariert = " ".join(_lies(os.path.join(projekt, n)) for n in DEKLARATIONEN).lower().replace("_", "-")
    eingebaut = getattr(sys, "stdlib_module_names", None)
    for treffer in PY_IMPORT.finditer(diff_py) if eingebaut else ():
        name = treffer.group(1) or treffer.group(2)
        lokal = any(os.path.exists(os.path.join(projekt, o, name + e)) for o in ("", "src") for e in ("", ".py"))
        if name not in eingebaut and not lokal and name.lower().replace("_", "-") not in deklariert:
            funde.append(f"{name} (Python)")
    try:
        paket = json.loads(_lies(os.path.join(projekt, "package.json")) or "{}")
    except ValueError:
        paket = {}
    bekannt = {n for feld in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies")
               for n in (paket.get(feld) or {})}  # fmt: skip
    for treffer in JS_IMPORT.finditer(diff_js) if paket else ():
        teile = treffer.group(1).split("/")
        name = "/".join(teile[:2]) if teile[0].startswith("@") else teile[0]
        if not name.startswith(("node:", "#", "~", "@/")) and name not in NODE_EIGENE and name not in bekannt:
            funde.append(f"{name} (JavaScript)")
    return sorted(set(funde))


def schreibe_auftrag(projekt, ausgenommen=(), basis="HEAD"):
    """Schreibt .polier/aenderung.diff (alles seit basis) und gibt den Pfad relativ zum Projekt zurück."""
    diff = _git(projekt, "diff", basis, "--no-color", "--no-ext-diff", "--", ".", *ausgenommen)
    neue = [
        n
        for n in _git(projekt, "ls-files", "--others", "--exclude-standard", "-z", "--", ".", *ausgenommen).split("\0")
        if n
    ]
    stuecke = [diff]
    for name in neue:
        zeilen = _lies(os.path.join(projekt, name)).splitlines()
        if "\0" in "".join(zeilen[:5]):
            stuecke.append(f"diff --git a/{name} b/{name}\n" + t("neue Binärdatei", "new binary file") + "\n")
            continue
        mehr = len(zeilen) - MAX_NEUE_DATEI
        rest = t(f"\n+… ({mehr} weitere Zeilen)", f"\n+… ({mehr} more lines)") if mehr > 0 else ""
        inhalt = "\n".join("+" + z for z in zeilen[:MAX_NEUE_DATEI])
        stuecke.append(
            f"diff --git a/{name} b/{name}\n"
            + t("neue Datei", "new file")
            + f"\n--- /dev/null\n+++ b/{name}\n{inhalt}{rest}\n"
        )
    alles = "\n".join(s for s in stuecke if s)
    kopf = [
        t("# Änderung für das Polier-Gutachten", "# Change for the Polier review"),
        "",
        _git(projekt, "status", "--short", "--", ".", *ausgenommen).rstrip(),
    ]
    importe = undeklarierte_importe(alles, projekt)
    if importe:
        kopf += [
            "",
            t(
                "Neue Importe, die im Projekt nirgends deklariert sind (prüfen, ob es sie wirklich gibt):",
                "New imports that are not declared anywhere in the project (check whether they really exist):",
            ),
        ]
        kopf += [f"- {i}" for i in importe]
    if len(alles) > MAX_ZEICHEN:
        kopf += [
            "",
            t(
                f"Gekürzt auf {MAX_ZEICHEN} Zeichen. Den Rest bei Bedarf mit Read aus den Dateien oben lesen.",
                f"Truncated to {MAX_ZEICHEN} characters. If needed, read the rest from the files above with Read.",
            ),
        ]
        alles = alles[:MAX_ZEICHEN]
    ziel = os.path.join(projekt, ".polier", "aenderung.diff")
    with open(ziel, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(kopf) + "\n\n" + alles)
    return ".polier/aenderung.diff"
