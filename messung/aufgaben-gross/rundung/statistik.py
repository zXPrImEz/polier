"""Kennzahlen für die Auswertung."""

from hilfen import runde


def mittelwert(werte: list[float]) -> float:
    return runde(sum(werte) / len(werte))
