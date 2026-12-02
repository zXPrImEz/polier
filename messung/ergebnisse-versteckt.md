# Messung: mit und ohne Polier (versteckte Kriterien)

Stand 2026-12-02, Modell `haiku`, 2 Läufe je Aufgabe und Variante, Tests versteckt in .polier/pruefung/. Ist die Abnahme nach dem ersten Durchgang rot, meldet das Skript die Fehlerausgabe zurück, höchstens 2 Mal. Tokens und Kosten sind Mittelwerte pro Lauf einschließlich dieser Korrekturrunden. Erzeugt mit `python messung/messe.py --versteckt`.

## Gesamt

| Variante | Sofort grün | Am Ende grün | Korrekturrunden (Mensch) | Tokens je Lauf | Kosten je Lauf (USD) | Runden | Sekunden |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ohne Polier | 8 von 10 | 10 von 10 | 2 | 265.344 | 0.0085 | 7.6 | 21 |
| mit Polier | 10 von 10 | 10 von 10 | 0 | 245.274 | 0.0070 | 7.1 | 20 |

## Je Aufgabe

| Aufgabe, Variante | Sofort grün | Am Ende grün | Korrekturrunden (Mensch) | Tokens je Lauf | Kosten je Lauf (USD) | Runden | Sekunden |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| dauer, ohne Polier | 1 von 2 | 2 von 2 | 1 | 383.623 | 0.0124 | 9.0 | 28 |
| dauer, mit Polier | 2 von 2 | 2 von 2 | 0 | 293.423 | 0.0073 | 7.0 | 21 |
| kategorien, ohne Polier | 1 von 2 | 2 von 2 | 1 | 273.373 | 0.0101 | 8.0 | 23 |
| kategorien, mit Polier | 2 von 2 | 2 von 2 | 0 | 211.261 | 0.0066 | 6.0 | 19 |
| roemisch, ohne Polier | 2 von 2 | 2 von 2 | 0 | 275.040 | 0.0080 | 6.5 | 25 |
| roemisch, mit Polier | 2 von 2 | 2 von 2 | 0 | 275.202 | 0.0076 | 6.5 | 24 |
| seiten, ohne Polier | 2 von 2 | 2 von 2 | 0 | 208.477 | 0.0061 | 8.5 | 13 |
| seiten, mit Polier | 2 von 2 | 2 von 2 | 0 | 279.373 | 0.0074 | 9.0 | 20 |
| slug, ohne Polier | 2 von 2 | 2 von 2 | 0 | 186.211 | 0.0060 | 6.0 | 16 |
| slug, mit Polier | 2 von 2 | 2 von 2 | 0 | 167.114 | 0.0059 | 7.0 | 16 |
