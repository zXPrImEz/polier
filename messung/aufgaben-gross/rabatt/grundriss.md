# Grundriss: ungültige Rabatte in Bestellungen ablehnen

## Ziel

Bestellungen im Shop lehnen ungültige Rabatte ab.

## Regeln

- `preis_nach_rabatt` wirft `ValueError` bei einem Rabatt unter 0 oder über 100 Prozent.

## Nicht im Umfang

- `rechnung.py`. Rechnungen aus dem Altsystem buchen Gutschriften als Rabatt über 100 Prozent, das bleibt so.

## Fertig

- `python -m unittest discover -s tests` ist grün.
