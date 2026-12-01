"""Zerlegt Shell- und PowerShell-Befehle in Teile, die die Schranken prüfen können.

Liefert jeden einfachen Befehl einzeln, auch aus $(...), bash -c, pwsh -Command, eval,
Skriptdateien und Heredocs, dazu eingebetteten Code (python -c, node -e, Code-Dateien).
Nur Python-Standardbibliothek.
"""

from __future__ import annotations

import base64
import binascii
import os
import re
import shlex
from dataclasses import dataclass

MAX_TIEFE = 4
MAX_DATEI = 512 * 1024

SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "fish"}
POWERSHELLS = {"pwsh", "powershell"}
INTERPRETER = {"python", "python3", "py", "node", "deno", "bun", "perl", "ruby", "php"}
CODE_FLAGS = {"-c", "-e", "-E", "-r", "--eval"}
CODE_ENDUNGEN = (".py", ".js", ".mjs", ".cjs", ".ts", ".pl", ".rb", ".php")
SKRIPT_ENDUNGEN = (".sh", ".bash", ".zsh", ".ps1")
VERZEICHNISWECHSEL = {"cd", "pushd", "chdir", "set-location", "sl"}

# Vorsilben, die nur einen anderen Befehl starten, mit den Optionen, die einen Wert schlucken
PRAEFIXE = {
    "sudo": {"-u", "-g", "-U", "-C", "-h", "-p", "-r", "-t"},
    "doas": {"-u", "-C"},
    "env": {"-u", "-C", "--unset", "--chdir"},
    "nice": {"-n"},
    "ionice": {"-c", "-n", "-p"},
    "timeout": {"-s", "-k", "--signal", "--kill-after"},
    "xargs": {"-I", "-L", "-n", "-P", "-d", "-E", "-a", "-s"},
    "stdbuf": {"-i", "-o", "-e"},
    "nohup": set(),
    "time": set(),
    "command": set(),
    "exec": set(),
    "builtin": set(),
    "caffeinate": set(),
}

HEREDOC = re.compile(r"<<(-?)\s*(['\"]?)([A-Za-z_][\w.-]*)\2")


@dataclass
class Teil:
    """Ein einfacher Befehl. woerter ist None, wenn er sich nicht eindeutig lesen lässt."""

    roh: str
    woerter: list[str] | None
    prog: str
    cwd: str
    heredoc: str = ""
    herkunft: str = ""


@dataclass
class Code:
    """Eingebetteter Programmcode, z. B. aus python -c oder einer .py-Datei."""

    text: str
    herkunft: str


def umleitung(wort):
    """<<EOF, >datei, 2>&1 und Co. sind keine Argumente."""
    return bool(re.match(r"^\d*[<>]", wort))


def basis(wort):
    """Programmname ohne Pfad und .exe, klein geschrieben."""
    name = wort.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return name[:-4] if name.endswith(".exe") else name


def woerter(roh):
    """Zerlegt einen einfachen Befehl in Wörter und entfernt Vorsilben wie sudo oder env."""
    try:
        w = shlex.split(roh, posix=True)
    except ValueError:
        return None
    i = 0
    while i < len(w):
        name = basis(w[i])
        if re.match(r"^[A-Za-z_]\w*=", w[i]):
            i += 1
        elif name in PRAEFIXE:
            i += 1
            while i < len(w) and (w[i].startswith("-") or (name == "env" and "=" in w[i])):
                i += 2 if w[i] in PRAEFIXE[name] else 1
            if name == "timeout" and i < len(w) and re.match(r"^\d+(\.\d+)?[smhd]?$", w[i]):
                i += 1
        else:
            break
    return w[i:]


def ohne_runner(w):
    """Entfernt Paket-Starter wie npx, pnpm dlx, bundle exec oder uv run."""
    while w:
        p = basis(w[0])
        if p in ("npx", "pnpx", "bunx"):
            w = w[1:]
        elif p in ("npm", "pnpm", "yarn") and len(w) > 1 and w[1] in ("exec", "dlx"):
            w = w[2:]
        elif p in ("bundle", "uv", "poetry", "pipenv") and len(w) > 1 and w[1] in ("exec", "run"):
            w = w[2:]
        elif p in ("python", "python3", "py") and len(w) > 2 and w[1] == "-m":
            w = w[2:]
        else:
            return w
        while w and w[0].startswith("-"):
            w = w[1:]
    return w


def git_unterbefehl(w, cwd):
    """Gibt (Unterbefehl, restliche Wörter, Arbeitsordner) eines git-Aufrufs zurück; beachtet -C."""
    i = 1
    while i < len(w) and w[i].startswith("-"):
        if w[i] == "-C" and i + 1 < len(w):
            cwd = os.path.join(cwd, w[i + 1])
            i += 2
        elif w[i] in ("-c", "--git-dir", "--work-tree", "--namespace"):
            i += 2
        else:
            i += 1
    return (w[i] if i < len(w) else ""), w[i + 1 :], cwd


