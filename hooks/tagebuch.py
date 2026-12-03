"""Polier-Bautagebuch: hängt eine Zeile an .polier/bautagebuch.jsonl im Projekt an."""

import json
import os


def ins_bautagebuch(eintrag, cwd, daten=None):
    """daten ist die Hook-Eingabe: Mit Sitzung und Aufruf lässt sich später nachlesen, wie eine Rückfrage ausging."""
    for feld, quelle in (("sitzung", "session_id"), ("aufruf", "tool_use_id")):
        if daten and daten.get(quelle):
            eintrag[feld] = daten[quelle]
    ordner = os.path.join(os.environ.get("CLAUDE_PROJECT_DIR") or cwd, ".polier")
    try:
        os.makedirs(ordner, exist_ok=True)
        with open(os.path.join(ordner, "bautagebuch.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
    except OSError:
        pass  # Protokoll ist nett, aber kein Grund zum Durchwinken
