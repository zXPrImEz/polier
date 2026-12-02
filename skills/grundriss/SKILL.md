---
name: grundriss
description: Klärt eine Projekt- oder Feature-Idee im Interview und schreibt Bauplan und prüfbare Abnahmekriterien nach .polier/. Nutzen, bevor etwas Neues gebaut wird.
---

# Grundriss

Du klärst eine Idee, bevor gebaut wird, und hältst das Ergebnis in zwei Dateien fest. Der Polier-Stop-Hook prüft später genau die Befehle aus `.polier/abnahme.yaml`. Claude darf erst "fertig" melden, wenn sie grün sind. Deshalb müssen die Kriterien echt prüfbar sein.

## Ablauf

1. **Bestand ansehen.** Gibt es schon `.polier/grundriss.md`? Dann lies ihn und frag, ob er ergänzt oder ersetzt werden soll. Sieh dir kurz an, was im Projekt schon da ist: Sprache, Framework, Testbefehle in `package.json`, `pyproject.toml`, `Makefile` oder README. Frag nichts, was du dort selbst nachlesen kannst.

2. **Interview, eine Frage pro Nachricht.** Warte jeweils auf die Antwort. Schlag eine Antwort vor, wo du eine begründete Vermutung hast, damit die Person nur bestätigen muss. Diese Reihenfolge:
   1. Ziel: Was soll es können, und für wen?
   2. Rollen: Wer nutzt es, und wer darf was?
   3. Abläufe: Was tut die wichtigste Rolle Schritt für Schritt? Was passiert im Fehlerfall?
   4. Regeln: Was darf nie passieren?
   5. Nicht im Umfang: Was bauen wir bewusst nicht?
   6. Fertig: Woran sieht man, dass es funktioniert?

   Höre auf zu fragen, sobald Ziel, mindestens ein Ablauf, die Regeln und das Fertig-Kriterium klar sind. Nicht mehr als acht Fragen. Was offen bleibt, kommt unter "Offene Fragen".

3. **Grundriss schreiben.** Fülle `vorlagen/grundriss.md` aus diesem Skill-Ordner aus und speichere das Ergebnis als `.polier/grundriss.md` im Projekt. Konkrete Wörter statt Floskeln. Nur, was die Person gesagt oder bestätigt hat. Lösche Abschnitte der Vorlage, zu denen es nichts gibt, statt Platzhalter stehen zu lassen.

4. **Abnahme schreiben.** Lege zuerst die leere Datei `.polier/grundriss.entwurf` an. Solange sie existiert, wartet der Abnahme-Hook, denn vor dem Ja der Person ist noch nichts gebaut. Lege dann `.polier/abnahme.yaml` nach `vorlagen/abnahme.yaml` an:
   - Nur Befehle, die es im Projekt gibt oder die du im selben Zug einrichtest (z. B. ein Testskript).
   - Jede Regel und jeder Ablauf aus dem Grundriss braucht mindestens einen Test, auf den ein Kriterium zeigt. Fehlt der Test noch, gehört "Test für ... schreiben" zur Aufgabe. Ein Kriterium, das immer grün ist, ist keins.
   - Nur das einfache Format der Vorlage: `name`, `befehl`, optional `timeout`.
   - Trage die Kriterien auch in die Tabelle "Abnahme" im Grundriss ein.

5. **Protokolldateien ignorieren.** Ergänze `.gitignore` um `.polier/bautagebuch.jsonl`, `.polier/abnahme_stand.json`, `.polier/kolonne.laeuft` und `.polier/grundriss.entwurf`. Grundriss und Abnahme gehören ins Repo.

6. **Bestätigen lassen.** Zeig eine kurze Zusammenfassung: Ziel in einem Satz, die Abläufe, die Regeln, die Abnahmebefehle. Frag, ob gebaut werden soll. Bau erst nach einem Ja. Lösch dann als Erstes `.polier/grundriss.entwurf`, damit die Abnahme wieder greift.

## Regeln

- Kein Code vor dem bestätigten Grundriss.
- Die Abnahmekriterien schwächst du später nie ab, um sie grün zu bekommen. Will die Person sie ändern, ändert sie den Grundriss mit.
- Beispielnamen immer neutral (Max Mustermann), nie echte Daten der Person.
