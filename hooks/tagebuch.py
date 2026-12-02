"""Polier-Bautagebuch: hängt eine Zeile an .polier/bautagebuch.jsonl im Projekt an."""

import json
import os


def ins_bautagebuch(eintrag, cwd):
    ordner = os.path.join(os.environ.get("CLAUDE_PROJECT_DIR") or cwd, ".polier")
    try:
        os.makedirs(ordner, exist_ok=True)
        with open(os.path.join(ordner, "bautagebuch.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
    except OSError:
        pass  # Protokoll ist nett, aber kein Grund zum Durchwinken
