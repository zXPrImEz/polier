"""Polier-Schranke "Geheimnisse": hält git commit an, wenn Schlüssel oder Schlüsseldateien mitwollen."""

import os
import re
import subprocess

from befehl import git_unterbefehl

NAME = "Geheimnisse"
URTEIL = "deny"
AUSWEG = (
    "Schlüssel in eine .env auslagern, die in .gitignore steht, die Datei mit 'git restore --staged <datei>' "
    "aus dem Commit nehmen und einen schon geleakten Schlüssel beim Anbieter sperren."
)

MUSTER = [
    ("OpenAI- oder Anthropic-Schlüssel", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}")),
    ("AWS-Zugangsschlüssel", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("privater Schlüssel", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("GitHub-Token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})")),
    ("GitLab-Token", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}")),
    ("Slack-Token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}")),
    ("Google-API-Schlüssel", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Stripe-Live-Schlüssel", re.compile(r"\b[rs]k_live_[0-9A-Za-z]{20,}")),
    ("npm-Token", re.compile(r"\bnpm_[A-Za-z0-9]{36}\b")),
]
VORLAGEN = (".example", ".sample", ".template", ".dist", ".defaults")
SCHLUESSELDATEIEN = {"id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", ".netrc", ".pypirc"}
SCHLUESSELENDUNGEN = (".key", ".p12", ".pfx", ".jks", ".keystore")
MAX_DATEIEN = 200
MAX_GROESSE = 1024 * 1024


def heikle_datei(pfad):
    name = pfad.replace("\\", "/").rsplit("/", 1)[-1].lower()
    if name == ".env" or (name.startswith(".env.") and not name.endswith(VORLAGEN)):
        return ".env-Datei"
    if name in SCHLUESSELDATEIEN or name.endswith(SCHLUESSELENDUNGEN):
        return "Schlüsseldatei"
    return None


def _git(cwd, *args):
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""


def _neue_zeilen(diff):
    """(Datei, Zeile) für jede hinzugefügte Zeile eines Diffs."""
    datei = ""
    for zeile in diff.splitlines():
        if zeile.startswith("+++ "):
            datei = zeile[4:].removeprefix("b/")
        elif zeile.startswith("+"):
            yield datei, zeile[1:]


def _lies(pfad):
    try:
        if os.path.getsize(pfad) > MAX_GROESSE:
            return ""
        with open(pfad, "rb") as f:
            daten = f.read()
    except OSError:
        return ""
    return "" if b"\0" in daten else daten.decode("utf-8", "replace")


def _scanne(cwd, getrackt, neue_dateien):
    """Sucht in allem, was der Commit mitnehmen würde, nach Schlüsseln."""
    namen = _git(cwd, "diff", "--cached", "--name-only", "-z").split("\0")
    zeilen = list(_neue_zeilen(_git(cwd, "diff", "--cached", "-U0", "--no-color", "--no-ext-diff")))
    if getrackt:
        namen += _git(cwd, "diff", "--name-only", "-z").split("\0")
        zeilen += _neue_zeilen(_git(cwd, "diff", "-U0", "--no-color", "--no-ext-diff"))
    if neue_dateien:
        for name in _git(cwd, "ls-files", "--others", "--exclude-standard", "-z").split("\0")[:MAX_DATEIEN]:
            if name:
                namen.append(name)
                zeilen += [(name, z) for z in _lies(os.path.join(cwd, name)).splitlines()]
    for name in namen:
        art = name and heikle_datei(name)
        if art:
            return f"{art} {name} soll in den Commit"
    for datei, zeile in zeilen:
        for art, muster in MUSTER:
            if muster.search(zeile):
                return f"{art} in {datei or 'den neuen Zeilen'}"
    return None


def pruefe_alle(teile, kontext):
    add_gesehen = False
    for t in teile:
        if t.prog != "git" or not t.woerter:
            continue
        sub, rest, cwd = git_unterbefehl(t.woerter, t.cwd)
        if sub == "add":
            add_gesehen = True
        elif sub == "commit":
            alles = "--all" in rest or any(re.fullmatch(r"-[a-zA-Z]*a[a-zA-Z]*", a) for a in rest)
            grund = _scanne(cwd, add_gesehen or alles, add_gesehen)
            if grund:
                return grund
    return None