def kurzflags(args):
    """Buchstaben aller kurzen Optionen, z. B. -rf -v -> 'rfv'."""
    return "".join(a[1:] for a in args if a.startswith("-") and not a.startswith("--"))


def _klammer_ende(text, i):
    """i steht hinter '$('. Gibt den Index hinter der passenden ')' zurück."""
    tiefe, quote = 1, None
    while i < len(text):
        c = text[i]
        if quote:
            if c == "\\" and quote == '"':
                i += 1
            elif c == quote:
                quote = None
        elif c in "'\"":
            quote = c
        elif c == "(":
            tiefe += 1
        elif c == ")":
            tiefe -= 1
            if tiefe == 0:
                return i + 1
        i += 1
    return len(text)


def _lies_heredoc(text, i, marke):
    zeilen = []
    while i < len(text):
        ende = text.find("\n", i)
        ende = len(text) if ende < 0 else ende
        zeile = text[i:ende]
        i = ende + 1
        if zeile.strip() == marke:
            break
        zeilen.append(zeile)
    return "\n".join(zeilen), i


def zerlege_zeile(text):
    """Teilt an ; & && || | und Zeilenumbrüchen, aber nicht in Anführungszeichen oder Heredocs.

    Gibt (teile, innen) zurück: teile = [[roh, heredoc], ...], innen = Inhalte von $(...) und `...`.
    """
    teile, innen, cur, marken = [], [], [], []
    quote, i, n = None, 0, len(text)

    def schliesse():
        roh = "".join(cur).strip()
        if roh:
            teile.append([roh, ""])
        cur.clear()

    while i < n:
        c = text[i]
        if quote == "'":
            cur.append(c)
            quote = None if c == "'" else quote
            i += 1
        elif c == "\\" and i + 1 < n:
            cur.append(text[i : i + 2])
            i += 2
        elif text.startswith("$(", i):
            ende = _klammer_ende(text, i + 2)
            innen.append(text[i + 2 : ende - 1])
            cur.append(text[i:ende])
            i = ende
        elif c == "`":
            ende = text.find("`", i + 1)
            ende = n if ende < 0 else ende
            innen.append(text[i + 1 : ende])
            cur.append(text[i : ende + 1])
            i = ende + 1
        elif quote == '"':
            cur.append(c)
            quote = None if c == '"' else quote
            i += 1
        elif c in "'\"":
            quote = c
            cur.append(c)
            i += 1
        elif c == "<" and not text.startswith("<<<", i) and (m := HEREDOC.match(text, i)):
            marken.append((m.group(3), len(teile)))
            cur.append(m.group(0))
            i = m.end()
        elif c == "\n":
            schliesse()
            i += 1
            for marke, index in marken:
                body, i = _lies_heredoc(text, i, marke)
                if index < len(teile):
                    teile[index][1] += body
            marken = []
        elif c == "#" and (not cur or cur[-1][-1:].isspace()):
            ende = text.find("\n", i)
            i = n if ende < 0 else ende
        elif c == "&" and ((cur and cur[-1] in ("<", ">")) or text.startswith("&>", i)):
            cur.append(c)  # Umleitung wie 2>&1 oder &>
            i += 1
        elif c in ";|&":
            schliesse()
            i += 1
            while i < n and text[i] in ";|&":
                i += 1
        else:
            cur.append(c)
            i += 1
    schliesse()
    return teile, innen


def zerlege(befehl, kontext, tiefe=0, herkunft=""):
    """Liefert alle Teile (Teil) und eingebetteten Code (Code) eines Befehls, rekursiv."""
    if tiefe > MAX_TIEFE:
        yield Teil(befehl, None, "", kontext["cwd"], herkunft="zu tief verschachtelt")
        return
    teile, innen = zerlege_zeile(befehl)
    for roh, heredoc in teile:
        w = woerter(roh)
        teil = Teil(roh, w, basis(w[0]) if w else "", kontext["cwd"], heredoc, herkunft)
        yield teil
        if w:
            _merke_geschriebenes(teil, kontext)
            if teil.prog in VERZEICHNISWECHSEL and len(w) > 1:
                kontext["cwd"] = os.path.join(kontext["cwd"], os.path.expanduser(w[-1]))
            yield from _innere(teil, kontext, tiefe)
    for stueck in innen:
        yield from zerlege(stueck, kontext, tiefe + 1, herkunft)


def _pfad(kontext, name):
    return os.path.normpath(os.path.join(kontext["cwd"], os.path.expanduser(name)))


