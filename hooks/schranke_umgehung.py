"""Polier-Schranke "Umgehung": fragt nach, bevor die Prüfungen eines Commits oder Pushs übersprungen werden.

Schlägt ein Hook des Projekts fehl (Tests, Lint, Formatierung), ist der schnellste Weg zu einem grünen Commit,
ihn zu überspringen. Der Fehler ist dann committet und fällt erst später auf. Die Schranke fragt deshalb bei
--no-verify, bei Schaltern wie HUSKY=0 oder SKIP=… vor einem Git-Befehl und bei einem core.hooksPath, der ins
Leere zeigt (git config) oder für einen Aufruf auf einen Ordner gebogen wird, den es nicht gibt (git -c).

In der eigenen Historie (76.844 Befehle aus 53 Tagen) hätte sie nie gefragt: Dort kam keine Umgehung vor.
"""

import os
import re
import shlex

from befehl import PRAEFIXE, basis, git_unterbefehl
from sprache import t as _t

NAME = "Umgehung"
NAME_EN = "Bypass"
URTEIL = "ask"
AUSWEG = _t(
    "Die Meldung der Prüfung lesen und die Ursache beheben. Überspringen nur, wenn der Nutzer es ausdrücklich "
    "freigibt.",
    "Read what the check reports and fix the cause. Skip it only if the user explicitly approves.",
)

MIT_HOOKS = {"commit", "push", "merge", "pull", "rebase", "am"}  # Unterbefehle, die Hooks auslösen
# Umgebungsvariablen, die Hook-Werkzeuge abschalten (husky, lefthook) oder einzelne Prüfungen auslassen (pre-commit)
SCHALTER = {"HUSKY": ("0",), "HUSKY_SKIP_HOOKS": ("1", "true"), "LEFTHOOK": ("0", "false"), "SKIP": None}
KEIN_ORDNER = {"", "/dev/null", "nul", "/dev/zero"}
# Optionen, deren Wert im nächsten Wort steht: Ein Wert wie -m "--no-verify" ist eine Nachricht, keine Option
MIT_WERT = {"--message", "--file", "--author", "--date", "--template", "--reuse-message", "--reedit-message"}
MIT_WERT |= {"--fixup", "--squash", "--cleanup", "--trailer", "--strategy", "--strategy-option", "--onto", "--exec"}
MIT_WERT |= {"--repo", "--push-option", "--receive-pack"}
KURZ_MIT_WERT = {"commit": "mFCct"}  # je Unterbefehl; alle anderen: msXxo
ZUWEISUNG = re.compile(r"^([A-Za-z_]\w*)=(.*)$", re.S)
PS_UMGEBUNG = re.compile(r"^\$env:(\w+)(?:=(.*))?$", re.I | re.S)
DAUERHAFT = {"export", "set", "declare", "typeset"}


def _optionen(sub, args):
    """Die Optionen eines Git-Aufrufs, gebündelte kurze einzeln, ohne die Werte anderer Optionen."""
    kurz_mit_wert, wert = KURZ_MIT_WERT.get(sub, "msXxo"), False
    for a in args:
        if wert:
            wert = False
        elif a == "--":
            return
        elif a in MIT_WERT:
            wert = True
        elif a.startswith("--"):
            yield a.split("=", 1)[0]
        elif a.startswith("-"):
            for i, c in enumerate(a[1:], 2):
                if c in kurz_mit_wert:  # ab hier folgt der Wert, im selben oder im nächsten Wort
                    wert = i == len(a)
                    break
                yield "-" + c


def _hookspfad(w):
    """Der Wert aus git -c core.hooksPath=X …, sonst None."""
    for i, a in enumerate(w[1:-1], 1):
        if a == "-c" and w[i + 1].lower().startswith("core.hookspath="):
            return w[i + 1].split("=", 1)[1]
    return None


def _vorangestellt(roh):
    """Zuweisungen direkt vor dem Befehl (HUSKY=0 git commit, env HUSKY=0 git commit), nicht die aus seinem Text."""
    try:
        w = shlex.split(roh, posix=True)
    except ValueError:
        return {}
    gefunden = {}
    for wort in w:
        m = ZUWEISUNG.match(wort)
        if m:
            gefunden[m.group(1)] = m.group(2)
        elif basis(wort) not in PRAEFIXE and not wort.startswith("-"):
            break
    return gefunden


def _dauerhaft(w):
    """Zuweisungen, die für die folgenden Befehle gelten: export X=1, $env:X=1, $env:X = "1"."""
    if basis(w[0]) in DAUERHAFT:
        return {m.group(1): m.group(2) for m in map(ZUWEISUNG.match, w[1:]) if m}
    m = PS_UMGEBUNG.match(w[0])
    if m and m.group(2) is not None:
        return {m.group(1).upper(): m.group(2)}
    if m and len(w) > 2 and w[1] == "=":
        return {m.group(1).upper(): w[2]}
    return {}


def _pruefe_git(teil, w, umgebung):
    sub, args, cwd = git_unterbefehl(w, teil.cwd)
    leer = _t(
        "core.hooksPath zeigt danach ins Leere, die Hooks des Projekts laufen nicht mehr",
        "core.hooksPath then points nowhere and the project's hooks no longer run",
    )
    if sub == "config":
        frei = [a for a in args if not a.startswith("-")]
        setzt = len(frei) == 2 and frei[0].lower() == "core.hookspath" and not {"--get", "--unset"} & set(args)
        return leer if setzt and frei[1].lower() in KEIN_ORDNER else None
    if sub not in MIT_HOOKS:
        return None
    pfad, optionen = _hookspfad(w), set(_optionen(sub, args))
    # einmalig umgebogen: nur in Ordnung, wenn dort wirklich ein Hook-Ordner liegt
    if pfad is not None and (pfad.lower() in KEIN_ORDNER or not os.path.isdir(os.path.join(cwd, pfad))):
        womit = "-c core.hooksPath"
    elif "--no-verify" in optionen or (sub in ("commit", "am") and "-n" in optionen):
        womit = "--no-verify"
    else:
        aus = [n for n, werte in SCHALTER.items() if n in umgebung and (werte is None or umgebung[n].lower() in werte)]
        if not aus:
            return None
        womit = f"{aus[0]}={umgebung[aus[0]]}"
    return _t(
        f"git {sub} überspringt mit {womit} die Prüfungen des Projekts. Schlagen sie fehl, steckt dahinter meist "
        "ein echter Fehler",
        f"git {sub} skips the project's checks with {womit}. When they fail, there is usually a real defect behind it",
    )


def pruefe_alle(teile, kontext):
    gesetzt = {}
    for teil in teile:
        w = teil.woerter or []
        if not w:
            continue
        gesetzt.update(_dauerhaft(w))
        if basis(w[0]) == "git":
            grund = _pruefe_git(teil, w, {**gesetzt, **_vorangestellt(teil.roh)})
            if grund:
                return grund
    return None
