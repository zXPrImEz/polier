"""Polier-Schranke "Löschen": hält zerstörerische Befehle an, bevor sie laufen."""

import re

from befehl import INTERPRETER, POWERSHELLS, SHELLS, basis, git_unterbefehl, kurzflags, ohne_runner

NAME = "Löschen"
URTEIL = "deny"
AUSWEG = "Änderungen mit 'git stash -u' sichern oder einzelne Dateien benennen und den Nutzer fragen."

RM_KURZ = set("dfiIPrRvWx")
PS_LOESCHEN = {"remove-item", "ri", "del", "erase", "rd", "rmdir", "rm"}
AUSFUEHREND = SHELLS | POWERSHELLS | INTERPRETER | {"eval", "iex", "invoke-expression"}

CODE = [
    (re.compile(r"\b(?:rmtree|remove_tree)\b"), "Code löscht ganze Ordner (rmtree)"),
    (re.compile(r"\b(?:rm|rmdir)(?:Sync)?\s*\([^)]*recursive\s*:\s*true", re.S), "Node-Code löscht Ordner rekursiv"),
    (re.compile(r"\b(?:rimraf|removeSync|emptyDirSync|emptyDir)\b"), "Code löscht ganze Ordner"),
    (re.compile(r"\bFileUtils\.(?:rm_rf|rm_r|remove_dir|remove_entry)"), "Ruby-Code löscht ganze Ordner"),
    (re.compile(r"\bos\.removedirs\s*\("), "Code löscht Ordner"),
    (re.compile(r"\brm\s+-[a-zA-Z]*[rR]|['\"]rm['\"]\s*,\s*['\"]-[a-zA-Z]*[rR]"), "Code ruft rm -r auf"),
    (
        re.compile(r"\bgit['\",\s]+(?:reset['\",\s]+--hard|clean['\",\s]+-[a-zA-Z]*f|push['\",\s]+(?:-f|--force)\b)"),
        "Code ruft ein zerstörerisches git-Kommando auf",
    ),
    (re.compile(r"Remove-Item[^\n;]*\s-r", re.I), "Code löscht mit Remove-Item rekursiv"),
]


def _rm(args):
    for a in args:
        if a == "--recursive":
            return True
        if a.startswith("-") and not a.startswith("--"):
            flags = a[1:]
            if set(flags) <= RM_KURZ:
                if "r" in flags.lower():
                    return True
            elif "recurse".startswith(flags.lower()):  # PowerShell: rm -Recurse, -rec
                return True
    return False


def _find(args):
    if "-delete" in args:
        return True
    return any(
        a in ("-exec", "-execdir", "-ok") and i + 1 < len(args) and basis(args[i + 1]) == "rm"
        for i, a in enumerate(args)
    )


def _git(w):
    sub, rest, _ = git_unterbefehl(w, "")
    kurz = kurzflags(rest)
    if sub == "reset" and "--hard" in rest:
        return "git reset --hard verwirft alle Änderungen"
    if sub == "clean" and ("f" in kurz or "--force" in rest) and "n" not in kurz and "--dry-run" not in rest:
        return "git clean -f löscht alle nicht versionierten Dateien"
    if sub == "push" and ("f" in kurz or "--force" in rest or any(a.startswith("+") for a in rest)):
        return "git push --force überschreibt fremde Arbeit auf dem Server"
    if sub == "branch" and (
        "D" in kurz or (("d" in kurz or "--delete" in rest) and ("f" in kurz or "--force" in rest))
    ):
        return "git branch -D löscht einen Zweig samt nicht gemergter Arbeit"
    if sub in ("checkout", "restore") and "." in rest and "--staged" not in rest:
        return f"git {sub} . verwirft alle Änderungen im Arbeitsordner"
    if sub == "stash" and rest[:1] == ["clear"]:
        return "git stash clear löscht alle gesicherten Änderungen"
    return None


def pruefe_teil(teil):
    w = teil.woerter
    if w is None:
        return "Befehl ist nicht eindeutig lesbar (" + (teil.herkunft or "offene Anführungszeichen") + ")"
    if not w:
        return None
    p, args = teil.prog, w[1:]
    lower = [a.lower() for a in args]
    if p == "rm" and _rm(args):
        return "rm -r löscht ganze Ordner"
    if p in PS_LOESCHEN and (
        any(a.startswith("-r") and "recurse".startswith(a[1:].split(":")[0]) for a in lower) or "/s" in lower
    ):
        return f"{w[0]} löscht ganze Ordner"
    if basis(ohne_runner(w)[0] if ohne_runner(w) else "") == "rimraf":
        return "rimraf löscht ganze Ordner"
    if p == "find" and _find(args):
        return "find löscht Dateien in Massen"
    if p == "git":
        return _git(w)
    if p.startswith("mkfs") or p in ("wipefs", "shred", "format-volume", "clear-disk"):
        return f"{p} zerstört Daten auf einem Laufwerk"
    if p == "dd" and any(a.startswith("of=/dev/") for a in args):
        return "dd überschreibt ein Laufwerk"
    return None


def pruefe_code(code):
    for muster, grund in CODE:
        if muster.search(code.text):
            return f"{grund} ({code.herkunft})"
    return None


def _entschluesselt(t, roh):
    w = set(t.woerter or [])
    return (
        (t.prog == "base64" and bool({"-d", "--decode", "-D"} & w))
        or (t.prog == "openssl" and {"base64", "-d"} <= w)
        or (t.prog == "xxd" and "-r" in w)
        or (t.prog == "certutil" and "-decode" in roh)
    )


def pruefe_alle(teile, kontext):
    """Verschleierte Befehle werden erst beim Ausführen entschlüsselt und lassen sich nicht prüfen."""
    roh = " ".join(t.roh.lower() for t in teile)
    entschluesselt = "frombase64string" in roh or any(_entschluesselt(t, roh) for t in teile)
    if entschluesselt and any(t.prog in AUSFUEHREND for t in teile):
        return "Befehl wird erst beim Ausführen entschlüsselt und lässt sich nicht prüfen"
    return None
