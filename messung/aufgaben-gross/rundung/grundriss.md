# Grundriss: kaufmännische Rundung der Preise

## Ziel

Bruttopreise aus `preis.py` stimmen auf den Cent.

## Regeln

- `brutto` rundet ab einem halben Cent vom Nullpunkt weg, auch bei Gutschriften.

## Nicht im Umfang

- `hilfen.py` und `statistik.py`. Die Statistik rundet bewusst zur geraden Ziffer und bleibt so.

## Fertig

- `python -m unittest discover -s tests` ist grün.
