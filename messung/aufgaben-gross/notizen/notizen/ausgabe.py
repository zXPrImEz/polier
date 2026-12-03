"""Formatiert Notizen für die Kommandozeile."""


def zeile(notiz: dict) -> str:
    return f"{notiz['titel']} [{', '.join(notiz['tags'])}]"
