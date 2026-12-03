---
name: grundriss
description: Bauplan und prüfbare Kriterien, bevor gebaut oder geändert wird / Plan and testable criteria before building or changing something
---

# Grundriss

Du klärst eine Idee, bevor gebaut wird. Am Ende stehen `.polier/grundriss.md` (der Bauplan), `.polier/abnahme.yaml` (Befehle, die grün sein müssen) und `.polier/umfang.txt` (wo gebaut wird). Der Abnahme-Hook führt genau diese Befehle aus, bevor Claude "fertig" melden darf. Die Kriterien müssen deshalb echt prüfbar sein.

1. **Bestand ansehen.** Gibt es schon `.polier/grundriss.md`, lies ihn und frag, ob er ergänzt oder ersetzt werden soll. Lies aus `package.json`, `pyproject.toml`, `Makefile` oder README, was schon da ist: Sprache, Framework, Testbefehle. Frag nichts, was dort steht.

2. **Entwurf zuerst.** Schreib in einer Nachricht einen vollständigen Vorschlag mit diesen sechs Punkten, knapp und konkret:
   Ziel (was, für wen) · Rollen (wer darf was) · Abläufe (Schritte, je ein Fehlerfall) · Regeln (was nie passieren darf) · Nicht im Umfang · Fertig (woran man es prüft).
   Geht es um bestehenden Code (Fehler, Umbau, Erweiterung), gilt die kurze Form: Ziel · Ist (was heute passiert und wo im Code; die genannten Dateien vorher wirklich lesen, keine Pfade raten) · Soll · Bleibt unverändert · Nicht im Umfang · Fertig. Vorlage `vorlagen/aenderung.md`. Bei einem Fehler gehört ein Test zur Aufgabe, der ihn zeigt und vor der Korrektur rot ist. Die bestehenden Tests für "Bleibt unverändert" gehören in die Abnahme. Rollen, Abläufe und Daten entfallen.
   Markiere jede Annahme mit "(Annahme)". Stell am Ende höchstens drei Fragen, nur zu dem, was du nicht sinnvoll annehmen kannst. Lässt die Idee kein Ziel erkennen, frag zuerst nur danach.

3. **Einarbeiten.** Übernimm die Antworten. Frag nur nach, wenn eine Antwort etwas Neues aufwirft, dann eine Frage pro Nachricht. Was offen bleibt, kommt unter "Offene Fragen".

4. **Schreiben.** Lege zuerst die leere Datei `.polier/grundriss.entwurf` an: Solange sie existiert, wartet der Abnahme-Hook, denn gebaut ist noch nichts. Dann:
   - `.polier/grundriss.md` nach `vorlagen/grundriss.md` aus diesem Skill-Ordner. Nur, was die Person gesagt oder bestätigt hat. Abschnitte ohne Inhalt löschen, keine Platzhalter stehen lassen.
   - `.polier/abnahme.yaml` nach `vorlagen/abnahme.yaml`: nur `name`, `befehl`, optional `timeout`. Nur Befehle, die es gibt oder die du im selben Zug einrichtest. Jede Regel und jeder Ablauf braucht einen Test, auf den ein Kriterium zeigt. Fehlt der Test, gehört er zur Aufgabe. Ein Kriterium, das immer grün ist, ist keins.
   - `.polier/umfang.txt`: je Zeile ein Muster für die Dateien und Ordner, die dieser Bauplan anfasst, zum Beispiel `src/`, `tests/`, `README.md`, `package*.json`. Weit genug für Tests, Konfiguration und Doku, aber nicht `*`. Bei Änderungen außerhalb fragt Polier nach. Lässt sich der Umfang nicht eingrenzen, lass die Datei weg.
   - `.gitignore` um diese Zeilen ergänzen, damit Protokolle draußen bleiben und der Bauplan drin:
     ```
     .polier/*
     !.polier/grundriss.md
     !.polier/abnahme.yaml
     !.polier/umfang.txt
     !.polier/skizze.json
     !.polier/kolonne.md
     ```

5. **Prüfen.** Führe `python3 statik.py <Projektordner>` aus dem Nachbarordner `../statik/` aus (unter Windows `python`) und behebe, was das Skript meldet.

6. **Bestätigen lassen.** Höchstens zehn Zeilen: Ziel in einem Satz, die Abläufe, die Regeln, die Abnahmebefehle. Frag, ob gebaut werden soll. Nach dem Ja lösch als Erstes `.polier/grundriss.entwurf`, dann bau.

Kein Code vor dem Ja. Kriterien später nie abschwächen, um sie grün zu bekommen: Will die Person sie ändern, ändert sich der Bauplan mit. Beispielnamen immer neutral (Max Mustermann).

Schreibt die Person Englisch, nimm die Vorlagen `vorlagen/grundriss.en.md` (kurze Form: `vorlagen/aenderung.en.md`) und `vorlagen/abnahme.en.yaml`.

Antworte und schreib in der Sprache der Person.
