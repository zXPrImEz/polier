#!/usr/bin/env python3
"""Polier-Sitzungsstart: sagt Claude, dass es einen Bauplan gibt, wo das Projekt steht und was es schon gibt.

SessionStart- und SubagentStart-Hook. Der Hinweis auf den Bauplan kostet rund 50 Tokens und kommt nur mit
.polier/grundriss.md. Der Stand aus stand.py kostet höchstens rund 400 Tokens und kommt nur, wenn Notizen mit einem
Stand da sind (POLIER_STAND=aus schaltet ihn ab). Der Lageplan aus lageplan.py kostet ebenfalls höchstens rund
400 Tokens und kommt nur in Projekten, deren Quelldateien in seine Grenze passen (POLIER_LAGEPLAN=aus schaltet ihn
ab). Dafür muss Claude Bauplan, Notizen und Aufbau nicht selbst suchen und lesen, auch nicht nach einer
Komprimierung des Gesprächs.

Subagenten beginnen ohne all das und erkunden das Projekt jedes Mal neu. Sie bekommen deshalb Umfang, Stand und
Lageplan beim Start mit (POLIER_SUBAGENTEN=aus schaltet das ab). Der Gutachter bleibt ausgenommen: Er soll die
Änderung kalt prüfen.
Nur Python-Standardbibliothek.
"""

import json
import os
import sys

from sprache import t


def an(name):
    return os.environ.get(name, "an").lower() != "aus"


def kontext(projekt):
    """Stand und Lageplan, je nach Einstellung."""
    teile = []
    if an("POLIER_STAND"):
        from stand import stand

        teile.append(stand(projekt))
    if an("POLIER_LAGEPLAN"):
        from lageplan import lageplan

        teile.append(lageplan(projekt))
    return teile


def modellwahl():
    """Sagt der Sitzung, dass ihre Subagenten nicht mehr ihr Modell erben: Sonst wählt sie das teure nie bewusst."""
    from agentenbudget import STUFEN

    wunsch = os.environ.get("POLIER_SUBAGENTEN_MODELL", "").lower()
    if wunsch not in STUFEN:
        return None
    return t(
        f"Hinweis von Polier: Subagenten ohne Modellangabe starten auf {wunsch} (POLIER_SUBAGENTEN_MODELL). Braucht "
        "ein Auftrag das Modell dieser Sitzung, etwa knifflige Code- oder Architekturarbeit, setz model im Aufruf.",
        f"Note from Polier: subagents without a model setting start on {wunsch} (POLIER_SUBAGENTEN_MODELL). If a "
        "brief needs this session's model, for example tricky code or architecture work, set model in the call.",
    )


def hinweis(projekt):
    return "\n".join(x for x in [bauplan(projekt), modellwahl(), *kontext(projekt)] if x) or None


def bauplan(projekt):
    ordner = os.path.join(projekt, ".polier")
    if not os.path.isfile(os.path.join(ordner, "grundriss.md")):
        return None
    from abnahme_stop import Unlesbar, lies_kriterien  # erst hier: ohne Bauplan ist der Hook sofort fertig

    text = t(
        "Hinweis von Polier: Für dieses Projekt gibt es einen Bauplan in .polier/grundriss.md.",
        "Note from Polier: this project has a plan in .polier/grundriss.md.",
    )
    try:
        with open(os.path.join(ordner, "abnahme.yaml"), encoding="utf-8") as f:
            namen = [k["name"] for k in lies_kriterien(f.read())]
    except (OSError, Unlesbar):
        namen = []
    if namen:
        text += t(
            f" Beim Beenden prüft die Abnahme {len(namen)} Kriterien aus .polier/abnahme.yaml: {', '.join(namen[:8])}.",
            f" On finishing, the acceptance check runs {len(namen)} criteria from .polier/abnahme.yaml: "
            f"{', '.join(namen[:8])}.",
        )
    if os.path.isfile(os.path.join(ordner, "umfang.txt")):
        text += t(
            " Der Umfang steht in .polier/umfang.txt: Was darüber hinausgeht, wird genannt statt gebaut.",
            " The scope is in .polier/umfang.txt: anything beyond it is reported instead of built.",
        )
    return text


def fuer_subagent(projekt, art=""):
    """Was ein Subagent beim Start bekommt. Er sieht weder den Sitzungsstart noch CLAUDE.md-Hinweise der Sitzung."""
    if not an("POLIER_SUBAGENTEN") or str(art).rsplit(":", 1)[-1] == "gutachter":
        return None
    from schreibschutz import umfangsmuster

    muster = umfangsmuster(projekt)
    umfang = (
        t(
            f"Der Bauplan sieht Änderungen nur an diesen Dateien vor (.polier/umfang.txt): {', '.join(muster[:12])}. "
            "Was darüber hinausgeht, nennst du im Ergebnis, statt es zu ändern.",
            f"The plan provides for changes only to these files (.polier/umfang.txt): {', '.join(muster[:12])}. "
            "Anything beyond that you report in your result instead of changing it.",
        )
        if muster
        else None
    )
    teile = [x for x in [umfang, *kontext(projekt)] if x]
    if not teile:
        return None
    # Der Stand nennt offene Punkte des Projekts: Ohne diesen Satz könnte ein Subagent sie für seinen Auftrag halten
    kopf = t(
        "Hinweis von Polier, nur zur Einordnung des Projekts. Dein Auftrag bleibt der aus der Anweisung.",
        "Note from Polier, only to orient you in the project. Your brief remains the one from the instruction.",
    )
    return "\n".join([kopf, *teile])


def main():
    try:
        daten = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        projekt = os.environ.get("CLAUDE_PROJECT_DIR") or daten.get("cwd") or os.getcwd()
        ereignis = "SubagentStart" if daten.get("hook_event_name") == "SubagentStart" else "SessionStart"
    except (ValueError, AttributeError):
        sys.exit(0)  # ein Hinweis ist kein Grund, die Sitzung aufzuhalten
    text = fuer_subagent(projekt, daten.get("agent_type")) if ereignis == "SubagentStart" else hinweis(projekt)
    if text:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": ereignis, "additionalContext": text}}))
    sys.exit(0)


if __name__ == "__main__":
    main()
