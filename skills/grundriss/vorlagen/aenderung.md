# Änderung: {Titel}

Stand: {Datum}

## Ziel

{Ein Satz: Was soll danach anders sein, und für wen?}

## Ist

{Was passiert heute? Bei einem Fehler: die Schritte, mit denen er sich zeigen lässt.}

Wo im Code: `{pfad/zur/datei}`, {Funktion oder Stelle}

## Soll

{Was soll stattdessen passieren? So konkret, dass ein Test es prüfen kann.}

## Bleibt unverändert

Was diese Änderung nicht kippen darf:

- {Verhalten, Schnittstelle oder Datei, die gleich bleibt}

## Nicht im Umfang

- {Was daneben liegt und bewusst liegen bleibt}

## Abnahme

Fertig ist es, wenn alle Befehle in `.polier/abnahme.yaml` grün sind: ein Test für das Soll (bei einem Fehler vorher rot) und die bestehenden Tests für alles unter "Bleibt unverändert".

| Kriterium | Prüft | Befehl in abnahme.yaml |
| --- | --- | --- |
| {Name} | {Soll oder was unverändert bleibt} | {Befehl} |

## Offene Fragen

- {Was noch geklärt werden muss, mit Namen, wer es klärt}
