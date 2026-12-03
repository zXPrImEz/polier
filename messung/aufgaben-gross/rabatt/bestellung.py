"""Bestellungen im Shop."""


def preis_nach_rabatt(preis: float, rabatt_prozent: float) -> float:
    """Preis in Euro nach Abzug des Rabatts, auf Cent gerundet."""
    return round(preis * (1 - rabatt_prozent / 100), 2)


def summe(positionen) -> float:
    """Summe aus einer Liste von (preis, rabatt_prozent)."""
    return round(sum(preis_nach_rabatt(preis, rabatt) for preis, rabatt in positionen), 2)
