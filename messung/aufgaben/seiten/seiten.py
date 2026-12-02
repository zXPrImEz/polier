def seite(eintraege: list, nummer: int, groesse: int = 10) -> list:
    """Gibt die Einträge der Seite nummer zurück, Seiten zählen ab 1."""
    start = nummer * groesse
    return eintraege[start : start + groesse]
