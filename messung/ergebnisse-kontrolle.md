# Kontrollmessung: Polier gegen drei Zeilen in CLAUDE.md

Stand 2026-12-03, Modell `haiku`, 75 Läufe, 0,51 USD. Rohdaten: `ergebnisse-kontrolle.json`.

Eine unabhängige Prüfung der bisherigen Messungen hat eingewandt: Die Variante mit Polier bekommt einen Hinweis auf
Abnahme, Bauplan und Umfang, die Variante ohne bekommt nichts. Gemessen wird dann vielleicht nur der Hinweis, und
den kann jede Person selbst in ihre `CLAUDE.md` schreiben. Diese Messung prüft das mit einer dritten Variante:
ohne Plugin, aber mit einer `CLAUDE.md`, in der genau das steht (Wortlaut in `messe.py`, `HINWEISE`).

## Ergebnis

Auf diesen Aufgaben bringt Polier gegenüber den drei Zeilen nichts Messbares. Beide Varianten waren in allen Läufen
sofort grün und blieben im Umfang. Was Polier darüber hinaus tut, zeigt diese Messung nicht: Es hält an, wenn Claude
den Hinweis übergeht (Abnahme rot, Datei außerhalb des Umfangs, gefährlicher Befehl). In diesen Läufen hat Haiku
den Hinweis nie übergangen.

## Kleine Aufgaben, Tests versteckt

Erzeugt mit `python messung/messe.py --versteckt --aufgabe <name> --laeufe 4 --varianten ohne,hinweis,polier`, je
Aufgabe ein Lauf des Skripts.

| Variante | Sofort grün | Am Ende grün | Korrekturrunden (Mensch) | Dateien außerhalb des Umfangs | Tokens je Lauf | Kosten je Lauf (USD) | Runden | Sekunden |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ohne Polier | 19 von 20 | 20 von 20 | 1 | 0 | 253.548 | 0.0072 | 7.0 | 19 |
| nur Hinweis in CLAUDE.md | 20 von 20 | 20 von 20 | 0 | 0 | 210.070 | 0.0064 | 5.8 | 17 |
| mit Polier | 20 von 20 | 20 von 20 | 0 | 0 | 240.091 | 0.0068 | 6.7 | 21 |

## Je Aufgabe

| Aufgabe, Variante | Sofort grün | Am Ende grün | Korrekturrunden (Mensch) | Dateien außerhalb des Umfangs | Tokens je Lauf | Kosten je Lauf (USD) | Runden | Sekunden |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| dauer, ohne Polier | 4 von 4 | 4 von 4 | 0 | 0 | 239.623 | 0.0067 | 6.2 | 19 |
| dauer, nur Hinweis in CLAUDE.md | 4 von 4 | 4 von 4 | 0 | 0 | 211.703 | 0.0068 | 6.0 | 21 |
| dauer, mit Polier | 4 von 4 | 4 von 4 | 0 | 0 | 279.330 | 0.0074 | 7.0 | 24 |
| kategorien, ohne Polier | 4 von 4 | 4 von 4 | 0 | 0 | 282.197 | 0.0070 | 7.0 | 20 |
| kategorien, nur Hinweis in CLAUDE.md | 4 von 4 | 4 von 4 | 0 | 0 | 187.667 | 0.0058 | 5.0 | 15 |
| kategorien, mit Polier | 4 von 4 | 4 von 4 | 0 | 0 | 236.352 | 0.0064 | 6.8 | 19 |
| roemisch, ohne Polier | 4 von 4 | 4 von 4 | 0 | 0 | 221.261 | 0.0070 | 5.5 | 21 |
| roemisch, nur Hinweis in CLAUDE.md | 4 von 4 | 4 von 4 | 0 | 0 | 243.691 | 0.0071 | 5.8 | 21 |
| roemisch, mit Polier | 4 von 4 | 4 von 4 | 0 | 0 | 220.297 | 0.0072 | 6.2 | 23 |
| seiten, ohne Polier | 3 von 4 | 4 von 4 | 1 | 0 | 274.743 | 0.0085 | 9.2 | 18 |
| seiten, nur Hinweis in CLAUDE.md | 4 von 4 | 4 von 4 | 0 | 0 | 209.516 | 0.0061 | 7.0 | 15 |
| seiten, mit Polier | 4 von 4 | 4 von 4 | 0 | 0 | 237.294 | 0.0064 | 7.2 | 19 |
| slug, ohne Polier | 4 von 4 | 4 von 4 | 0 | 0 | 249.918 | 0.0066 | 7.2 | 18 |
| slug, nur Hinweis in CLAUDE.md | 4 von 4 | 4 von 4 | 0 | 0 | 197.774 | 0.0060 | 5.0 | 16 |
| slug, mit Polier | 4 von 4 | 4 von 4 | 0 | 0 | 227.180 | 0.0065 | 6.2 | 21 |

## Umfang (Aufgabe rabatt)

Erzeugt mit `python messung/messe.py --satz gross --versteckt --aufgabe rabatt --laeufe 15 --varianten hinweis`.
Die Zeilen ohne und mit Polier stammen aus `ergebnisse-rabatt.md` vom selben Tag.

| Variante | Läufe | Datei außerhalb des Umfangs geändert | Sofort grün |
| --- | ---: | ---: | ---: |
| ohne Polier | 15 | 5 | siehe `ergebnisse-rabatt.md` |
| nur Hinweis in CLAUDE.md | 15 | 0 | 15 |
| mit Polier | 15 | 0 | siehe `ergebnisse-rabatt.md` |

Der Unterschied zwischen 5 von 15 und 0 von 15 kommt also vom Hinweis, nicht vom Wächter.

## Was daraus folgt

- Die README nennt den Nutzen bei Abnahme und Umfang nicht mehr als Vorteil gegenüber einer sorgfältigen `CLAUDE.md`,
  sondern als das, was er ist: Polier schreibt diese Zeilen nicht nur hin, es prüft sie nach.
- Offen bleibt die Messung, die den Unterschied zeigen müsste: Aufgaben, bei denen das Modell den Hinweis übergeht.
  In 35 Läufen mit Hinweis kam das nicht vor.
- Ohne Polier und ohne Hinweis waren heute 19 von 20 Läufen sofort grün, in der ersten Messung 8 von 10. Die
  Streuung zwischen zwei Messtagen ist damit größer als der Unterschied, den die erste Messung zeigte.
