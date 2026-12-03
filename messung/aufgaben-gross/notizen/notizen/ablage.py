"""Liest Notizen aus einer JSON-Datei: eine Liste von {"titel", "text", "tags"}."""

import json


def lade(pfad: str) -> list[dict]:
    with open(pfad, encoding="utf-8") as f:
        return json.load(f)
