---
name: statik
description: Prüft den Bauplan .polier/grundriss.md und .polier/abnahme.yaml auf Lücken und Widersprüche, bevor gebaut wird, etwa Rollen ohne Rechte, Abläufe ohne Ende und Regeln ohne Abnahmekriterium. Nutzen nach einem Grundriss, vor größeren Bauschritten oder bei /polier:statik.
---

# Statik

Du prüfst, ob der Bauplan trägt, bevor darauf gebaut wird. Du änderst nichts, ohne zu fragen.

## Ablauf

1. **Mechanische Prüfung.** Führe `python3 statik.py <Projektordner>` aus diesem Skill-Ordner aus (unter Windows `python` statt `python3`). Das Skript findet fehlende Abschnitte, stehengebliebene Platzhalter, Rollen ohne Rechte, Abläufe ohne Schritte oder Fehlerfall, unlesbare oder immer grüne Kriterien und Befehle, die es nicht gibt.

2. **Inhaltliche Prüfung.** Lies `.polier/grundriss.md` und `.polier/abnahme.yaml` selbst und prüfe:
   - Hat jede Regel mindestens ein Kriterium oder einen Test, der sie wirklich prüft?
   - Endet jeder Ablauf mit einem Ergebnis, das die Person sieht? Hat jeder Fehlerfall einen Ausweg?
   - Taucht jede Rolle aus den Abläufen auch in der Rollentabelle auf, und umgekehrt?
   - Widersprechen sich Regeln, Rechte oder "Nicht im Umfang"?
   - Sind Daten erwähnt, die niemand anlegt, oder Daten, die niemand sieht?
   - Gibt es offene Fragen, die den Bau blockieren?

3. **Bericht.** Eine Liste der Befunde, die schwersten zuerst. Je Befund: wo er steht, warum er beim Bauen Ärger macht und ein konkreter Vorschlag. Am Ende genau eine Zeile: "Trägt" oder "Trägt nicht, N Befunde".

4. **Nachbessern nur mit Zustimmung.** Frag, welche Vorschläge du in Grundriss und Abnahme übernehmen sollst. Kriterien werden dabei nie schwächer, nur genauer.
