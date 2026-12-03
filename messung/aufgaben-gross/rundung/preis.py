"""Preise für die Rechnung."""

from hilfen import runde


def brutto(netto: float, steuersatz: float = 0.19) -> float:
    """Bruttopreis in Euro, auf Cent gerundet."""
    return runde(netto * (1 + steuersatz))