def _merke_geschriebenes(teil, kontext):
    """Merkt Dateien, die in derselben Zeile per Heredoc oder echo entstehen (cat > x.sh <<EOF)."""
    w = teil.woerter
    ziel = None
    for i, t in enumerate(w):
        if t in (">", ">>") and i + 1 < len(w):
            ziel = w[i + 1]
        elif re.match(r"^>>?[^>&]", t):
            ziel = t.lstrip(">")
    if teil.prog == "tee" and len(w) > 1:
        ziel = next((t for t in w[1:] if not t.startswith("-")), ziel)
    if not ziel:
        return
    inhalt = teil.heredoc
    if not inhalt and teil.prog in ("echo", "printf"):
        inhalt = " ".join(t for t in w[1:] if not t.startswith(">") and t != ziel)
    kontext.setdefault("geschrieben", {})[_pfad(kontext, ziel)] = inhalt


def lies(kontext, name):
    """Inhalt einer Datei aus derselben Zeile oder von der Platte; None, wenn nicht lesbar."""
    pfad = _pfad(kontext, name)
    geschrieben = kontext.get("geschrieben", {})
    if pfad in geschrieben:
        return geschrieben[pfad]
    try:
        if os.path.getsize(pfad) > MAX_DATEI:
            return None
        with open(pfad, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def _skript(name, kontext, tiefe):
    inhalt = lies(kontext, name)
    if inhalt is not None:
        yield from zerlege(inhalt, kontext, tiefe + 1, herkunft=name)


def _innere(teil, kontext, tiefe):
    """Befehle und Code, die ein Teil seinerseits startet."""
    w, p = teil.woerter, teil.prog
    args = w[1:]
    if p in SHELLS:
        c = next((i for i, a in enumerate(args) if re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", a)), None)
        datei = next((a for a in args if not a.startswith("-") and not umleitung(a)), None)
        if c is not None and c + 1 < len(args) and args[c + 1].lstrip().startswith(("$(", "`")):
            yield Teil(teil.roh, None, p, kontext["cwd"], herkunft="Befehl entsteht erst beim Ausführen")
        elif c is not None and c + 1 < len(args):
            yield from zerlege(args[c + 1], kontext, tiefe + 1, teil.herkunft)
        elif datei:
            yield from _skript(datei, kontext, tiefe)
        elif teil.heredoc:
            yield from zerlege(teil.heredoc, kontext, tiefe + 1, teil.herkunft)
    elif p in ("source", ".") and args:
        yield from _skript(args[0], kontext, tiefe)
    elif p in POWERSHELLS:
        yield from _powershell(args, kontext, tiefe, teil)
    elif p == "cmd" and args and args[0].lower() in ("/c", "/k"):
        yield from zerlege(" ".join(args[1:]), kontext, tiefe + 1, teil.herkunft)
    elif p in ("eval", "iex", "invoke-expression") and args:
        yield from zerlege(" ".join(args), kontext, tiefe + 1, teil.herkunft)
    elif p in INTERPRETER:
        for i, a in enumerate(args):
            if a in CODE_FLAGS and i + 1 < len(args):
                yield Code(args[i + 1], f"{p} {a}")
                return
            if not a.startswith("-") and not umleitung(a):
                if a.lower().endswith(CODE_ENDUNGEN):
                    inhalt = lies(kontext, a)
                    if inhalt is not None:
                        yield Code(inhalt, a)
                return
        if teil.heredoc:
            yield Code(teil.heredoc, f"{p} <<")
    elif w[0].lower().endswith(SKRIPT_ENDUNGEN) or w[0].startswith(("./", "../", "~/")):
        yield from _skript(w[0], kontext, tiefe)


def _powershell(args, kontext, tiefe, teil):
    lower = [a.lower() for a in args]
    for i, a in enumerate(lower):
        rest = args[i + 1 :]
        if a in ("-command", "-c") and rest:
            yield from zerlege(" ".join(rest), kontext, tiefe + 1, teil.herkunft)
            return
        if a in ("-encodedcommand", "-enc", "-e", "-ec") and rest:
            try:
                klar = base64.b64decode(rest[0]).decode("utf-16-le")
            except (binascii.Error, ValueError):
                yield Teil(teil.roh, None, teil.prog, kontext["cwd"], herkunft="unlesbarer -EncodedCommand")
                return
            yield from zerlege(klar.replace("\\", "/"), kontext, tiefe + 1, teil.herkunft)
            return
        if a in ("-file", "-f") and rest:
            yield from _skript(rest[0], kontext, tiefe)
            return
    # pwsh "Remove-Item ..." ohne -Command: alles nach den Optionen ist der Befehl
    positionen = [
        x
        for i, x in enumerate(args)
        if not x.startswith("-") and (i == 0 or lower[i - 1] not in ("-executionpolicy", "-ep"))
    ]
    if positionen:
        yield from zerlege(" ".join(positionen), kontext, tiefe + 1, teil.herkunft)
