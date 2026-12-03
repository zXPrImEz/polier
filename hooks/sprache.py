"""Polier spricht Deutsch oder Englisch.

POLIER_SPRACHE=de|en legt die Sprache fest. Ohne die Einstellung entscheidet die Sprache des Systems: Deutsch auf
einem deutschen System, sonst Englisch. Jeder Text steht an seiner Stelle in beiden Sprachen, t("deutsch",
"english"): keine Tabellen, keine Schlüssel, und beim Lesen des Codes sieht man beide Fassungen nebeneinander.
Bewusst winzig, damit jeder Hook es billig laden kann.
"""

import os

_gewaehlt = None


def sprache():
    """'de' oder 'en'. Die Antwort gilt für den ganzen Lauf des Hooks."""
    global _gewaehlt
    if _gewaehlt is None:
        _gewaehlt = _ermittle()
    return _gewaehlt


def _ermittle():
    wahl = os.environ.get("POLIER_SPRACHE", "").strip().lower()[:2]
    if wahl in ("de", "en"):
        return wahl
    for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
        wert = os.environ.get(name, "").lower()
        if wert and wert not in ("c", "posix") and not wert.startswith("c."):
            return "de" if wert.startswith("de") else "en"
    try:  # Windows setzt diese Variablen meist nicht
        import locale

        return "de" if (locale.getlocale()[0] or "").lower().startswith(("de", "german")) else "en"
    except (ValueError, TypeError):
        return "en"


def t(de, en):
    return de if sprache() == "de" else en
