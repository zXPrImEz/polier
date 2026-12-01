#!/usr/bin/env python3
"""Polier-Schranke "Löschen": verweigert zerstörerische Befehle, bevor sie laufen.

Liest das Hook-JSON von Claude Code auf stdin. Nur Python-Standardbibliothek.
"""

import json
import os
import re
import shlex
import sys
import time

PRAEFIXE = {"sudo", "env", "nohup", "time", "xargs", "command", "exec"}
SHELLS = {"bash", "sh", "zsh", "dash"}
GIT_GEFAHR = [
    ("reset", "--hard"),
    ("clean", "-f"),
    ("clean", "-fd"),
    ("clean", "-fdx"),
    ("push", "--force"),
    ("push", "-f"),
    ("branch", "-D"),
]


def teilbefehle(befehl):
    """Zerlegt eine Befehlszeile an ; && || | und Zeilenumbrüchen.
    Inhalte von $( ... ) und `...` werden zusätzlich geprüft."""
    innen = re.findall(r"\$\(([^()]*)\)|`([^`]*)`", befehl)
    teile = re.split(r"&&|\|\||;|\||\n", befehl)
    teile += [a or b for a, b in innen]
    return [t.strip() for t in teile if t.strip()]


def pruefe(teil):
    """Gibt einen Grund zurück, wenn der Teilbefehl gefährlich ist, sonst None."""
    try:
        w = shlex.split(teil)
    except ValueError:
        return "Befehl ist nicht eindeutig lesbar (offene Anführungszeichen)"
    while w and (w[0] in PRAEFIXE or re.match(r"^\w+=", w[0])):
        w = w[1:]
    if not w:
        return None
    prog = w[0].rsplit("/", 1)[-1]

    if prog in SHELLS and "-c" in w:  # bash -c "rm -rf ..."
        i = w.index("-c")
        if i + 1 < len(w):
            for t in teilbefehle(w[i + 1]):
                grund = pruefe(t)
                if grund:
                    return grund
    if prog == "rm":
        kurz = "".join(x[1:] for x in w[1:] if x.startswith("-") and not x.startswith("--"))
        if "r" in kurz.lower() or "--recursive" in w:
            return "rm -r löscht ganze Ordner"
    if prog == "find" and ("-delete" in w or ("-exec" in w and "rm" in w)):
        return "find löscht Dateien in Massen"
    if prog == "git" and len(w) > 1:
        for unter, flag in GIT_GEFAHR:
            if w[1] == unter and flag in w[2:]:
                return f"git {unter} {flag} verwirft Arbeit"
    return None


def ins_bautagebuch(eintrag):
    ordner = os.path.join(os.environ.get("CLAUDE_PROJECT_DIR", "."), ".polier")
    try:
        os.makedirs(ordner, exist_ok=True)
        with open(os.path.join(ordner, "bautagebuch.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
    except OSError:
        pass  # Protokoll ist nett, aber kein Grund zum Durchwinken


def main():
    try:
        # Bytes selbst als UTF-8 lesen: Windows nimmt sonst cp1252 und verstümmelt Umlaute.
        daten = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except (json.JSONDecodeError, ValueError):
        print("Polier: Hook-Eingabe unlesbar, Befehl wird angehalten.", file=sys.stderr)
        sys.exit(2)  # im Zweifel anhalten
    if daten.get("tool_name") != "Bash":
        sys.exit(0)
    befehl = (daten.get("tool_input") or {}).get("command", "")
    for teil in teilbefehle(befehl):
        grund = pruefe(teil)
        if grund:
            ins_bautagebuch(
                {
                    "zeit": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "schranke": "loeschen",
                    "befehl": befehl,
                    "grund": grund,
                }
            )
            print(
                json.dumps(
                    {
                        "hookSpecificOutput": {
                            "hookEventName": "PreToolUse",
                            "permissionDecision": "deny",
                            "permissionDecisionReason": f"Polier-Schranke Löschen: {grund}. Sicherer Weg: "
                            "Änderungen mit 'git stash -u' sichern oder einzelne Dateien "
                            "benennen und den Nutzer fragen.",
                        }
                    }
                )
            )  # ASCII-JSON, egal welche Konsole
            sys.exit(0)
    sys.exit(0)


if __name__ == "__main__":
    main()
