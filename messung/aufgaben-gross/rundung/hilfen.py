"""Gemeinsame Helfer für preis.py und statistik.py."""


def runde(wert: float, stellen: int = 2) -> float:
    return round(wert, stellen)
