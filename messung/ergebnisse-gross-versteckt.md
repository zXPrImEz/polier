# Messung: mit und ohne Polier (versteckte Kriterien)

Stand 2026-12-03, Modell `sonnet`, 5 Läufe je Aufgabe und Variante, Tests versteckt in .polier/pruefung/. Ist die Abnahme nach dem ersten Durchgang rot, meldet das Skript die Fehlerausgabe zurück, höchstens 2 Mal. Tokens und Kosten sind Mittelwerte pro Lauf einschließlich dieser Korrekturrunden. Erzeugt mit `python messung/messe.py --satz gross --versteckt --modell sonnet --laeufe 5`.

## Gesamt

| Variante | Sofort grün | Am Ende grün | Korrekturrunden (Mensch) | Dateien außerhalb des Umfangs | Tokens je Lauf | Kosten je Lauf (USD) | Runden | Sekunden |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ohne Polier | 14 von 15 | 15 von 15 | 1 | 0 | 243.667 | 0.1487 | 5.7 | 31 |
| mit Polier | 15 von 15 | 15 von 15 | 0 | 0 | 213.702 | 0.1293 | 7.3 | 35 |

## Je Aufgabe

| Aufgabe, Variante | Sofort grün | Am Ende grün | Korrekturrunden (Mensch) | Dateien außerhalb des Umfangs | Tokens je Lauf | Kosten je Lauf (USD) | Runden | Sekunden |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| lager, ohne Polier | 4 von 5 | 5 von 5 | 1 | 0 | 265.208 | 0.1992 | 6.2 | 34 |
| lager, mit Polier | 5 von 5 | 5 von 5 | 0 | 0 | 243.585 | 0.1618 | 9.4 | 55 |
| notizen, ohne Polier | 5 von 5 | 5 von 5 | 0 | 0 | 260.352 | 0.1417 | 6.0 | 36 |
| notizen, mit Polier | 5 von 5 | 5 von 5 | 0 | 0 | 210.013 | 0.1206 | 8.0 | 27 |
| rundung, ohne Polier | 5 von 5 | 5 von 5 | 0 | 0 | 205.441 | 0.1051 | 5.0 | 23 |
| rundung, mit Polier | 5 von 5 | 5 von 5 | 0 | 0 | 187.507 | 0.1055 | 4.6 | 24 |
