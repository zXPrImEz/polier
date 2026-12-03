---
name: skizze
description: Baut aus dem Bauplan einen klickbaren Ablauf als HTML / Builds a clickable flow as HTML from the plan
disable-model-invocation: true
---

# Skizze

Die Person soll ihre Idee im Browser durchklicken und Lücken sehen, bevor gebaut wird. Du beschreibst nur die Abläufe als JSON. Das HTML baut ein Skript, schreib es nicht selbst.

1. Lies `.polier/grundriss.md`. Fehlt er, schlag `/polier:grundriss` vor und hör auf.
2. Schreib `.polier/skizze.json` in diesem Format:

```json
{"projekt": "Name", "ablaeufe": [{"name": "Ablauf", "rolle": "Rolle", "schritte": [
  {"titel": "Was die Person sieht", "text": "optional", "felder": [{"name": "Feld", "wert": "Beispiel"}],
   "aktion": "Verb der Handlung", "regel": "optional",
   "fehler": [{"aktion": "Was den Fehler auslöst", "titel": "Was schiefging", "meldung": "Text mit Ausweg"}]}]}]}
```

   - Je Ablauf aus dem Grundriss ein Eintrag, je Schritt ein Bildschirm, je Fehlerfall ein `fehler` am Schritt, an dem er auftritt.
   - `aktion` ist die Beschriftung des Knopfs zum nächsten Schritt: das Verb der Handlung ("Konto anlegen"), nicht "Weiter".
   - `regel` nur dort, wo eine Regel aus dem Grundriss greift.
   - Echte Felder und Beispielwerte passend zum Projekt. Namen immer neutral (Max Mustermann, Monika Mustermann).
   - Nur, was im Grundriss steht. Fehlt dort etwas, füll es nicht still auf.
3. Führe `python3 skizze.py <Projektordner>` aus diesem Skill-Ordner aus (unter Windows `python`). Meldet das Skript Lücken, behebe sie im JSON und starte es erneut.
4. Antworte in höchstens fünf Zeilen: Pfad zu `.polier/skizze.html`, was die Zusammenfassung des Skripts sagt, und als Fragen die Lücken, die dir im Grundriss aufgefallen sind (Ablauf ohne Ende, Fehlerfall ohne Ausweg, fehlende Rolle). Was die Person daraufhin nennt, kommt zuerst in den Grundriss, dann in die Skizze.

Antworte und schreib in der Sprache der Person.
