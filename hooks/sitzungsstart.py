#!/usr/bin/env python3
"""Polier-Sitzungsstart: sagt Claude, dass es einen Bauplan gibt und wo das Projekt laut Notizen steht.

SessionStart-Hook. Der Hinweis auf den Bauplan kostet rund 50 Tokens und kommt nur mit .polier/grundriss.md.
Der Stand aus stand.py kostet höchstens rund 400 Tokens und kommt nur, wenn Notizen mit einem Stand da sind
(POLIER_STAND=aus schaltet ihn ab). Dafür muss Claude Bauplan und Notizen nicht selbst suchen und lesen, auch
nicht nach einer Komprimierung des Gesprächs.
Nur Python-Standardbibliothek.
"""

import json
import os
import sys


def hinweis(projekt):
    teile = [bauplan(projekt)]
    if os.environ.get("POLIER_STAND", "an").lower() != "aus":
        from stand import stand

        teile.append(stand(projekt))
    return "\n".join(t for t in teile if t) or None


def bauplan(projekt):
    ordner = os.path.join(projekt, ".polier")
    if not os.path.isfile(os.path.join(ordner, "grundriss.md")):
        return None
    from abnahme_stop import Unlesbar, lies_kriterien  # erst hier: ohne Bauplan ist der Hook sofort fertig

    text = "Hinweis von Polier: Für dieses Projekt gibt es einen Bauplan in .polier/grundriss.md."
    try:
        with open(os.path.join(ordner, "abnahme.yaml"), encoding="utf-8") as f:
            namen = [k["name"] for k in lies_kriterien(f.read())]
    except (OSError, Unlesbar):
        namen = []
    if namen:
        text += (
            f" Beim Beenden prüft die Abnahme {len(namen)} Kriterien aus .polier/abnahme.yaml: {', '.join(namen[:8])}."
        )
    if os.path.isfile(os.path.join(ordner, "umfang.txt")):
        text += " Der Umfang steht in .polier/umfang.txt: Was darüber hinausgeht, wird genannt statt gebaut."
    return text


def main():
    try:
        daten = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        projekt = os.environ.get("CLAUDE_PROJECT_DIR") or daten.get("cwd") or os.getcwd()
    except (ValueError, AttributeError):
        sys.exit(0)  # ein Hinweis ist kein Grund, die Sitzung aufzuhalten
    text = hinweis(projekt)
    if text:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}))
    sys.exit(0)


if __name__ == "__main__":
    main()
