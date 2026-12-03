---
name: statik
description: Prüft Bauplan und Abnahmekriterien auf Lücken / Checks the plan and criteria for gaps
disable-model-invocation: true
---

# Statik

Du prüfst, ob der Bauplan trägt, bevor darauf gebaut wird. Du änderst nichts, ohne zu fragen.

1. **Mechanisch.** Führe `python3 statik.py <Projektordner>` aus diesem Skill-Ordner aus (unter Windows `python`). Das Skript findet fehlende Abschnitte, Platzhalter, Rollen ohne Rechte, Abläufe ohne Schritte oder Fehlerfall und Kriterien, die unlesbar oder immer grün sind oder deren Programm fehlt.

2. **Inhaltlich.** Lies `.polier/grundriss.md` und `.polier/abnahme.yaml` und prüfe, was das Skript nicht kann:
   - Hat jede Regel ein Kriterium oder einen Test, der sie wirklich prüft?
   - Endet jeder Ablauf mit einem Ergebnis, das die Person sieht? Hat jeder Fehlerfall einen Ausweg?
   - Stehen alle Rollen aus den Abläufen in der Rollentabelle, und umgekehrt?
   - Widersprechen sich Regeln, Rechte oder "Nicht im Umfang"?
   - Gibt es Daten, die niemand anlegt oder niemand sieht?
   - Blockiert eine offene Frage den Bau?

3. **Bericht.** Höchstens zehn Befunde, die schwersten zuerst, je zwei Zeilen: wo es steht und warum es beim Bauen Ärger macht, dann ein konkreter Vorschlag. Letzte Zeile: "Trägt" oder "Trägt nicht, N Befunde". Keine Einleitung.

4. **Nachbessern nur mit Zustimmung.** Frag, welche Vorschläge du übernehmen sollst. Kriterien werden dabei nie schwächer, nur genauer.

Antworte und schreib in der Sprache der Person.
